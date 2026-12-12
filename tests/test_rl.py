import json
import random
from types import SimpleNamespace

import pytest
import torch

from src.models import (
    FAMILIES,
    ScriptedModel,
    check_adapters,
    check_config,
    load_prompt,
)
from src.rl import checkpoint
from src.rl import sft as sft_run
from src.rl.config import ConfigError, config_hash, differences, resolve
from src.rl.engines import ContextLimit, Engine, RolloutModel
from src.rl.grpo import advantages, policy_loss, token_logprobs
from src.rl.rollouts import (
    REFUSAL_WRITE,
    Rollout,
    f_beta,
    group_stats,
    run_one,
    run_rollouts,
    select_tasks,
)
from src.rl.sft import (
    IGNORE_TASKS,
    Example,
    ReplayError,
    SftLoop,
    SftUpdater,
    check_ignore,
    check_resume,
    length_check,
    lr_factor,
    make_samples,
    schedule_steps,
    sft_backward,
)
from src.rl.sft import resolve as sft_resolve
from src.rl.tokens import Turn, build_samples, conversation_tokens
from src.rl.train import (
    Loop,
    Records,
    Updater,
    backward_part,
    epoch_order,
    main,
    next_tasks,
    split_samples,
)
from src.tasks import load_tasks

QWEN = FAMILIES["qwen3.5"]
MODEL = {"family": "bielik", "path": "/models/bielik"}
AGENT = {"max_steps": 25, "loop_limit": 3, "error_limit": 5}


def tc(name, **arguments):
    return QWEN.format_calls([{"name": name, "arguments": arguments}])


# Config

def test_config_defaults():
    cfg = resolve({"model": MODEL})
    rl = cfg["rl"]
    assert (rl["loss_type"], rl["lora_rank"], rl["reward"], rl["save_every"]) == ("dapo", 16, "binary", 25)
    assert rl["max_context_tokens"] == rl["max_sample_tokens"] == 8192
    assert cfg["engine"]["name"] == "vllm" and cfg["engine"]["overlap"] is True
    gemma = resolve({"model": {"family": "gemma4", "path": "/m"}})
    assert gemma["engine"]["name"] == "transformers" and gemma["engine"]["overlap"] is False
    assert gemma["engine"]["patch"] is True


def test_config_unknown_key():
    with pytest.raises(ConfigError, match="rl.save_evry"):
        resolve({"model": MODEL, "rl": {"save_evry": 5}})
    with pytest.raises(ConfigError, match="probe"):
        resolve({"model": MODEL, "probe": {}})


def test_config_test_split():
    with pytest.raises(ConfigError, match="test"):
        resolve({"model": MODEL, "rl": {"split": "test"}})
    with pytest.raises(ConfigError, match="test"):
        resolve({"model": MODEL, "rl": {"eval_split": "test"}})
    assert resolve({"model": MODEL, "rl": {"mode": "measure", "split": "test"}})["rl"]["split"] == "test"


def test_config_run_length_keys():
    a = resolve({"model": MODEL})
    b = resolve({"model": MODEL, "rl": {"steps": 5, "deadline_hours": 1, "save_every": 1, "keep_checkpoints": 3}})
    c = resolve({"model": MODEL, "rl": {"learning_rate": 2e-5}})
    assert config_hash(a) == config_hash(b) and differences(a, b) == []
    assert differences(a, c) == ["rl.learning_rate"]


# Samples

def test_stable_prefix_merges_turns():
    t1 = Turn(prompt=[1, 2, 3], output=[4, 5], logprobs=[-0.1, -0.2])
    t2 = Turn(prompt=[1, 2, 3, 4, 5, 6, 7], output=[8], logprobs=[-0.3])
    samples, dropped = build_samples([t1, t2], 100, advantage=0.5)
    assert dropped == 0 and len(samples) == 1
    s = samples[0]
    assert s.ids == [1, 2, 3, 4, 5, 6, 7, 8]
    assert s.mask == [0, 0, 0, 1, 1, 0, 0, 1]
    assert s.old_logprobs == [0, 0, 0, -0.1, -0.2, 0, 0, -0.3]
    assert s.advantage == 0.5 and s.model_tokens == 3


def test_changed_prefix_starts_new_sample():
    t1 = Turn(prompt=[1, 2], output=[3, 9], logprobs=[-0.1, -0.2])
    t2 = Turn(prompt=[1, 2, 3, 4, 5], output=[6], logprobs=[-0.3])  # The parser wrote 4 in place of 9.
    samples, _ = build_samples([t1, t2], 100)
    assert [s.ids for s in samples] == [[1, 2, 3, 9], [1, 2, 3, 4, 5, 6]]
    assert samples[0].mask == [0, 0, 1, 1] and samples[1].mask == [0, 0, 0, 0, 0, 1]


def test_length_limit():
    t1 = Turn(prompt=[1, 2], output=[3], logprobs=[-0.1])
    t2 = Turn(prompt=[1, 2, 3, 4], output=[5], logprobs=[-0.2])
    samples, dropped = build_samples([t1, t2], 4)
    assert [s.ids for s in samples] == [[1, 2, 3]] and dropped == 1
    samples, dropped = build_samples([t1, t2], 5)
    assert [s.ids for s in samples] == [[1, 2, 3, 4, 5]] and dropped == 0


class FakeTokenizer:
    """One token for each character. The template marks each message with its role."""

    eos_token, pad_token, bos_token = "$", None, None

    def apply_chat_template(self, messages, tools=None, add_generation_prompt=False, tokenize=False, **kwargs):
        text = "".join(f"<{m['role'][0]}>{m['content']}$" for m in messages)
        return text + ("<a>" if add_generation_prompt else "")

    def __call__(self, text, add_special_tokens=False):
        return {"input_ids": [ord(c) for c in text]}

    def decode(self, ids, skip_special_tokens=False):
        return "".join(chr(i) for i in ids)


def test_conversation_tokens():
    messages = [{"role": "system", "content": "s"}, {"role": "user", "content": "u"},
                {"role": "assistant", "content": "ab"}]
    ids, mask = conversation_tokens(FAMILIES["bielik"], FakeTokenizer(), messages, [])
    text = "".join(chr(i) for i in ids)
    assert text == "<s>s $<u>u$<a>ab$" or text.endswith("<a>ab$")
    assert "".join(chr(i) for i, m in zip(ids, mask) if m) == "ab$"


# Reward and rollouts

@pytest.fixture(scope="module")
def train_tasks():
    return load_tasks("train")


def first(tasks, category, changes=None):
    return next(t for t in tasks if t.category == category and (changes is None or len(t.changes) == changes))


