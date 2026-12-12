"""Remote environment: one board in a real Jira Cloud project (OpenSpec change e3-remote-environment).

The model uses the real tool server. This module loads the board into the project and resets the project before each
task. It reads the project into a `Board`, so that the verifier grades a task without a change.
"""

import argparse
import asyncio
import http.client
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from base64 import b64encode
from collections import Counter
from datetime import UTC, datetime, timedelta
from pathlib import Path

from src.environment import (
    PRIORITIES,
    STATUSES,
    TYPES,
    AgileBoard,
    Board,
    Comment,
    Issue,
    Person,
    Project,
    Sprint,
    Worklog,
    key_number,
    load_board,
    save_board,
)

ENV_URL, ENV_USER, ENV_TOKEN = "JIRA_URL", "JIRA_USERNAME", "JIRA_API_TOKEN"
AGENT_KEYS = (ENV_URL, ENV_USER, ENV_TOKEN)
# The only account that the code may use: a normal user without the admin permission.
AGENT_ACCOUNT_ID = "712020:91a8e307-53f4-4856-88f5-7523318d0912"
AGENT_NAME = "CombAIns Assistant"
ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SERVER = ["uvx", "mcp-atlassian==0.23.1"]
SPRINT_SCHEMA = "com.pyxis.greenhopper.jira:gh-sprint"
LOCK_PROPERTY = "run-lock"
ISSUE_FIELDS = "summary,description,issuetype,status,priority,assignee,reporter,labels,created,updated,comment,worklog"
TRIES = 5
NETWORK_ERRORS = (urllib.error.URLError, TimeoutError, ConnectionError, http.client.HTTPException)
TIMEOUT_S = 30
PAGE = 100


class RemoteError(RuntimeError):
    """The remote environment cannot continue. The message never has the token."""

    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


# Client (design Decision 3).

def agent_env(env_file: Path = ROOT / ".env") -> dict[str, str]:
    """The three variables of the agent account. The process environment wins over `.env`.

    Only these three keys come from `.env`. The file can have other secrets, and they never enter the process.
    """
    values = {}
    if env_file.exists():
        from dotenv import dotenv_values

        values = {k: v for k, v in dotenv_values(env_file).items() if k in AGENT_KEYS and v}
    values.update({k: os.environ[k] for k in AGENT_KEYS if os.environ.get(k)})
    return values


def check_identity(client: "Client") -> None:
    """Stop before any change if the token is not the token of the agent account, or if it has the admin permission."""
    me = client.request("GET", "/rest/api/3/myself")
    if me.get("accountId") != AGENT_ACCOUNT_ID or me.get("displayName") != AGENT_NAME:
        raise RemoteError(f"the token is not the token of {AGENT_NAME}: the account is {me.get('displayName')!r}")
    perms = client.request("GET", "/rest/api/3/mypermissions", params={"permissions": "ADMINISTER"})
    if perms.get("permissions", {}).get("ADMINISTER", {}).get("havePermission") is not False:
        raise RemoteError(f"the account {AGENT_NAME} has the admin permission; the code uses only a normal user")


def urllib_transport(method: str, url: str, headers: dict, data: bytes | None, timeout: float):
    """Send one request. Return the status, the headers and the text of the answer."""
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, dict(resp.headers), resp.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers or {}), e.read().decode("utf-8", "replace")


