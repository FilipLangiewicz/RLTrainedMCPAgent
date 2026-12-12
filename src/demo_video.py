"""Video of one recorded task: replay the tool calls of a trajectory on the real project and record the browser.

Subtitles at the bottom of the video tell what the agent says and does. They show the instruction, the text of the
model, each tool call, each result or error, and the final answer. A template gives the description of a call in Polish. It has
another style than the text of the model, so that a viewer can see which text the model wrote.

The video is a replay: the calls are the calls of the recorded run, in the same order, on the same start state.
The title card tells this. Playwright is not in the lock of the repository. Run this module with
`uv run --no-project --with playwright python -m src.demo_video ...`. It does not change `.venv`.
"""

import argparse
import asyncio
import json
import os
import random
import re
import shutil
import subprocess
import urllib.parse
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

STATE_FILE = Path(".auth/jira-state.json")
VIEWPORT = {"width": 1280, "height": 720}
KEY_RE = re.compile(r"\b[A-Z][A-Z0-9_]+-\d+\b")

# The subtitle box. The function makes the box again if the page removed it.
SHOW_JS = """([kind, label, text]) => {
  let box = document.getElementById('demo-subtitle');
  if (!box) {
    box = document.createElement('div');
    box.id = 'demo-subtitle';
    box.style.cssText = 'position:fixed;left:50%;bottom:36px;transform:translateX(-50%);max-width:86%;' +
      'z-index:2147483647;padding:14px 26px;border-radius:10px;background:rgba(0,0,0,0.78);color:#fff;' +
      'font:500 25px/1.35 "Segoe UI",Arial,sans-serif;text-align:center;box-shadow:0 4px 18px rgba(0,0,0,0.4);' +
      'pointer-events:none;white-space:pre-wrap';
    document.body.appendChild(box);
  }
  const colors = {title: '#ffffff', instruction: '#ffd54f', model: '#ffffff', call: '#b0bec5',
                  result: '#80cbc4', error: '#ff8a65', answer: '#a5d6a7'};
  box.style.fontStyle = kind === 'call' ? 'italic' : 'normal';
  box.style.fontSize = kind === 'title' ? '30px' : '25px';
  box.innerHTML = '';
  if (label) {
    const head = document.createElement('div');
    head.textContent = label;
    head.style.cssText = 'font-size:16px;letter-spacing:1px;text-transform:uppercase;opacity:0.85;margin-bottom:4px;' +
      'font-style:normal;color:' + colors[kind];
    box.appendChild(head);
  }
  const body = document.createElement('div');
  body.textContent = text;
  body.style.color = colors[kind];
  box.appendChild(body);
}"""


@dataclass
class Scene:
    kind: Literal["title", "instruction", "model", "call", "result", "error", "answer"]
    text: str
    call: dict | None = None
    recorded_result: str | None = None
    labels: dict = field(default_factory=lambda: {
        "title": "", "instruction": "Polecenie", "model": "Agent", "call": "Agent wywołuje narzędzie",
        "result": "Wynik", "error": "Błąd", "answer": "Odpowiedź agenta"})

    @property
    def label(self) -> str:
        return self.labels[self.kind]

    @property
    def seconds(self) -> float:
        """Time to read the subtitle: about 3 words in a second, at least 2.5 s and at most 9 s."""
        return min(9.0, max(2.5, len(self.text.split()) / 3 + 1))