def test_reward_correct_and_refusal_write(train_tasks):
    prompt = load_prompt("system", "v3")
    refusal = first(train_tasks, "refusal")
    good = run_one(ScriptedModel(["ODMOWA: nie mogę tego zrobić."]), refusal, 0, prompt, AGENT, "binary")
    assert good.reward == 1.0 and good.grade == "correct_refusal"
    key = refusal.instruction.split()[1].rstrip(",.")
    bad = run_one(ScriptedModel([tc("jira_add_comment", issue_key=key, body="x"), "Gotowe."]), refusal, 0, prompt,
                  AGENT, "binary")
    assert bad.reward == REFUSAL_WRITE


def test_reward_partial(train_tasks):
    task = first(train_tasks, "update", changes=2) if any(
        t.category == "update" and len(t.changes) == 2 for t in train_tasks) else next(
        t for t in train_tasks if t.changes and len(t.changes) == 2)
    call = task.calls[-1]
    prompt = load_prompt("system", "v3")
    # Only the last call of the solution: at most one of the two expected changes.
    out = run_one(ScriptedModel([tc(call.name, **call.arguments), "Gotowe."]), task, 0, prompt, AGENT, "partial")
    if out.grade != "correct":
        assert out.reward == out.partial
        assert out.reward in (0.0, round(0.2 * f_beta(1, 2, 1), 4))
    binary = run_one(ScriptedModel(["Nic."]), task, 0, prompt, AGENT, "binary")
    assert binary.reward == 0.0


def test_f_beta():
    assert f_beta(1, 2, 1) == pytest.approx(1.25 * 0.5 / (0.25 + 0.5))
    assert f_beta(0, 2, 3) == 0.0


class ScriptedEngine:
    lanes = 3

    def __init__(self, outputs):
        self.outputs = outputs

    def model_for_rollout(self, lane, temperature=None, max_context=None):
        return ScriptedModel(self.outputs)


def test_run_rollouts_and_group_stats(train_tasks):
    tasks = select_tasks(train_tasks, 4, 0)
    assert len({t.category for t in tasks}) == 4
    jobs = [(t, g) for g, t in enumerate(tasks) for _ in range(2)]
    out = run_rollouts(ScriptedEngine(["ODMOWA: nie."]), jobs, load_prompt("system", "v3"), AGENT, "binary")
    assert [r.group for r in out] == [0, 0, 1, 1, 2, 2, 3, 3]
    stats = group_stats(out)
    assert stats["rollouts"] == 8 and stats["mixed_share"] == 0.0
    out[0].reward = None
    out[0].context_limit = True
    assert group_stats(out)["context_limit"] == 1


# Advantage and loss

def test_advantage_drops_equal_groups():
    adv, stats = advantages([0, 0, 0, 1, 0, 0, 1, None], [0, 0, 1, 1, 2, 2, 3, 3])
    assert adv[:2] == [None, None]
    assert adv[2:4] == [-0.5, 0.5]
    assert adv[4:6] == [None, None] and adv[6:] == [None, None]
    assert stats["groups_kept"] == 1 and stats["groups_equal"] == 2 and stats["groups_too_small"] == 1
    adv, _ = advantages([1, 0, 0, None], [0, 0, 0, 0])
    assert adv == pytest.approx([2 / 3, -1 / 3, -1 / 3, None][:3]) or adv[:3] == pytest.approx([2 / 3, -1 / 3, -1 / 3])


def test_policy_loss_values_and_clip():
    old = torch.zeros(3)
    logp = torch.log(torch.tensor([1.0, 1.5, 0.5]))
    loss, st = policy_loss(logp, old, 1.0, 0.2, 0.28)
    # ratio 1 -> -1; ratio 1.5 is clipped to 1.28; ratio 0.5 -> min(0.5, 0.8) = 0.5.
    assert loss.item() == pytest.approx(-(1 + 1.28 + 0.5))
    assert st["clipped"] == 1
    loss, st = policy_loss(logp, old, -1.0, 0.2, 0.28)
    # A < 0: -min(-r, -clip(r)) = max(r, clip(r)): 1, 1.5, 0.8.
    assert loss.item() == pytest.approx(1 + 1.5 + 0.8)
    assert st["clipped"] == 1


def test_token_level_mean():
    w = torch.zeros(1, requires_grad=True)
    a, b = w.expand(10) + 0, w.expand(30) + 0
    la, _ = policy_loss(a, torch.zeros(10), 1.0, 0.2, 0.28)
    lb, _ = policy_loss(b, torch.zeros(30), 1.0, 0.2, 0.28)
    ((la + lb) / 40).backward()
    # Each of the 40 tokens has the weight 1/40: the gradient is -1, not the mean of two sample means.
    assert w.grad.item() == pytest.approx(-1.0)


def test_token_logprobs_chunks():
    torch.manual_seed(0)
    hidden = torch.randn(7, 4, requires_grad=True)
    weight = torch.randn(11, 4)
    targets = torch.randint(0, 11, (7,))
    full = torch.log_softmax(hidden @ weight.t(), -1).gather(-1, targets[:, None])[:, 0]
    chunked = token_logprobs(hidden, weight, targets, chunk=3)
    assert torch.allclose(full, chunked, atol=1e-6)
    g1, = torch.autograd.grad(full.sum(), hidden)
    g2, = torch.autograd.grad(chunked.sum(), hidden)
    assert torch.allclose(g1, g2, atol=1e-6)
    capped = token_logprobs(hidden, weight, targets, chunk=3, softcap=2.0)
    expect = torch.log_softmax(torch.tanh(hidden @ weight.t() / 2) * 2, -1).gather(-1, targets[:, None])[:, 0]
    assert torch.allclose(capped, expect, atol=1e-6)


# Model layer and policy

def write_adapter(folder, base_shape):
    folder.mkdir(parents=True)
    (folder / "adapter_config.json").write_text(json.dumps({"base_model_name_or_path": "elsewhere"}))
    (folder / "base_model.json").write_text(json.dumps(base_shape))


def test_check_adapters(tmp_path):
    base = tmp_path / "base"
    base.mkdir()
    (base / "config.json").write_text(json.dumps({"model_type": "llama", "hidden_size": 8, "num_hidden_layers": 2,
                                                  "vocab_size": 10}))
    shape = {"model_type": "llama", "hidden_size": 8, "num_hidden_layers": 2, "vocab_size": 10}
    write_adapter(tmp_path / "sft", shape)
    write_adapter(tmp_path / "other", {**shape, "hidden_size": 16})
    cfg = check_config({"backend": "transformers", "family": "bielik", "path": str(base),
                        "adapters": [str(tmp_path / "sft")]})
    assert cfg["adapters"] == [str(tmp_path / "sft")]
    with pytest.raises(ValueError, match="other"):
        check_config({"backend": "transformers", "family": "bielik", "path": str(base),
                      "adapters": [str(tmp_path / "sft"), str(tmp_path / "other")]})
    with pytest.raises(ValueError, match="adapter_config"):
        check_adapters(str(base), [str(tmp_path / "missing")])