class Client:
    def __init__(self, url: str, user: str, token: str, transport=urllib_transport, sleep=time.sleep):
        self.url = url.rstrip("/")
        self._auth = "Basic " + b64encode(f"{user}:{token}".encode()).decode()
        self.transport = transport
        self.sleep = sleep

    @classmethod
    def from_env(cls, environ=None, **kwargs) -> "Client":
        environ = os.environ if environ is None else environ
        missing = [k for k in (ENV_URL, ENV_USER, ENV_TOKEN) if not environ.get(k)]
        if missing:
            raise RemoteError(f"set the environment variables {', '.join(missing)}")
        return cls(environ[ENV_URL], environ[ENV_USER], environ[ENV_TOKEN], **kwargs)

    def request(self, method: str, path: str, body=None, params: dict | None = None):
        url = self.url + path + ("?" + urllib.parse.urlencode(params, doseq=True) if params else "")
        headers = {"Authorization": self._auth, "Accept": "application/json", "Content-Type": "application/json"}
        data = json.dumps(body).encode() if body is not None else None
        status = None
        for attempt in range(TRIES):
            try:
                status, answer_headers, text = self.transport(method, url, headers, data, TIMEOUT_S)
            except NETWORK_ERRORS as e:
                # A repeated POST can make a second issue, so only the other methods try again.
                if method == "POST" or attempt == TRIES - 1:
                    raise RemoteError(f"{method} {path}: {type(e).__name__}: {e}") from None
                self.sleep(2 ** attempt)
                continue
            if method == "DELETE" and status == 404 and attempt > 0:
                return None  # The first try deleted the item before the connection broke.
            if status == 429 or status >= 500:
                retry = {k.lower(): v for k, v in answer_headers.items()}.get("retry-after")
                self.sleep(float(retry) if retry and retry.replace(".", "", 1).isdigit() else 2 ** attempt)
                continue
            if status >= 400:
                raise RemoteError(f"{method} {path}: HTTP {status}: {text[:300]}", status)
            return json.loads(text) if text.strip() else None
        raise RemoteError(f"{method} {path}: HTTP {status} after {TRIES} tries", status)


# Comparison form (spec "Same comparison form for the board and the project").

def _text(value: str | None) -> str:
    return " ".join((value or "").split())


def _name(board: Board, account_id: str | None) -> str | None:
    return board.display_name(account_id) if account_id else None


def comparison_form(board: Board) -> dict:
    sprints = {s.id: s.name for s in board.sprints}
    return {
        "project": board.project.key,
        "persons": sorted((p.display_name, p.active) for p in board.persons),
        "sprints": sorted((s.name, s.state, _text(s.goal)) for s in board.sprints),
        "issues": {i.key: {
            "summary": _text(i.summary), "description": _text(i.description), "type": i.issue_type,
            "status": i.status, "priority": i.priority, "assignee": _name(board, i.assignee),
            "reporter": _name(board, i.reporter), "labels": sorted(set(i.labels)), "sprint": sprints.get(i.sprint),
            "comments": sorted(_text(c.body) for c in i.comments),
            "worklogs": sorted((w.time_spent_seconds, _text(w.comment)) for w in i.worklogs),
        } for i in board.issues},
    }


def compare(a: Board, b: Board) -> list[str]:
    """The differences between the comparison forms of `a` (the board) and `b` (the project)."""
    fa, fb = comparison_form(a), comparison_form(b)
    problems = [f"{part}: {fa[part]} != {fb[part]}" for part in ("project", "persons", "sprints") if fa[part] != fb[part]]
    for key in sorted(set(fa["issues"]) | set(fb["issues"]), key=key_number):
        ia, ib = fa["issues"].get(key), fb["issues"].get(key)
        if ia is None or ib is None:
            problems.append(f"{key}: only in the {'project' if ia is None else 'board'}")
            continue
        problems += [f"{key} {field}: {ia[field]!r} != {ib[field]!r}" for field in ia if ia[field] != ib[field]]
    return problems


# Project.

def _now() -> str:
    return datetime.now(UTC).astimezone().strftime("%Y-%m-%dT%H:%M:%S.000%z")


def _sprint_of(values: list[dict] | None) -> str | None:
    """The active or future sprint of an issue. A closed sprint only if the issue has no other sprint."""
    values = values or []
    open_ = [s for s in values if s.get("state") in ("active", "future")]
    chosen = open_ or [s for s in values if s.get("state") == "closed"]
    return str(chosen[-1]["id"]) if chosen else None