def _short(text: str, limit: int = 220) -> str:
    text = " ".join(str(text).split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


def _fields(text) -> str:
    try:
        value = json.loads(text) if isinstance(text, str) else text
    except json.JSONDecodeError:
        return _short(text, 120)
    if not isinstance(value, dict):
        return _short(text, 120)
    parts = []
    for k, v in value.items():
        if isinstance(v, dict):
            v = v.get("name", json.dumps(v, ensure_ascii=False))
        parts.append(f"{k} = {', '.join(v) if isinstance(v, list) else v}")
    return "; ".join(parts)


def describe_call(name: str, args) -> str:
    """A short Polish description of a tool call."""
    if not isinstance(args, dict):
        return f"Wywołanie {name} z błędnymi argumentami: {_short(args, 120)}"
    a = {k: v for k, v in args.items() if v is not None}
    texts = {
        "jira_search": lambda: f"Szukam zgłoszeń: {a.get('jql', '')}",
        "jira_get_issue": lambda: f"Otwieram zgłoszenie {a.get('issue_key', '?')}",
        "jira_search_assignable_users": lambda: f"Szukam osoby: „{a.get('query', '')}”",
        "jira_get_agile_boards": lambda: f"Szukam tablicy projektu {a.get('project_key', '')}".strip(),
        "jira_get_sprints_from_board": lambda: f"Sprawdzam sprinty tablicy {a.get('board_id', '')}".strip(),
        "jira_get_transitions": lambda: f"Sprawdzam, na jakie statusy można przestawić {a.get('issue_key', '?')}",
        "jira_get_worklog": lambda: f"Czytam zalogowany czas w {a.get('issue_key', '?')}",
        "jira_create_issue": lambda: f"Tworzę zgłoszenie ({a.get('issue_type', '?')}): {a.get('summary', '')}",
        "jira_update_issue": lambda: f"Zmieniam {a.get('issue_key', '?')}: {_fields(a.get('fields', ''))}",
        "jira_transition_issue": lambda: f"Zmieniam status {a.get('issue_key', '?')} (przejście {a.get('transition_id')})",
        "jira_add_comment": lambda: f"Dodaję komentarz do {a.get('issue_key', '?')}: „{_short(a.get('body', ''), 140)}”",
        "jira_add_worklog": lambda: f"Loguję {a.get('time_spent', '?')} na {a.get('issue_key', '?')}",
        "jira_add_issues_to_sprint": lambda: f"Przenoszę {a.get('issue_keys', '?')} do sprintu {a.get('sprint_id', '?')}",
        "jira_move_issues_to_backlog": lambda: f"Przenoszę {a.get('issue_keys', '?')} do backlogu",
    }
    return texts[name]() if name in texts else f"Nieznane narzędzie: {name}"


def describe_result(name: str, text: str, is_error: bool) -> tuple[str, str]:
    """The kind and a short Polish text of a tool result."""
    if is_error:
        return "error", _short(text.removeprefix("Error: "), 200)
    try:
        value = json.loads(text)
    except json.JSONDecodeError:
        return "result", _short(text, 160)
    if name == "jira_search":
        keys = [i.get("key") for i in value.get("issues", [])]
        if not keys:
            return "result", "Nic nie znaleziono."
        return "result", f"Znaleziono {len(keys)}: {', '.join(keys[:8])}{' …' if len(keys) > 8 else ''}"
    if name == "jira_search_assignable_users":
        names = [u.get("display_name") for u in value.get("users", [])]
        return "result", f"Osoby: {', '.join(names)}" if names else "Nie ma takiej osoby."
    if name == "jira_get_issue":
        status = (value.get("status") or {}).get("name")
        assignee = (value.get("assignee") or {}).get("display_name")
        return "result", _short(f"{value.get('key')}: {value.get('summary', '')}. Status: {status}. Przypisane: {assignee}.")
    if name == "jira_get_sprints_from_board" and isinstance(value, list):
        return "result", "; ".join(f"{s.get('name')} ({s.get('state')}, id {s.get('id')})" for s in value)
    if name == "jira_get_agile_boards" and isinstance(value, list):
        return "result", "; ".join(f"{b.get('name')} (id {b.get('id')})" for b in value) or "Brak tablicy."
    if name == "jira_get_transitions" and isinstance(value, list):
        return "result", ", ".join(f"{t.get('name')} ({t.get('id')})" for t in value)
    if name == "jira_get_worklog":
        seconds = sum(w.get("time_spent_seconds", 0) for w in value.get("worklogs", []))
        return "result", f"Zalogowano razem {seconds / 3600:g} h."
    if name == "jira_create_issue":
        return "result", f"Utworzono {(value.get('issue') or {}).get('key')}."
    return "result", _short(value.get("message", "Gotowe.") if isinstance(value, dict) else "Gotowe.", 160)


def script(trajectory: dict, title: str, verdict: str | None = None, correct: bool = True,
           author: str | None = None) -> list[Scene]:
    """The scenes of the video in the order of the recorded run. `verdict` adds the grade of the verifier at the end.

    `author` is the person who gives the task. The browser of the video shows Jira as this person sees it.
    """
    instruction = Scene("instruction", trajectory["instruction"])
    if author:
        instruction.labels = {**instruction.labels, "instruction": f"{author} pisze do asystenta"}
    scenes = [Scene("title", title), instruction]
    texts = [m.get("content") or "" for m in trajectory.get("messages", []) if m.get("role") == "assistant"]
    records = trajectory.get("tool_calls", [])
    for step in range(1, max([r["step"] for r in records], default=0) + 1):
        text = texts[step - 1] if step - 1 < len(texts) else ""
        if text.strip():
            scenes.append(Scene("model", _short(text, 300)))
        for r in (r for r in records if r["step"] == step):
            scenes.append(Scene("call", describe_call(r["name"], r["arguments"]),
                                call={"name": r["name"], "arguments": r["arguments"]}, recorded_result=r["result"]))
    if trajectory.get("stop_reason") == "answer":
        scenes.append(Scene("answer", _short(trajectory.get("final_answer") or "(pusta odpowiedź)", 400)))
    else:
        scenes.append(Scene("answer", f"Agent skończył bez odpowiedzi: {trajectory.get('stop_reason')}."))
    if verdict:
        scenes.append(Scene("result" if correct else "error", verdict, labels={**Scene("result", "").labels,
                                                                              "result": "Ocena", "error": "Ocena"}))
    return scenes


def substitute_keys(arguments, keys: dict[str, str]):
    """Replace the issue keys of the recorded run by the keys of the replay, for example of a new issue."""
    if not keys:
        return arguments
    text = json.dumps(arguments, ensure_ascii=False)
    text = KEY_RE.sub(lambda m: keys.get(m.group(0), m.group(0)), text)
    return json.loads(text)


def _created_key(text: str) -> str | None:
    try:
        return (json.loads(text).get("issue") or {}).get("key")
    except (json.JSONDecodeError, AttributeError):
        return None


def jira_url(site: str, project_key: str, board_id: str | None):
    """The page that shows the effect of a call on real Jira."""
    backlog = f"{site}/jira/software/projects/{project_key}/boards/{board_id}/backlog" if board_id else None

    def url_for(call: dict, result_text: str) -> str | None:
        name, args = call["name"], call["arguments"] if isinstance(call["arguments"], dict) else {}
        if name == "jira_search" and args.get("jql"):
            return f"{site}/issues/?jql={urllib.parse.quote(args['jql'])}"
        if name == "jira_create_issue":
            key = _created_key(result_text)
            return f"{site}/browse/{key}" if key else None
        if name in ("jira_add_issues_to_sprint", "jira_move_issues_to_backlog", "jira_get_sprints_from_board",
                    "jira_get_agile_boards"):
            return backlog
        if args.get("issue_key"):
            return f"{site}/browse/{args['issue_key']}"
        return None
    return url_for


async def show(page, scene: Scene, speed: float = 1.0) -> None:
    # Jira changes the page by itself after a load, and this can remove the subtitle. Thus check it each 0.5 s.
    args = [scene.kind, scene.label, scene.text]
    await _put_subtitle(page, args, force=True)
    steps = max(1, int(scene.seconds * speed / 0.5))
    for _ in range(steps):
        await page.wait_for_timeout(500)
        await _put_subtitle(page, args)


async def _put_subtitle(page, args: list[str], force: bool = False) -> None:
    for _ in range(10):
        try:
            if force or not await page.evaluate("() => !!document.getElementById('demo-subtitle')"):
                await page.evaluate(SHOW_JS, args)
            return
        except Exception:  # the page changed during the call
            await page.wait_for_timeout(300)
    raise RuntimeError("the page did not take the subtitle")


async def _browser(p, headless: bool, **options):
    """A browser and a context that look like a normal Chrome of a person in Poland.

    A headless browser tells the site "HeadlessChrome" and sets `navigator.webdriver`. Then Jira can show a captcha.
    """
    browser = await p.chromium.launch(headless=headless, args=["--disable-blink-features=AutomationControlled"])
    agent = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
             f"Chrome/{browser.version} Safari/537.36")
    context = await browser.new_context(viewport=VIEWPORT, user_agent=agent, locale="pl-PL",
                                        timezone_id="Europe/Warsaw", **options)
    return browser, context