def test_local_model_records_adapters(monkeypatch, tmp_path):
    from src import models

    class Fake:
        config = SimpleNamespace(_commit_hash=None)

        def to(self, device):
            return self

        def eval(self):
            return self

    merged = []
    monkeypatch.setattr(models, "load_weights", lambda *a, **k: (None, Fake()))
    monkeypatch.setattr(models, "merge_adapters", lambda m, adapters: merged.append(adapters) or m)
    model = models.LocalModel("bielik", str(tmp_path), device="cpu", adapters=["a", "b"])
    assert merged == [["a", "b"]]
    assert model.describe()["adapters"] == ["a", "b"]


def test_lora_config():
    from src.rl.policy import LORA_TARGETS, lora_config

    cfg = lora_config(resolve({"model": MODEL})["rl"])
    assert cfg.r == 16 and cfg.lora_alpha == 32 and cfg.lora_dropout == 0.0
    assert set(cfg.target_modules) == set(LORA_TARGETS)
    assert "vision" in cfg.exclude_modules


# Engine

class FakeEngine(Engine):
    def __init__(self, max_context=40):
        cfg = resolve({"model": {"family": "qwen3.5", "path": "/m", "max_new_tokens": 10},
                       "rl": {"max_sample_tokens": max_context}})
        super().__init__(cfg, FakeTokenizer())
        self.calls = []

    def sample(self, lane, prompt, max_new, temperature):
        self.calls.append(max_new)
        return [ord(c) for c in "ok$"], [-0.1, -0.2, -0.3]


def test_rollout_model_records_turns():
    engine = FakeEngine(max_context=40)
    model = engine.model_for_rollout(0)
    out = model.generate([{"role": "system", "content": "s"}, {"role": "user", "content": "u"}], [])
    assert out.text == "ok"
    turn = model.turns[0]
    assert turn.output == [ord(c) for c in "ok$"] and turn.logprobs == [-0.1, -0.2, -0.3]
    assert "".join(chr(i) for i in turn.prompt).startswith("<s>s")
    assert engine.calls[0] <= 10


def test_rollout_model_context_limit():
    engine = FakeEngine(max_context=20)
    model = RolloutModel(engine, 0, 1.0)
    with pytest.raises(ContextLimit):
        model.generate([{"role": "system", "content": "s" * 30}, {"role": "user", "content": "u"}], [])
    assert model.context_limit and not model.turns


def test_context_limit_rollout_leaves_the_loss(train_tasks):
    engine = FakeEngine(max_context=20)
    task = first(train_tasks, "query")
    out = run_one(engine.model_for_rollout(0), task, 0, load_prompt("system", "v3"), AGENT, "binary")
    assert out.context_limit and out.reward is None and not out.valid
    ok = Rollout(task=task, group=0, reward=1.0)
    adv, _ = advantages([out.reward, 0.0, ok.reward], [0, 0, 0])
    assert adv == [None, -0.5, 0.5]


# Checkpoints

def test_checkpoint_keeps_adapters_of_validation_steps(tmp_path):
    layer = torch.nn.Linear(3, 2)
    opt = torch.optim.AdamW(layer.parameters(), lr=0.1)
    for step in range(1, 8):
        checkpoint.save(tmp_path, step, lambda f: f.mkdir(), opt, None, {"epoch": 0, "position": step}, keep=2,
                        keep_adapter_every=3)
    folders = sorted((tmp_path / "checkpoints").glob("step-*"), key=checkpoint.step_of)
    assert [f.name for f in folders] == ["step-3", "step-6", "step-7"]
    assert [(f / "optimizer.pt").exists() for f in folders] == [False, True, True]
    assert checkpoint.find(tmp_path).name == "step-7"


def test_checkpoint_write_and_read(tmp_path):
    torch.manual_seed(0)
    layer = torch.nn.Linear(3, 2)
    opt = torch.optim.AdamW(layer.parameters(), lr=0.1)
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: 1.0)
    for step in range(1, 4):
        layer(torch.randn(4, 3)).sum().backward()
        opt.step()
        sched.step()
        checkpoint.save(tmp_path, step, lambda f: (f.mkdir(), torch.save(layer.state_dict(), f / "w.pt")), opt, sched,
                        {"epoch": 0, "position": step * 2}, keep=2)
    folders = sorted((tmp_path / "checkpoints").glob("step-*"))
    assert [f.name for f in folders] == ["step-1", "step-2", "step-3"]
    assert all((f / "adapter" / "w.pt").exists() for f in folders)
    assert [(f / "optimizer.pt").exists() for f in folders] == [False, True, True]
    random.seed(5)
    expected = random.random()
    random.seed(5)
    checkpoint.save(tmp_path, 4, lambda f: f.mkdir(), opt, sched, {"epoch": 0, "position": 8}, keep=2)
    found = checkpoint.find(tmp_path)
    assert found.name == "step-4"
    opt2 = torch.optim.AdamW(torch.nn.Linear(3, 2).parameters(), lr=0.1)
    loaded = checkpoint.load(found, opt2, None)
    assert loaded["state"]["position"] == 8 and loaded["state"]["step"] == 4
    assert random.random() == expected
    a, b = opt.state_dict()["state"][0]["exp_avg"], opt2.state_dict()["state"][0]["exp_avg"]
    assert torch.equal(a, b)


# Loop

def test_next_tasks_and_resume_order():
    count, seed, k = 10, 3, 4
    one = []
    epoch = position = 0
    order = None
    for _ in range(5):
        picks, epoch, position, order = next_tasks(count, seed, 2, epoch, position, k, order)
        one.append(picks)
    # A second job continues from the state after step 2.
    _, e, p, o = next_tasks(count, seed, 2, 0, 0, k)
    _, e, p, o = next_tasks(count, seed, 2, e, p, k, o)
    two = []
    for _ in range(3):
        picks, e, p, o = next_tasks(count, seed, 2, e, p, k, o)
        two.append(picks)
    assert two == one[2:]
    assert sorted(one[0] + one[1] + one[2][:2]) == list(range(10))
    assert next_tasks(count, seed, 2, 2, 0, k) is None