class Remote:
    """The project of one board. Each operation checks the identity of the token before its first request."""

    def __init__(self, client: Client, board: Board, server_command=None, server_factory=None, environ=None):
        self.client = client
        self.board = board
        self.key = board.project.key
        self.server_command = list(server_command or DEFAULT_SERVER)
        self.server_factory = server_factory
        self.environ = environ
        self._cache: dict = {}
        self._identity = False

    def identity(self) -> None:
        if not self._identity:
            check_identity(self.client)
            self._identity = True

    def get(self, path, **params):
        return self.client.request("GET", path, params=params or None)

    # Lookups.

    def sprint_field(self) -> str:
        if "sprint_field" not in self._cache:
            fields = [f for f in self.get("/rest/api/2/field") if (f.get("schema") or {}).get("custom") == SPRINT_SCHEMA]
            if len(fields) != 1:
                raise RemoteError(f"expected one sprint field, found {len(fields)}")
            self._cache["sprint_field"] = fields[0]["id"]
        return self._cache["sprint_field"]

    def agile_board(self) -> dict | None:
        if self._cache.get("agile_board") is None:
            values = self.get("/rest/agile/1.0/board", projectKeyOrId=self.key).get("values", [])
            self._cache["agile_board"] = values[0] if len(values) == 1 else None
        return self._cache["agile_board"]

    def site_sprints(self) -> list[dict]:
        board = self.agile_board()
        if board is None:
            raise RemoteError(f"the project {self.key} needs exactly one agile board")
        result, start = [], 0
        while True:
            page = self.get(f"/rest/agile/1.0/board/{board['id']}/sprint", startAt=start, maxResults=50)
            result += page.get("values", [])
            start += len(page.get("values", []))
            if page.get("isLast", True) or not page.get("values"):
                return result

    def users(self) -> dict[str, list[dict]]:
        """The users of the site with the display name of each person of the board."""
        found = {}
        for p in self.board.persons:
            users = self.get("/rest/api/2/user/search", query=p.display_name, maxResults=50) or []
            found[p.display_name] = [u for u in users if u.get("displayName") == p.display_name]
        return found

    def person_ids(self) -> dict[str, str]:
        if "person_ids" not in self._cache:
            problems, ids = [], {}
            for name, users in self.users().items():
                if len(users) != 1:
                    problems.append(f"person {name}: {len(users)} users with this name on the site")
                else:
                    ids[name] = users[0]["accountId"]
            if problems:
                raise RemoteError("; ".join(problems))
            self._cache["person_ids"] = ids
        return self._cache["person_ids"]

    def assignable(self) -> set[str]:
        users = self.get("/rest/api/2/user/assignable/search", project=self.key, maxResults=1000) or []
        return {u["accountId"] for u in users}

    def search(self) -> list[dict]:
        fields = ISSUE_FIELDS + "," + self.sprint_field()
        issues, token = [], None
        while True:
            params = {"jql": f"project = {self.key} ORDER BY key ASC", "fields": fields, "maxResults": PAGE}
            if token:
                params["nextPageToken"] = token
            page = self.get("/rest/api/2/search/jql", **params)
            issues += page.get("issues", [])
            token = page.get("nextPageToken")
            if page.get("isLast", True) or not token:
                return issues

    def _all(self, issue: dict, field: str, path: str) -> list[dict]:
        value = issue["fields"].get(field) or {}
        items = value.get(f"{field}s", [])
        if value.get("total", len(items)) > len(items):
            items = self.get(f"/rest/api/2/issue/{issue['key']}/{path}", maxResults=1000).get(f"{field}s", [])
        return items

    # Snapshot (design Decision 4).

    def snapshot(self) -> Board:
        """Read the project into a board in the format of the simulator."""
        self.identity()
        ids = self.person_ids()
        active = self.assignable()
        persons = {ids[p.display_name]: Person(account_id=ids[p.display_name], display_name=p.display_name,
                                               email=p.email, active=ids[p.display_name] in active)
                   for p in self.board.persons}
        sprint_field = self.sprint_field()

        def account(user: dict | None) -> str | None:
            if not user:
                return None
            if user["accountId"] not in persons:
                persons[user["accountId"]] = Person(account_id=user["accountId"], display_name=user.get("displayName", ""),
                                                    email=user.get("emailAddress", ""), active=user["accountId"] in active)
            return user["accountId"]

        def author(item: dict) -> str:
            # The agent account writes the comments and worklogs. It is not a person of the board.
            return (item.get("author") or {}).get("accountId", "")

        issues = []
        for raw in self.search():
            f = raw["fields"]
            issues.append(Issue(
                id=str(raw["id"]), key=raw["key"], summary=f.get("summary") or "", description=f.get("description") or None,
                issue_type=f["issuetype"]["name"], status=f["status"]["name"], priority=(f.get("priority") or {}).get("name"),
                assignee=account(f.get("assignee")), reporter=account(f.get("reporter")), labels=f.get("labels") or [],
                sprint=_sprint_of(f.get(sprint_field)), created=f.get("created") or _now(), updated=f.get("updated") or _now(),
                comments=[Comment(id=str(c["id"]), author=author(c), body=c.get("body") or "",
                                  created=c.get("created") or _now()) for c in self._all(raw, "comment", "comment")],
                worklogs=[Worklog(id=str(w["id"]), author=author(w),
                                  time_spent_seconds=int(w.get("timeSpentSeconds", 0)), comment=w.get("comment") or "",
                                  started=w.get("started") or _now()) for w in self._all(raw, "worklog", "worklog")],
            ))
        project = self.get(f"/rest/api/2/project/{self.key}")
        agile = self.agile_board()
        return Board(
            name=self.board.name, site=self.client.url, now=_now(),
            project=Project(key=project["key"], name=project.get("name", "")),
            board=AgileBoard(id=str(agile["id"]), name=agile.get("name", ""), type=agile.get("type", "scrum")),
            persons=list(persons.values()),
            sprints=[Sprint(id=str(s["id"]), name=s["name"], state=s["state"], start_date=s.get("startDate"),
                            end_date=s.get("endDate"), goal=s.get("goal") or "") for s in self.site_sprints()],
            issues=sorted(issues, key=lambda i: key_number(i.key)),
        )

    # Check (spec "Check before a run").

    def check_setup(self, load: bool = False) -> list[str]:
        """With `load`, the inactive person still has the access, because the load assigns issues to this person."""
        self.identity()
        problems = []
        try:
            project = self.get(f"/rest/api/2/project/{self.key}")
        except RemoteError as e:
            return problems + [f"project {self.key}: {e}"]
        # On the simulator, a new issue has no assignee. A project lead as the default assignee changes this.
        if project.get("assigneeType", "UNASSIGNED") != "UNASSIGNED":
            problems.append(f"the default assignee of {self.key} is {project['assigneeType']}, not UNASSIGNED")
        types = {t["name"] for t in project.get("issueTypes", [])}
        problems += [f"issue type {t} is not in the project" for t in TYPES if t not in types]
        priorities = {p["name"] for p in self.get("/rest/api/2/priority")}
        problems += [f"priority {p} is not on the site" for p in PRIORITIES if p not in priorities]
        categories = {}
        for item in self.get(f"/rest/api/2/project/{self.key}/statuses"):
            for s in item.get("statuses", []):
                categories[s["name"]] = s["statusCategory"]["name"]
        for name, (category, _, _) in STATUSES.items():
            if name not in categories:
                problems.append(f"status {name} is not in the workflow")
            elif categories[name] != category:
                problems.append(f"status {name} has the category {categories[name]}, not {category}")
        board = self.agile_board()
        # A team-managed Scrum project gives the board type "simple".
        if board is None or board.get("type") not in ("scrum", "simple"):
            problems.append(f"the project {self.key} needs exactly one scrum board")
        users = self.users()
        problems += [f"person {name}: {len(u)} users with this name on the site" for name, u in users.items() if len(u) != 1]
        assignable = self.assignable()
        for p in self.board.persons:
            ids = [u["accountId"] for u in users[p.display_name]]
            if len(ids) == 1 and (p.active or not load) and (ids[0] in assignable) != p.active:
                problems.append(f"person {p.display_name} {'cannot' if p.active else 'can'} get issues")
        return problems

    def check_transitions(self) -> list[str]:
        issues = self.get("/rest/api/2/search/jql", jql=f"project = {self.key}", fields="status", maxResults=1)
        if not issues.get("issues"):
            return []
        key = issues["issues"][0]["key"]
        transitions = self.get(f"/rest/api/2/issue/{key}/transitions")["transitions"]
        targets = {t["to"]["name"] for t in transitions}
        current = issues["issues"][0]["fields"]["status"]["name"]
        problems = [f"no transition to {s} from {current}" for s in STATUSES if s not in targets and s != current]
        # The model selects a transition by its name. On the simulator, each name is the name of its status.
        problems += [f"transition {t['id']} has the name {t['name']!r}, but it goes to {t['to']['name']!r}"
                     for t in transitions if t["name"] != t["to"]["name"]]
        problems += [f"transition {t['id']} goes to {t['to']['name']}, not to {name} as on the simulator"
                     for t in transitions for name, (_, _, tid) in STATUSES.items()
                     if str(tid) == str(t["id"]) and t["to"]["name"] != name]
        return problems

    def check(self, content: bool = True, tools: bool = False) -> list[str]:
        problems = self.check_setup()
        if not problems:
            problems += self.check_transitions()
        if not problems and content:
            problems += compare(self.board, self.snapshot())
        if tools:
            problems += asyncio.run(check_tools(self.server()))
        return problems

    # Operations on issues.

    def transition(self, key: str, status: str) -> None:
        options = self.get(f"/rest/api/2/issue/{key}/transitions")["transitions"]
        match = next((t for t in options if t["to"]["name"] == status), None)
        if match is None:
            raise RemoteError(f"{key}: no transition to {status}")
        self.client.request("POST", f"/rest/api/2/issue/{key}/transitions", {"transition": {"id": match["id"]}})

    def to_sprint(self, keys: list[str], sprint_id: str | None) -> None:
        if not keys:
            return
        if sprint_id is None:
            self.client.request("POST", "/rest/agile/1.0/backlog/issue", {"issues": keys})
        else:
            self.client.request("POST", f"/rest/agile/1.0/sprint/{sprint_id}/issue", {"issues": keys})

    def set_assignee(self, key: str, person: Person | None) -> None:
        if person is not None and not person.active:
            raise RemoteError(f"{key}: the board assigns it to {person.display_name}, who has no access to Jira. "
                              "Only an admin can give the access for this reset (design Decision 7)")
        body = {"fields": {"assignee": {"accountId": person.account_id} if person else None}}
        self.client.request("PUT", f"/rest/api/2/issue/{key}", body)

    def add_comment(self, key: str, body: str) -> None:
        self.client.request("POST", f"/rest/api/2/issue/{key}/comment", {"body": body})

    def add_worklog(self, key: str, w: Worklog) -> None:
        self.client.request("POST", f"/rest/api/2/issue/{key}/worklog",
                            {"timeSpentSeconds": w.time_spent_seconds, "comment": w.comment, "started": w.started},
                            params={"adjustEstimate": "leave"})

    # Load (design Decision 5).

    def load(self) -> None:
        self.identity()
        if self.search() or self.site_sprints():
            raise RemoteError(f"the load needs an empty project, but {self.key} has issues or sprints")
        problems = self.check_setup(load=True)
        if problems:
            raise RemoteError("the check failed: " + "; ".join(problems))
        ids = self.person_ids()
        board = self.board
        for issue in sorted(board.issues, key=lambda i: key_number(i.key)):
            fields = {"project": {"key": self.key}, "summary": issue.summary, "issuetype": {"name": issue.issue_type},
                      "priority": {"name": issue.priority}, "labels": issue.labels,
                      "reporter": {"accountId": ids[board.display_name(issue.reporter)]} if issue.reporter else None,
                      "assignee": {"accountId": ids[board.display_name(issue.assignee)]} if issue.assignee else None}
            if issue.description:
                fields["description"] = issue.description
            made = self.client.request("POST", "/rest/api/2/issue", {"fields": fields})
            if made["key"] != issue.key:
                raise RemoteError(f"the site gave the key {made['key']}, the board has {issue.key}")
        for issue in board.issues:
            if issue.status != "Backlog":
                self.transition(issue.key, issue.status)
        site_ids = {}
        agile = self.agile_board()
        for s in board.sprints:
            made = self.client.request("POST", "/rest/agile/1.0/sprint",
                                       {"name": s.name, "originBoardId": agile["id"], "goal": s.goal})
            site_ids[s.id] = str(made["id"])
        members = {s.id: [i for i in board.issues if i.sprint == s.id] for s in board.sprints}
        for s in (s for s in board.sprints if s.state == "closed"):
            self.to_sprint([i.key for i in members[s.id]], site_ids[s.id])
            self._start(site_ids[s.id], s)
            # Jira moves an issue out of a sprint at the close if its status category is not Done.
            open_ = [i for i in members[s.id] if STATUSES[i.status][0] != "Done"]
            for i in open_:
                self.transition(i.key, "Done")
            self.client.request("POST", f"/rest/agile/1.0/sprint/{site_ids[s.id]}", {"state": "closed"})
            for i in open_:
                self.transition(i.key, i.status)
        for s in board.sprints:
            if s.state == "active":
                self._start(site_ids[s.id], s)
            if s.state != "closed":
                self.to_sprint([i.key for i in members[s.id]], site_ids[s.id])
        for issue in board.issues:
            for c in issue.comments:
                self.add_comment(issue.key, c.body)
            for w in issue.worklogs:
                self.add_worklog(issue.key, w)
        self._cache.pop("agile_board", None)
        # The inactive persons still have the access. An admin removes it by hand after the load.
        problems = [p for p in compare(board, self.snapshot()) if not p.startswith("persons:")]
        if problems:
            raise RemoteError("the project differs from the board after the load: " + "; ".join(problems))

    def _start(self, site_id: str, sprint: Sprint) -> None:
        start = sprint.start_date or _now()
        end = sprint.end_date or (datetime.now(UTC) + timedelta(days=14)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
        self.client.request("POST", f"/rest/agile/1.0/sprint/{site_id}",
                            {"state": "active", "startDate": start, "endDate": end})

    # Reset (design Decision 6).

    def reset(self) -> None:
        self.identity()
        snap = self.snapshot()
        target = self.board
        site = {i.key: i for i in snap.issues}
        names = {p.display_name: p for p in snap.persons}
        sprint_ids = {s.name: s.id for s in snap.sprints}
        for key in sorted(set(site) - {i.key for i in target.issues}, key=key_number):
            self.client.request("DELETE", f"/rest/api/2/issue/{key}", params={"deleteSubtasks": "true"})
        for t in target.issues:
            s = site.get(t.key)
            if s is None:
                raise RemoteError(f"{t.key} is not in the project")
            fields = {}
            if _text(s.summary) != _text(t.summary):
                fields["summary"] = t.summary
            if _text(s.description) != _text(t.description):
                fields["description"] = t.description or ""
            if s.issue_type != t.issue_type:
                fields["issuetype"] = {"name": t.issue_type}
            if s.priority != t.priority:
                fields["priority"] = {"name": t.priority}
            if sorted(set(s.labels)) != sorted(set(t.labels)):
                fields["labels"] = t.labels
            reporter = target.display_name(t.reporter)
            if snap.display_name(s.reporter) != reporter:
                fields["reporter"] = {"accountId": names[reporter].account_id} if reporter else None
            if fields:
                self.client.request("PUT", f"/rest/api/2/issue/{t.key}", {"fields": fields})
            assignee = target.display_name(t.assignee)
            if snap.display_name(s.assignee) != assignee:
                self.set_assignee(t.key, names.get(assignee))
            if s.status != t.status:
                self.transition(t.key, t.status)
            want = target.sprint_name(t.sprint)
            # Jira cannot add an issue to a closed sprint. The final comparison shows such a difference.
            closed = want is not None and target.sprint(t.sprint).state == "closed"
            if snap.sprint_name(s.sprint) != want and not closed:
                self.to_sprint([t.key], sprint_ids.get(want) if want else None)
            self._delete_extra(t.key, s.comments, Counter(_text(c.body) for c in t.comments),
                               lambda c: _text(c.body), "comment")
            self._delete_extra(t.key, s.worklogs, Counter((w.time_spent_seconds, _text(w.comment)) for w in t.worklogs),
                               lambda w: (w.time_spent_seconds, _text(w.comment)), "worklog")
        problems = compare(target, self.snapshot())
        if problems:
            raise RemoteError("the reset did not give the state of the board: " + "; ".join(problems))

    def _delete_extra(self, key: str, items: list, wanted: Counter, value, kind: str) -> None:
        """Delete the items that the board does not have. The newest items go first."""
        keep = Counter(wanted)
        extra = []
        for item in sorted(items, key=lambda x: int(x.id)):
            if keep[value(item)] > 0:
                keep[value(item)] -= 1
            else:
                extra.append(item)
        params = {"adjustEstimate": "leave"} if kind == "worklog" else None
        for item in reversed(extra):
            self.client.request("DELETE", f"/rest/api/2/issue/{key}/{kind}/{item.id}", params=params)

    # Lock (design Decision 10).

    def lock(self, holder: str) -> None:
        self.identity()
        path = f"/rest/api/2/project/{self.key}/properties/{LOCK_PROPERTY}"
        try:
            held = self.get(path)
        except RemoteError as e:
            if e.status != 404:
                raise
            held = None
        if held is not None:
            raise RemoteError(f"the project {self.key} is locked by {held.get('value')}; "
                              f"free it with: python -m src.remote unlock {self.board.name}")
        self.client.request("PUT", path, {"holder": holder, "since": _now()})

    def unlock(self) -> None:
        self.identity()
        try:
            self.client.request("DELETE", f"/rest/api/2/project/{self.key}/properties/{LOCK_PROPERTY}")
        except RemoteError as e:
            if e.status != 404:
                raise

    # Tool server (design Decision 8).

    def server(self):
        return self.server_factory() if self.server_factory else server_parameters(self.server_command, self.environ)


def server_parameters(command: list[str], environ=None):
    """Start the real tool server with only the 14 tools of the simulator."""
    from mcp import StdioServerParameters

    from src.tools import TOOL_NAMES

    environ = agent_env() if environ is None else environ
    missing = [k for k in AGENT_KEYS if not environ.get(k)]
    if missing:
        raise RemoteError(f"set the environment variables {', '.join(missing)}")
    env = {k: environ[k] for k in AGENT_KEYS}
    # TZ gives dates with CET, as on the simulator.
    env |= {"TOOLSETS": "all", "ENABLED_TOOLS": ",".join(TOOL_NAMES), "READ_ONLY_MODE": "false", "TZ": "Europe/Warsaw"}
    return StdioServerParameters(command=command[0], args=list(command[1:]), env=env)


def _without_fields_default(schema: dict) -> dict:
    """The real server makes the default of `fields` from a Python set, so its order changes."""
    schema = json.loads(json.dumps(schema))
    fields = schema.get("properties", {}).get("fields")
    if isinstance(fields, dict) and isinstance(fields.get("default"), str):
        fields["default"] = sorted(fields["default"].split(","))
    return schema


async def check_tools(server, expected: list[dict] | None = None) -> list[str]:
    """Compare the tool list of a server with `data/mcp_atlassian_tools.json`."""
    import mcp

    from src.tools import TOOL_DEFS

    expected = TOOL_DEFS if expected is None else expected
    async with mcp.Client(server) as client:
        listed = {t.name: t for t in (await client.list_tools()).tools}
    want = {t["name"]: t for t in expected}
    problems = [f"tool {n} is {'not on the server' if n in want else 'not in the file'}"
                for n in sorted(set(want) ^ set(listed))]
    for name in sorted(set(want) & set(listed)):
        if (listed[name].description or "") != want[name].get("description", ""):
            problems.append(f"tool {name}: other description")
        if _without_fields_default(listed[name].input_schema) != _without_fields_default(want[name]["inputSchema"]):
            problems.append(f"tool {name}: other argument schema")
    return problems


# Command line.

def make_remote(board_name: str, server=None, data_dir=None, client=None) -> Remote:
    """The remote environment of a board. Only the three variables of the agent account come from `.env`."""
    from src.tasks import DATA_DIR, board_path

    board = load_board(board_path(board_name, data_dir or DATA_DIR))
    environ = agent_env()
    return Remote(client or Client.from_env(environ), board, server, environ=environ)


def main(argv: list[str] | None = None, client: Client | None = None) -> int:
    parser = argparse.ArgumentParser(description="Operations on the real project of a board.")
    parser.add_argument("operation", choices=("check", "load", "reset", "snapshot", "unlock"))
    parser.add_argument("board", help="name of a board file in data/environments/, for example test-data")
    parser.add_argument("--server", nargs="+", default=DEFAULT_SERVER, help="command of the real tool server")
    parser.add_argument("--no-tools", action="store_true", help="check: do not start the tool server")
    parser.add_argument("--output", type=Path, help="snapshot: write the board file here")
    args = parser.parse_args(argv)
    remote = make_remote(args.board, args.server, client=client)
    if args.operation == "check":
        problems = remote.check(tools=not args.no_tools)
        print("\n".join(problems) or "no difference")
        return 1 if problems else 0
    if args.operation == "load":
        remote.load()
        inactive = [p.display_name for p in remote.board.persons if not p.active]
        print(f"An admin must now remove the access to Jira of: {', '.join(inactive)}")
    elif args.operation == "reset":
        remote.reset()
    elif args.operation == "unlock":
        remote.unlock()
    else:
        snap = remote.snapshot()
        if args.output:
            save_board(snap, args.output)
        print("\n".join(compare(remote.board, snap)) or "no difference")
        return 0
    print(f"{args.operation}: done")
    return 0


if __name__ == "__main__":
    sys.exit(main())