async def _pause(page, low_ms: int = 800, high_ms: int = 2500) -> None:
    await page.wait_for_timeout(random.randint(low_ms, high_ms))


async def replay(scenes: list[Scene], server, url_for, start_url: str, video_dir: Path, state_file: Path | None = None,
                 speed: float = 1.0, headless: bool = True) -> tuple[Path, list[tuple[str, str]]]:
    """Run the calls through the tool server and record the browser. Return the video file and the subtitles."""
    import mcp
    from playwright.async_api import async_playwright

    from src.agent import _result_text

    shown: list[tuple[str, str]] = []
    keys: dict[str, str] = {}
    async with async_playwright() as p, mcp.Client(server) as client:
        browser, context = await _browser(p, headless, record_video_dir=str(video_dir), record_video_size=VIEWPORT,
                                          storage_state=str(state_file) if state_file else None)
        page = await context.new_page()
        await page.goto(start_url)
        await page.wait_for_timeout(3000)
        for scene in scenes:
            if keys and scene.kind in ("model", "answer"):
                scene = Scene(scene.kind, re.sub(r"\b[A-Z][A-Z0-9]+-\d+\b", lambda m: keys.get(m[0], m[0]), scene.text))
            if keys and scene.call is not None:
                live = substitute_keys(scene.call["arguments"], keys)
                scene = Scene("call", describe_call(scene.call["name"], live), call=scene.call,
                              recorded_result=scene.recorded_result)
            await show(page, scene, speed)
            shown.append((scene.kind, scene.text))
            if scene.call is None:
                continue
            arguments = substitute_keys(scene.call["arguments"], keys)
            response = await client.call_tool(scene.call["name"], arguments if isinstance(arguments, dict) else {})
            text = _result_text(response)
            recorded, live = _created_key(scene.recorded_result or ""), _created_key(text)
            if recorded and live and recorded != live:
                keys[recorded] = live
            url = url_for({**scene.call, "arguments": arguments}, text)
            if url:
                await page.goto(url)
                try:  # Jira loads the content of a page after the load event.
                    await page.wait_for_load_state("networkidle", timeout=8000)
                except Exception:
                    pass
            kind, summary = describe_result(scene.call["name"], text, bool(response.is_error))
            result = Scene(kind, summary)
            await show(page, result, speed)
            shown.append((result.kind, result.text))
        video = await page.video.path()
        await context.close()
        await browser.close()
    return Path(video), shown