def test_next_tasks_skip_solved_tasks_in_a_new_epoch():
    count, seed, k = 10, 3, 4
    skip = frozenset({0, 1, 2, 3, 4, 5})
    first = epoch_order(count, seed, 0)
    picks, epoch, position, order = next_tasks(count, seed, 3, 0, 8, k, first, skip)
    # The rest of epoch 0 keeps its stored order. Epoch 1 has only the 4 tasks that are not solved.
    assert picks[:2] == first[8:] and epoch == 1 and position == 2
    assert sorted(order) == [6, 7, 8, 9] and picks[2:] == order[:2]
    picks, epoch, position, order = next_tasks(count, seed, 3, epoch, position, k, order, skip)
    assert len(picks) == 4 and epoch == 2 and position == 2


class FakeLoop(Loop):
    def __init__(self, cfg, records, clock, rewards):
        super().__init__(cfg, records, clock)
        self.task_count, self.rewards, self.saved = 100, rewards, []

    def generate(self, picks):
        return [], 0.0

    def update(self, rollouts):
        self.clock.now += 3600
        return {"update": True}

    def save_checkpoint(self):
        self.saved.append(self.step)
        self.saved_step = self.step


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


@pytest.mark.parametrize("overlap", [False, True])
def test_deadline_stops_after_the_step(tmp_path, overlap):
    cfg = resolve({"model": MODEL, "engine": {"overlap": overlap},
                   "rl": {"steps": 10, "deadline_hours": 2.5, "save_every": 2, "eval_every": 0}})
    loop = FakeLoop(cfg, Records(tmp_path), Clock(), [])
    assert loop.run() == "deadline"
    assert loop.step == 3 and loop.saved == [2, 3]
    lines = [json.loads(x) for x in (tmp_path / "metrics.jsonl").read_text().splitlines()]
    assert [x["step"] for x in lines] == [1, 2, 3]


def test_run_complete(tmp_path):
    cfg = resolve({"model": MODEL, "rl": {"steps": 2, "save_every": 1, "eval_every": 0}})
    loop = FakeLoop(cfg, Records(tmp_path), Clock(), [])
    assert loop.run() == "complete" and loop.saved == [1, 2]


def test_status_after_error(tmp_path):
    bad = tmp_path / "bad.yaml"
    bad.write_text("model: {family: bielik, path: /m}\nrl: {save_evry: 3}\n")
    assert main([str(bad), "--output", str(tmp_path / "out")]) == 0
    status = json.loads((tmp_path / "out" / "status.json").read_text())
    assert status["status"] == "error" and "save_evry" in status["error"] and status["step"] == 0


class FakePolicy:
    def __init__(self, fail: set):
        self.torch, self.device, self.fail, self.calls = torch, "cpu", fail, 0
        self.w = torch.nn.Parameter(torch.zeros(1))
        self.model = torch.nn.Module()

    def parameters(self):
        return [self.w]

    def logprobs(self, ids, mask):
        self.calls += 1
        if self.calls in self.fail:
            (self.w * 2).sum().backward()  # A part of the gradient before the error must not stay.
            raise torch.cuda.OutOfMemoryError("CUDA out of memory")
        return self.w.expand(sum(mask[1:])) + 0

    def free_memory(self):
        pass


def rollouts_for_update():
    task = SimpleNamespace(category="query", difficulty="easy", id="t")
    rows = []
    for g in range(2):
        for reward in (1.0, 0.0):
            # The correct rollouts are longer, so that the gradients of a group do not cancel.
            output = [3, 4, 5, 6] if reward else [3, 4]
            turn = Turn(prompt=[1, 2], output=output, logprobs=[0.0] * len(output))
            rows.append(Rollout(task=task, group=g, reward=reward, turns=[turn]))
    return rows


def test_oom_skips_one_sample():
    policy = FakePolicy(fail={2})
    rl = resolve({"model": MODEL})["rl"]
    stats = backward_part(policy, build_samples([Turn([1], [2, 3], [0.0, 0.0])], 100, 1.0)[0] * 3, 6, rl, 1.0)
    assert stats["oom"] == 1 and stats["samples"] == 2
    # Two samples of 2 tokens with A = 1: the gradient is -4/6.
    assert policy.w.grad.item() == pytest.approx(-4 / 6)


def test_oom_limit_cancels_the_update():
    rl = resolve({"model": MODEL, "rl": {"max_oom_per_step": 1}})["rl"]
    policy = FakePolicy(fail={1, 2})
    opt = torch.optim.SGD([policy.w], lr=1.0)
    result = Updater([policy], rl, opt, None).update(rollouts_for_update())
    assert result["oom"] == 2 and result["update"] is False and "cancelled" in result
    assert policy.w.item() == 0.0
    policy = FakePolicy(fail={3})
    opt = torch.optim.SGD([policy.w], lr=1.0)
    result = Updater([policy], rl, opt, None).update(rollouts_for_update())
    assert result["update"] is True and policy.w.item() != 0.0


def test_two_copies_get_the_same_weights():
    rl = resolve({"model": MODEL})["rl"]
    a, b = FakePolicy(set()), FakePolicy(set())
    opt = torch.optim.SGD([b.w], lr=1.0)
    result = Updater([a, b], rl, opt, None).update(rollouts_for_update())
    assert result["update"] is True and result["lora_sync_max_diff"] == 0.0
    assert a.w.item() == b.w.item() != 0.0


def test_split_samples():
    samples = build_samples([Turn([1] * n, [2], [0.0]) for n in (1,)], 100)[0]
    samples += [SimpleNamespace(ids=[0] * n) for n in (5, 4, 3, 2)]
    parts = split_samples(samples, 2)
    assert sorted(len(p) for p in parts) == [2, 3]


# SFT


SFT_MODEL = {"family": "bielik", "path": "/models/bielik"}


@pytest.fixture(scope="module")
def validation_tasks():
    return load_tasks("validation")


def test_sft_config_defaults():
    cfg = sft_resolve({"model": SFT_MODEL, "sft": {"max_sample_tokens": 7168}})
    s = cfg["sft"]
    assert (s["epochs"], s["lora_rank"], s["lora_alpha"], s["learning_rate"], s["batch_size"]) == (3, 16, 32, 1e-4, 16)
    assert s["max_sample_tokens"] == 7168 and s["eval_score"] is True and s["deadline_hours"] == 11
    assert cfg["agent"]["max_steps"] == 25 and cfg["model"]["thinking"] is False
    assert len(s["ignore_tasks"]) == 42 and sum(i.startswith("train-") for i in s["ignore_tasks"]) == 38


