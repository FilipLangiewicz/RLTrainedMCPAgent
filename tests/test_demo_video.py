"""Tests of the demo video. The test of the video needs Playwright. Without Playwright, the test is skipped."""

import asyncio
import json
import urllib.parse

import pytest

from src.demo_video import (
    Scene,
    describe_call,
    describe_result,
    replay,
    script,
    substitute_keys,
)
from src.environment import load_board
from src.tasks import board_path, load_tasks
from src.tools import TOOL_NAMES, apply_calls, build_server

TASKS = {t.id: t for t in load_tasks("test") if t.board == "test-data"}


def recorded(task, text_before_calls=""):
    """A trajectory in the format of the evaluation, made from the reference calls of a task on the simulator."""
    board = load_board(board_path(task.board))
    results = apply_calls(board, [c.model_dump() for c in task.calls])
    messages = [{"role": "system", "content": "x"}, {"role": "user", "content": task.instruction}]
    records = []
    for step, (call, result) in enumerate(zip(task.calls, results), start=1):
        messages.append({"role": "assistant", "content": text_before_calls if step == 1 else ""})
        records.append({"step": step, "name": call.name, "arguments": call.arguments, "result": result.text,
                        "is_error": result.is_error})
    messages.append({"role": "assistant", "content": task.reference_answer})
    return {"instruction": task.instruction, "messages": messages, "tool_calls": records,
            "final_answer": task.reference_answer, "stop_reason": "answer"}


def test_each_tool_has_a_polish_description():
    for name in TOOL_NAMES:
        text = describe_call(name, {"issue_key": "DATA-5", "jql": "project = DATA", "query": "Igor"})
        assert text and not text.startswith("Nieznane"), name
    assert describe_call("jira_update_issue", {"issue_key": "DATA-5", "fields": '{"priority": {"name": "High"}}'}) \
        == "Zmieniam DATA-5: priority = High"
    assert describe_call("jira_get_issue", "not json").startswith("Wywołanie jira_get_issue z błędnymi")


def test_results_and_errors_get_short_texts():
    assert describe_result("jira_search", '{"issues": []}', False) == ("result", "Nic nie znaleziono.")
    assert describe_result("jira_search", '{"issues": [{"key": "DATA-1"}, {"key": "DATA-2"}]}', False) \
        == ("result", "Znaleziono 2: DATA-1, DATA-2")
    kind, text = describe_result("jira_update_issue", "Error calling tool 'update_issue': Could not find account", True)
    assert kind == "error" and "Could not find account" in text


def test_script_follows_the_recorded_run():
    task = TASKS["test-149"]
    scenes = script(recorded(task, "Najpierw znajdę zadania Edyty."), "Demo")
    kinds = [s.kind for s in scenes]
    assert kinds[:3] == ["title", "instruction", "model"] and kinds[-1] == "answer"
    assert [s.call["name"] for s in scenes if s.call] == [c.name for c in task.calls]
    assert scenes[2].text == "Najpierw znajdę zadania Edyty."
    assert all(2.5 <= s.seconds <= 9 for s in scenes)


def test_script_of_a_run_without_an_answer():
    traj = recorded(TASKS["test-127"])
    traj["stop_reason"] = "loop_same"
    assert script(traj, "Demo")[-1].text == "Agent skończył bez odpowiedzi: loop_same."


def test_new_keys_of_the_replay_replace_the_recorded_keys():
    args = {"sprint_id": "72", "issue_keys": "DATA-41,DATA-5"}
    assert substitute_keys(args, {"DATA-41": "DATA-44"}) == {"sprint_id": "72", "issue_keys": "DATA-44,DATA-5"}


def test_replay_records_a_video_with_the_subtitles(tmp_path):
    pytest.importorskip("playwright")
    task = TASKS["test-141"]
    board = load_board(board_path(task.board))
    board._last_number = 42  # The replay gets other new keys than the recorded run.
    scenes = script(recorded(task, "Tworzę zadanie i dodaję je do sprintu."), "Odtworzenie: test-141")

    opened = []

    def url_for(call, result_text):
        opened.append(json.dumps(call["arguments"]))
        page = f"<h1>{call['name']}</h1><pre>{result_text[:300]}</pre>"
        return "data:text/html;charset=utf-8," + urllib.parse.quote(page)

    try:
        video, shown = asyncio.run(replay(scenes, build_server(board), url_for, "data:text/html,<h1>Start</h1>",
                                          tmp_path, speed=0.05))
    except Exception as e:  # The browser of Playwright is not installed in each environment.
        if "Executable doesn't exist" in str(e):
            pytest.skip("no browser of Playwright")
        raise
    assert video.exists() and video.stat().st_size > 0
    assert [k for k, _ in shown].count("error") == 0
    created = next(text for kind, text in shown if text.startswith("Utworzono"))
    assert created == "Utworzono DATA-43."
    assert board.find_issue("DATA-43").sprint == "72", "the call after the create used the key of the replay"
    assert any("DATA-43" in url for url in opened) and not any("DATA-41" in url for url in opened)
    assert not any("DATA-41" in text for kind, text in shown if kind == "call")
    assert shown[-1] == ("answer", Scene("answer", task.reference_answer.replace("DATA-41", "DATA-43")).text)
    assert json.dumps(shown, ensure_ascii=False).count("Agent") == 0


def test_script_ends_with_the_verdict():
    scenes = script(recorded(TASKS["test-127"]), "Demo", "Niepoprawnie: brak priorytetu", correct=False)
    assert scenes[-1].kind == "error" and scenes[-1].label == "Ocena"


def test_script_names_the_author_of_the_task():
    scenes = script(recorded(TASKS["test-127"]), "Demo", author="Joanna Kurek")
    assert scenes[1].label == "Joanna Kurek pisze do asystenta"
    assert script(recorded(TASKS["test-127"]), "Demo")[1].label == "Polecenie"