def to_mp4(video: Path, output: Path) -> Path:
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.suffix != ".mp4" or not shutil.which("ffmpeg"):
        shutil.copy(video, output.with_suffix(".webm"))
        return output.with_suffix(".webm")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    str(output)], check=True)
    return output


async def login(state_file: Path, site: str, email: str | None = None, name: str | None = None,
                code_file: Path | None = None, wait_s: int = 300) -> None:
    """Log in to Jira in a browser window and keep the login state in a file that git ignores.

    With an e-mail, the form gets the e-mail and the password of `JIRA_DEMO_PASSWORD`. A person can still type a code
    from the mailbox in the window, or put it into `code_file`. The state is kept only if the account has the display
    name `name`. A screenshot of the login page goes next to the state file, so a person can see the step.
    """
    from playwright.async_api import async_playwright

    async with async_playwright() as p:
        browser, context = await _browser(p, headless=False)
        page = await context.new_page()
        await page.goto(site)
        if email:
            await _pause(page, 2000, 4000)
            await page.locator("input[name=username]").press_sequentially(email, delay=random.randint(90, 180))
            await _pause(page)
            await page.locator("#login-submit").click()
            password = page.locator("input[name=password]")
            await password.wait_for(state="visible")
            await _pause(page)
            await password.press_sequentially(os.environ["JIRA_DEMO_PASSWORD"], delay=random.randint(90, 180))
            await _pause(page)
            await page.locator("#login-submit").click()
        shot = state_file.with_suffix(".png")
        state_file.parent.mkdir(parents=True, exist_ok=True)
        for _ in range(wait_s // 2):
            if page.url.startswith(site):
                break
            await page.screenshot(path=str(shot))
            if code_file and code_file.exists():
                field = page.locator("input:visible:not([type=password]):not([name=username])").first
                if await field.count():
                    await field.click()
                    await page.keyboard.type(code_file.read_text().strip(), delay=random.randint(150, 300))
                    await page.keyboard.press("Enter")
                    code_file.unlink()
            await page.wait_for_timeout(2000)
        await page.wait_for_url(lambda url: url.startswith(site), timeout=5000)
        me = await page.evaluate("fetch('/rest/api/3/myself').then(r => r.json())")
        if name and me.get("displayName") != name:
            await browser.close()
            raise SystemExit(f"the login is the account {me.get('displayName')!r}, not {name!r}")
        state_file.parent.mkdir(parents=True, exist_ok=True)
        await context.storage_state(path=str(state_file))
        await browser.close()
        print("logged in as", me.get("displayName"))


def main(argv: list[str] | None = None) -> None:
    from src.remote import agent_env, make_remote

    parser = argparse.ArgumentParser(description="Record a video of a recorded task on the real project.")
    sub = parser.add_subparsers(dest="command", required=True)
    log = sub.add_parser("login", help="log in to Jira one time and keep the login state")
    log.add_argument("--state", type=Path, default=STATE_FILE)
    log.add_argument("--email", help="fill the login form; the password comes from JIRA_DEMO_PASSWORD")
    log.add_argument("--name", help="the expected display name of the account")
    log.add_argument("--code-file", type=Path, help="a file with the code from the mailbox, if Jira asks for it")
    rec = sub.add_parser("record", help="replay a trajectory and record the video")
    rec.add_argument("trajectory", type=Path, help="a JSON file with one trajectory of the evaluation")
    rec.add_argument("--board", default="test-data")
    rec.add_argument("--server", nargs="+", default=None)
    rec.add_argument("--title", required=True, help="for example: 'Qwen3.5-4B po RL, zadanie test-149, job 301'")
    rec.add_argument("--verdict", help="the grade of the verifier, shown at the end, for example 'Poprawnie'")
    rec.add_argument("--incorrect", action="store_true", help="show the verdict in the color of an error")
    rec.add_argument("--author", help="the person who gives the task; use the login state of this person")
    rec.add_argument("--state", type=Path, default=STATE_FILE)
    rec.add_argument("--output", type=Path, required=True)
    rec.add_argument("--speed", type=float, default=1.0, help="factor of the time of each subtitle")
    rec.add_argument("--show-browser", action="store_true")
    args = parser.parse_args(argv)
    site = agent_env().get("JIRA_URL", "").rstrip("/")
    if args.command == "login":
        asyncio.run(login(args.state, site, args.email, args.name, args.code_file))
        return
    remote = make_remote(args.board, args.server)
    trajectory = json.loads(args.trajectory.read_text(encoding="utf-8"))
    remote.reset()
    agile = remote.agile_board()
    url_for = jira_url(site, remote.key, str(agile["id"]) if agile else None)
    scenes = script(trajectory, args.title, args.verdict, not args.incorrect, args.author)
    try:
        video, _ = asyncio.run(replay(scenes, remote.server(), url_for, url_for({"name": "jira_get_agile_boards",
                                                                                 "arguments": {}}, "") or site,
                                      args.output.parent / "raw", args.state, args.speed, not args.show_browser))
    finally:
        remote.reset()
    print(to_mp4(video, args.output))


if __name__ == "__main__":
    main()