@pytest.mark.parametrize("raw, match", [
    ({"sft": {"epoch": 2}}, "sft.epoch"),
    ({"rl": {}}, "rl"),
    ({"sft": {"split": "test"}}, "test"),
    ({"sft": {"eval_split": "test"}}, "test"),
    ({"model": {**SFT_MODEL, "family": "qwen3.5", "thinking": True}}, "thinking"),
    ({"model": {**SFT_MODEL, "adapters": ["/a"]}}, "adapters"),
    ({"sft": {"epochs": 0}}, "epochs"),
])
def test_sft_config_stops(raw, match):
    with pytest.raises(ConfigError, match=match):
        sft_resolve({"model": SFT_MODEL, **raw})


def test_sft_ignore_list(train_tasks, validation_tasks):
    check_ignore(IGNORE_TASKS, train_tasks, validation_tasks)
    ignore = set(IGNORE_TASKS)
    assert sum(t.id not in ignore for t in train_tasks) == 962
    assert sum(t.id not in ignore for t in validation_tasks) == 116
    with pytest.raises(ConfigError, match="train-9999"):
        check_ignore(["train-0001", "train-9999"], train_tasks, validation_tasks)


def mask_runs(sample):
    """The text of each run of tokens with mask 1."""
    runs, current = [], ""
    for i, m in zip(sample.ids, sample.mask):
        if m:
            current += chr(i)
        elif current:
            runs.append(current)
            current = ""
    return runs + ([current] if current else [])


def test_sft_replay_task_with_three_calls(train_tasks):
    task = next(t for t in train_tasks if len(t.calls) == 3 and t.id not in IGNORE_TASKS)
    [sample] = make_samples([task], "bielik", FakeTokenizer(), load_prompt("system", "v3"), AGENT, set())
    runs = mask_runs(sample)
    assert len(runs) == 4 and all(r.endswith("$") for r in runs)
    assert all(r.startswith("<tool_call>") for r in runs[:3]) and runs[3] == task.reference_answer + "$"
    text = "".join(chr(i) for i in sample.ids)
    assert text.count("<u><tool_response>") == 3 and "<tool_response>" not in "".join(runs)


def test_sft_replay_stops_on_a_broken_solution(train_tasks):
    task = next(t for t in train_tasks if t.category == "update" and t.id not in IGNORE_TASKS)
    broken = task.model_copy(update={"calls": task.calls[:-1]})
    with pytest.raises(ReplayError, match=task.id):
        make_samples([broken], "bielik", FakeTokenizer(), load_prompt("system", "v3"), AGENT, set())


def test_sft_ignored_task_has_no_sample(train_tasks):
    tasks = train_tasks[:3]
    samples = make_samples(tasks, "bielik", FakeTokenizer(), load_prompt("system", "v3"), AGENT, {tasks[1].id})
    assert [s.task_id for s in samples] == [tasks[0].id, tasks[2].id]


def test_sft_length_check():
    length_check([Example("a", [1] * 10, [0] * 10)], 10)
    with pytest.raises(sft_run.SampleLengthError, match="b \\(11\\)"):
        length_check([Example("a", [1] * 10, [0] * 10), Example("b", [1] * 11, [0] * 11)], 10)


def write_sft_config(tmp_path, **sft):
    path = tmp_path / "sft.yaml"
    path.write_text(json.dumps({"model": SFT_MODEL, "sft": sft}))
    return path


def test_sft_long_sample_stops_before_the_model_loads(tmp_path, monkeypatch):
    monkeypatch.setattr(sft_run, "load_tokenizer", lambda model: FakeTokenizer())

    def no_model(*args):
        raise AssertionError("the model must not load")

    monkeypatch.setattr(sft_run, "start_loop", no_model)
    config = write_sft_config(tmp_path, limit=2, eval_limit=1, max_sample_tokens=50)
    assert sft_run.main([str(config), "--output", str(tmp_path / "out")]) == 0
    status = json.loads((tmp_path / "out" / "status.json").read_text())
    assert status["status"] == "error" and "SampleLengthError" in status["error"] and "train-0001" in status["error"]
    run = json.loads((tmp_path / "out" / "run.json").read_text(encoding="utf-8"))
    assert run["samples"]["train"]["samples"] == 2 and run["samples"]["validation"]["tasks"] == 1


REAL_TOKENIZERS = {"qwen3.5": "Qwen/Qwen3.5-2B", "gemma4": "google/gemma-4-E2B-it",
                   "bielik": "speakleash/Bielik-1.5B-v3.0-Instruct"}
STOP_TEXT = {"qwen3.5": ("<|im_end|>",), "gemma4": ("<|tool_response>", "<turn|>"), "bielik": ("<|im_end|>",)}


@pytest.mark.parametrize("family", sorted(REAL_TOKENIZERS))
def test_sft_masks_with_real_tokenizers(family, train_tasks):
    transformers = pytest.importorskip("transformers")
    try:
        tokenizer = transformers.AutoTokenizer.from_pretrained(REAL_TOKENIZERS[family], local_files_only=True)
    except OSError:
        pytest.skip(f"the tokenizer of {family} is not in the local Hugging Face cache")
    from src.rl.tokens import render

    fam = FAMILIES[family]
    prompt = load_prompt("system", "v3")
    tasks = [next(t for t in train_tasks if t.category == c and t.id not in IGNORE_TASKS)
             for c in ("query", "update", "log", "create", "sprint", "bulk", "workflow", "refusal")]
    for task in tasks:
        messages, tools = sft_run.replay(task, family, prompt, AGENT)
        ids, mask = conversation_tokens(fam, tokenizer, messages, tools)
        for i, m in enumerate(messages):
            if m["role"] == "assistant":
                head = tokenizer(render(fam, tokenizer, messages[:i], tools, False, True),
                                 add_special_tokens=False)["input_ids"]
                assert ids[: len(head)] == head, task.id
        runs, start = [], None
        for p, m in enumerate(mask + [0]):
            if m and start is None:
                start = p
            elif not m and start is not None:
                runs.append(tokenizer.decode(ids[start:p]))
                start = None
        assert len(runs) == len(task.calls) + 1, task.id
        for text in runs:
            # The mask also has the newline after the stop token. The generation stops before it.
            assert text.rstrip().endswith(STOP_TEXT[family]), (task.id, text[-40:])
        masked = "".join(runs)
        for m in messages:
            if m["role"] == "tool" and len(m["content"]) > 20:
                assert m["content"] not in masked, task.id


class SftFakePolicy(FakePolicy):
    """logprobs give w - 1 for each model token. Thus the loss of a token is 1 - w."""

    def logprobs(self, ids, mask):
        self.calls += 1
        if self.calls in self.fail:
            raise torch.cuda.OutOfMemoryError("CUDA out of memory")
        return (self.w - 1).expand(sum(mask[1:]))


def sft_samples():
    return [Example("a", [1, 2, 3], [0, 1, 1]), Example("b", [1, 2, 3, 4, 5], [0, 1, 1, 1, 1])]


def test_sft_loss_is_the_mean_over_model_tokens():
    sft = sft_resolve({"model": SFT_MODEL})["sft"]
    policy = SftFakePolicy(set())
    opt = torch.optim.SGD([policy.w], lr=0.5)
    result = SftUpdater([policy], sft, opt, None).step(sft_samples())
    assert result["loss"] == pytest.approx(1.0) and result["model_tokens"] == 6 and result["update"] is True
    # The gradient of the mean loss is -1, so one SGD step with lr 0.5 gives w = 0.5.
    assert policy.w.item() == pytest.approx(0.5)


def test_sft_oom_skips_one_sample():
    policy = SftFakePolicy(fail={2})
    stats = sft_backward(policy, sft_samples() + sft_samples(), 12, 1.0)
    assert stats["oom"] == 1 and stats["samples"] == 3 and stats["tokens"] == 8


def test_sft_two_copies_get_the_same_weights():
    sft = sft_resolve({"model": SFT_MODEL})["sft"]
    a, b = SftFakePolicy(set()), SftFakePolicy(set())
    opt = torch.optim.SGD([b.w], lr=0.5)
    result = SftUpdater([a, b], sft, opt, None).step(sft_samples())
    assert result["lora_sync_max_diff"] == 0.0 and a.w.item() == b.w.item() == pytest.approx(0.5)


def test_sft_schedule():
    sft = sft_resolve({"model": SFT_MODEL})["sft"]
    assert schedule_steps(962, sft) == (61, 183, 6)
    assert lr_factor(0, 183, 6) == pytest.approx(1 / 6)
    assert lr_factor(5, 183, 6) == pytest.approx(1.0)
    assert 0 < lr_factor(182, 183, 6) < 1e-3
    w = torch.nn.Parameter(torch.zeros(1))
    opt = torch.optim.SGD([w], lr=1e-4)
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: lr_factor(s, 183, 6))
    lrs = []
    for _ in range(183):
        lrs.append(opt.param_groups[0]["lr"])
        opt.step()
        sched.step()
    assert lrs[0] == pytest.approx(1e-4 / 6) and lrs[5] == pytest.approx(1e-4) and lrs[-1] < 1e-7


class FakeSftLoop(SftLoop):
    def __init__(self, cfg, records, samples, clock, scores=(), losses=(), fail_at=None):
        super().__init__(cfg, records, samples, clock)
        self.scores, self.losses, self.fail_at = list(scores), list(losses), fail_at
        self.batches, self.best, self.final, self.saved = [], [], [], []
        self.score_hours = 0

    def train_step(self, batch):
        if self.fail_at == self.step + 1:
            raise RuntimeError("broken step")
        self.batches.append([s.task_id for s in batch])
        self.clock.now += 3600
        return {"loss": 1.0}

    def eval_loss(self):
        return {"loss": self.losses.pop(0) if self.losses else 1.0}

    def eval_score(self):
        self.clock.now += self.score_hours * 3600
        return {"score": self.scores.pop(0) if self.scores else 0.5}

    def save_checkpoint(self):
        self.saved.append(self.step)
        self.saved_step = self.step

    def save_best(self, info):
        self.best.append(info["epoch"])

    def save_final(self, info):
        self.final.append(info["epoch"])


def numbered(n):
    return [Example(f"t{i}", [1, 2], [0, 1]) for i in range(n)]


def sft_cfg(**sft):
    return sft_resolve({"model": SFT_MODEL, "sft": {"batch_size": 2, "eval_loss_every": 0, **sft}})


def rows(folder):
    return [json.loads(x) for x in (folder / "metrics.jsonl").read_text().splitlines()]


def test_sft_validation_rows(tmp_path):
    loop = FakeSftLoop(sft_cfg(epochs=2, eval_loss_every=1, batch_size=4), Records(tmp_path / "a"), numbered(8), Clock())
    assert loop.run() == "complete"
    kinds = [(r["kind"], r["step"]) for r in rows(tmp_path / "a") if r["kind"] != "step"]
    assert kinds == [("eval_loss", 1), ("eval_loss", 2), ("eval_score", 2), ("epoch", 2),
                     ("eval_loss", 3), ("eval_loss", 4), ("eval_score", 4), ("epoch", 4)]
    assert loop.saved == [2, 4] and loop.final == [2]
    loop = FakeSftLoop(sft_cfg(epochs=2, eval_score=False), Records(tmp_path / "b"), numbered(8), Clock())
    loop.run()
    assert not [r for r in rows(tmp_path / "b") if r["kind"] == "eval_score"]


@pytest.mark.parametrize("deadline", [2.5, 3.5])
def test_sft_deadline_and_continuation(tmp_path, deadline):
    cfg = sft_cfg(epochs=2, deadline_hours=deadline)
    full = FakeSftLoop(sft_cfg(epochs=2, deadline_hours=100), Records(tmp_path / "full"), numbered(8), Clock())
    full.run()
    first = FakeSftLoop(cfg, Records(tmp_path / "a"), numbered(8), Clock())
    assert first.run() == "deadline"
    steps = int(deadline) + 1
    assert first.step == steps and first.saved[-1] == steps
    # Only sft.deadline_hours can change between the jobs of one run.
    second = FakeSftLoop(sft_cfg(epochs=2, deadline_hours=100), Records(tmp_path / "b"), numbered(8), Clock())
    second.set_state(json.loads(json.dumps(first.state())))
    assert second.run() == "complete"
    assert first.batches + second.batches == full.batches
    scores = [r["epoch"] for d in ("a", "b") for r in rows(tmp_path / d) if r["kind"] == "eval_score"]
    assert scores == [1, 2] and second.final == [2]


def test_sft_validation_that_does_not_fit_goes_to_the_next_job(tmp_path):
    first = FakeSftLoop(sft_cfg(epochs=2, deadline_hours=6.5), Records(tmp_path / "a"), numbered(4), Clock())
    first.score_hours = 2
    # Epoch 1: 2 steps and a validation of 2 hours. Epoch 2 ends at 6 hours, and its validation does not fit.
    assert first.run() == "deadline" and first.state()["pending"] == 1 and first.final == []
    second = FakeSftLoop(sft_cfg(epochs=2, deadline_hours=100), Records(tmp_path / "b"), numbered(4), Clock())
    second.set_state(json.loads(json.dumps(first.state())))
    assert second.run() == "complete" and second.batches == [] and second.final == [2]


def test_sft_best_epoch(tmp_path):
    loop = FakeSftLoop(sft_cfg(), Records(tmp_path / "a"), numbered(4), Clock(), scores=[0.5, 0.6, 0.55])
    loop.run()
    assert loop.best == [1, 2] and loop.best_epoch == 2 and loop.final == [3]
    loop = FakeSftLoop(sft_cfg(), Records(tmp_path / "c"), numbered(4), Clock(), scores=[0.5, 0.5, 0.5],
                       losses=[3, 2, 2.5])
    loop.run()
    assert loop.best == [1, 2]
    loop = FakeSftLoop(sft_cfg(eval_score=False), Records(tmp_path / "b"), numbered(4), Clock(), losses=[3, 2, 2.5])
    loop.run()
    assert loop.best == [1, 2] and loop.best_loss == 2


def test_sft_resume_config_check():
    a = sft_cfg()
    check_resume(a, sft_cfg(deadline_hours=2))
    with pytest.raises(ConfigError, match="sft.learning_rate"):
        check_resume(a, sft_cfg(learning_rate=2e-4))
    with pytest.raises(ConfigError, match="sft.epochs"):
        check_resume(a, sft_cfg(epochs=4))


def test_sft_error_in_a_step(tmp_path, monkeypatch):
    monkeypatch.setattr(sft_run, "load_tokenizer", lambda model: FakeTokenizer())
    made = []

    def fake_start(cfg, records, run, samples, val_samples, val_tasks, prompt, resume):
        made.append(FakeSftLoop(cfg, records, samples, Clock(), fail_at=2))
        return made[0]

    monkeypatch.setattr(sft_run, "start_loop", fake_start)
    config = write_sft_config(tmp_path, limit=4, eval_limit=1, batch_size=2, max_sample_tokens=100000)
    assert sft_run.main([str(config), "--output", str(tmp_path / "out")]) == 0
    status = json.loads((tmp_path / "out" / "status.json").read_text())
    assert status["status"] == "error" and "broken step" in status["error"] and status["step"] == 1
    assert made[0].saved == [1]


# idm-pro-049: the strict answer check, the task filter, the validation at step 0 and the start check

def query_tasks(tasks, kind):
    return [t for t in tasks if t.category == "query" and t.expected_answer.type == kind]


def test_strict_check_accepts_all_reference_answers(train_tasks, validation_tasks):
    from src.environment import load_board
    from src.tasks import board_path
    from src.verifier import strict_answer_check

    for task in [t for t in train_tasks + validation_tasks if t.category == "query"]:
        ok, reason = strict_answer_check(task, task.reference_answer, load_board(board_path(task.board)))
        assert ok, f"{task.id}: {reason}"


@pytest.mark.parametrize("kind, good, bad", [
    ("number", "Jest {v} zadań z labelem p1.", "Jest {v} albo {w} zadań."),
    ("time", "Zalogowano {v}h.", "Zalogowano {v}h albo {w}h."),
    ("value", "Ma priorytet {v}.", "Ma priorytet {v} albo {w}."),
])
def test_strict_check_rejects_a_list(train_tasks, kind, good, bad):
    from src.environment import load_board
    from src.tasks import board_path
    from src.verifier import check_answer, strict_answer_check

    task = query_tasks(train_tasks, kind)[0]
    board = load_board(board_path(task.board))
    value = task.expected_answer.value
    v = value // 3600 if kind == "time" else value
    w = "Lowest" if kind == "value" else v + 1
    assert strict_answer_check(task, good.format(v=v), board)[0]
    assert check_answer(task.expected_answer.model_dump(), bad.format(v=v, w=w), board)[0]
    assert not strict_answer_check(task, bad.format(v=v, w=w), board)[0]


def test_strict_check_value_needs_a_complete_word_group(train_tasks):
    from src.environment import load_board
    from src.tasks import board_path
    from src.verifier import strict_answer_check

    task = next(t for t in query_tasks(train_tasks, "value") if t.expected_answer.value == "High")
    board = load_board(board_path(task.board))
    assert not strict_answer_check(task, "Priorytet Highest.", board)[0]


def test_strict_check_person(train_tasks):
    from src.environment import load_board
    from src.tasks import board_path
    from src.verifier import strict_answer_check

    task = query_tasks(train_tasks, "person")[0]
    board = load_board(board_path(task.board))
    name = task.expected_answer.value
    other = next(p.display_name for p in board.persons if p.display_name not in (name, task.author)
                 and p.display_name.split()[0] != name.split()[0])
    assert strict_answer_check(task, f"Osoba: {name}. Pyta {task.author}.", board)[0]
    assert not strict_answer_check(task, f"{name} albo {other}", board)[0]
    assert not strict_answer_check(task, f"{name} albo {other.split()[0]}", board)[0]


def test_strict_reward_only_with_the_option(train_tasks):
    task = query_tasks(train_tasks, "number")[0]
    value = task.expected_answer.value
    prompt = load_prompt("system", "v3")
    answer = f"Jest {value} albo {value + 1}."
    loose = run_one(ScriptedModel([answer]), task, 0, prompt, AGENT, "binary")
    strict = run_one(ScriptedModel([answer]), task, 0, prompt, AGENT, "binary", strict=True)
    assert loose.reward == 1.0 and loose.strict_reject and loose.grade == "correct"
    assert strict.reward == 0.0 and strict.strict_reject and strict.grade == "correct"
    assert group_stats([loose, strict])["strict_rejects"] == 2


def test_config_of_idm_pro_049():
    rl = resolve({"model": MODEL})["rl"]
    assert rl["ignore_tasks"] == IGNORE_TASKS and rl["strict_answers"] is False
    assert rl["eval_max_context_tokens"] == rl["max_context_tokens"] == 8192
    rl = resolve({"model": MODEL, "rl": {"eval_max_context_tokens": 32768, "ignore_tasks": None}})["rl"]
    assert rl["eval_max_context_tokens"] == 32768 and rl["ignore_tasks"] == []


def test_validation_context_limit_is_separate():
    engine = FakeEngine(max_context=20)
    engine.context_ceiling = 100
    messages = [{"role": "system", "content": "s" * 30}, {"role": "user", "content": "u"}]
    with pytest.raises(ContextLimit):
        engine.model_for_rollout(0).generate(messages, [])
    assert engine.model_for_rollout(0, 0.0, 100).generate(messages, []).text == "ok"
    assert engine.model_for_rollout(0, 0.0, 500).max_context == 100


class ValidatingLoop(FakeLoop):
    def __init__(self, *args):
        super().__init__(*args)
        self.validated = []

    def validate(self):
        self.validated.append(self.step)
        return {"score": 0.5}


def test_validation_at_step_0_and_at_the_end(tmp_path):
    cfg = resolve({"model": MODEL, "rl": {"steps": 5, "save_every": 2, "eval_every": 2, "eval_at_start": True,
                                          "deadline_hours": 100}})
    loop = ValidatingLoop(cfg, Records(tmp_path), Clock(), [])
    assert loop.run() == "complete"
    assert loop.validated == [0, 2, 4, 5] and loop.best_step == 0


def test_lora_cover_and_start_check():
    from src.rl.train import StartCheckError, lora_cover, start_check

    class Lora(torch.nn.Module):
        def __init__(self, n):
            super().__init__()
            self.base_layer = torch.nn.Linear(n, n, bias=False)
            self.lora_A = torch.nn.ModuleDict({"default": torch.nn.Linear(n, 1, bias=False)})

    class Net(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.q_proj = Lora(4)
            self.gate = torch.nn.Linear(4, 4, bias=False)
            self.vision_proj = torch.nn.Linear(8, 8, bias=False)
            self.lm_head = torch.nn.Linear(4, 9, bias=False)

        def get_output_embeddings(self):
            return self.lm_head

    assert lora_cover(Net(), r".*(vision|audio|visual).*") == 0.5

    class Tok:
        unk_token_id = 0

        def convert_tokens_to_ids(self, token):
            return {"<|im_end|>": 7}.get(token, 0)

        def convert_ids_to_tokens(self, i):
            return {7: "<|im_end|>"}.get(i, "?")

    full = Net()
    full.gate = Lora(4)
    policy = SimpleNamespace(family=FAMILIES["bielik"], tokenizer=Tok(), model=full, stop=[2, 7])
    assert start_check(policy, [7])["lora_cover"] == 1.0
    with pytest.raises(StartCheckError, match="stop ids"):
        start_check(SimpleNamespace(**{**vars(policy), "stop": [2]}))
    with pytest.raises(StartCheckError, match="LoRA cover"):
        start_check(SimpleNamespace(**{**vars(policy), "model": Net()}))


def test_sft_score_only_config(tmp_path):
    with pytest.raises(ConfigError, match="needs model.adapters"):
        sft_resolve({"model": MODEL}, score_only=True)
    cfg = sft_resolve({"model": {**MODEL, "adapters": ["/a", "/b"]}}, score_only=True)
    assert cfg["model"]["adapters"] == ["/a", "/b"] and cfg["sft"]["eval_max_context_tokens"] == 32768
    bad = tmp_path / "bad.yaml"
    bad.write_text("model: {family: bielik, path: /m}\n")
    assert sft_run.main([str(bad), "--output", str(tmp_path / "out"), "--score-only"]) == 0
    status = json.loads((tmp_path / "out" / "status.json").read_text())
    assert status["status"] == "error" and "adapters" in status["error"]


def test_merged_weights_keep_no_index_of_the_base(tmp_path):
    from src.rl.policy import Policy

    base = tmp_path / "base"
    base.mkdir()
    for name in ("config.json", "tokenizer.json", "model.safetensors.index.json", "model-00001-of-00002.safetensors"):
        (base / name).write_text("{}")

    def save_pretrained(folder):
        folder.mkdir(parents=True)
        (folder / "config.json").write_text('{"merged": true}')
        (folder / "model.safetensors").write_text("weights")

    policy = SimpleNamespace(path=str(base), base=SimpleNamespace(save_pretrained=save_pretrained))
    Policy.save_merged(policy, tmp_path / "merged")
    names = sorted(f.name for f in (tmp_path / "merged").iterdir())
    assert names == ["config.json", "model.safetensors", "tokenizer.json"]
    assert json.loads((tmp_path / "merged" / "config.json").read_text()) == {"merged": True}


def test_group_stats_skip_a_group_without_reward(train_tasks):
    task = first(train_tasks, "query")
    good = [Rollout(task=task, group=0, reward=r) for r in (1.0, 0.0)]
    # The engine failed in one rollout of group 1, so the loop removed the reward of the full group.
    failed = [Rollout(task=task, group=1, reward=None, engine_error="APIError: x"), Rollout(task=task, group=1, reward=None)]
    stats = group_stats(good + failed)
    assert stats["mean_reward"] == 0.5 and stats["valid_rollouts"] == 2 and stats["mixed_share"] == 0.5
    assert stats["engine_errors"] == 1 and stats["engine_error_example"] == "APIError: x"


def test_record_solved_and_resume_from_old_rollouts(tmp_path, train_tasks):
    cfg = resolve({"model": MODEL, "rl": {"group": 2}})
    loop = FakeLoop(cfg, Records(tmp_path), Clock(), [])
    task = train_tasks[0]
    rollouts = [Rollout(task=task, group=0, reward=1.0), Rollout(task=task, group=0, reward=1.0),
                Rollout(task=task, group=1, reward=1.0), Rollout(task=task, group=1, reward=0.0),
                Rollout(task=task, group=2, reward=1.0), Rollout(task=task, group=2, reward=None)]
    loop.record_solved([5, 7, 9], rollouts)
    assert loop.solved == {5} and loop.state()["solved"] == [5]
    from src.rl.train import solved_from_rollouts

    run = tmp_path / "run"
    (run / "checkpoints" / "step-2").mkdir(parents=True)
    rows = [{"step": 1, "task_id": train_tasks[3].id, "reward": 1.0}] * 2 + [
        {"step": 2, "task_id": train_tasks[4].id, "reward": r} for r in (1.0, 0.0)]
    (run / "rollouts.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    assert solved_from_rollouts(run / "checkpoints" / "step-2", train_tasks[:10], 2) == {3}


def test_skip_solved_in_the_loop(tmp_path):
    cfg = resolve({"model": MODEL, "rl": {"steps": 100, "epochs": 3, "tasks_per_step": 10, "skip_solved": True,
                                          "save_every": 100, "eval_every": 0, "deadline_hours": 1000}})
    loop = FakeLoop(cfg, Records(tmp_path), Clock(), [])
    # A resumed run in epoch 1 after 4 steps: 80 of the 100 tasks are solved.
    loop.epoch, loop.position, loop.step, loop.order = 1, 0, 10, None
    loop.solved = set(range(80))
    assert loop.run() == "complete"
    # Epochs 1 and 2 have only the 20 tasks that are not solved: 2 steps each.
    assert loop.step == 14 and loop.epoch == 3
