"""Tests of the remote environment with a fake of the REST API of Jira Cloud. No test needs a Jira site."""

import asyncio
import copy
import json
import re
import sys
import urllib.parse
from pathlib import Path

import pytest
from mcp import StdioServerParameters

from src.agent import run_task
from src.environment import (
    STATUSES,
    TYPES,
    AgileBoard,
    Board,
    Person,
    Sprint,
    Worklog,
    key_number,
    load_board,
)
from src.evaluate import run_evaluation
from src.models import FAMILIES, ScriptedModel
from src.remote import (
    AGENT_ACCOUNT_ID,
    AGENT_NAME,
    SPRINT_SCHEMA,
    Client,
    Remote,
    RemoteError,
    check_tools,
    compare,
    main,
    server_parameters,
)
from src.tasks import board_path, load_tasks
from src.tools import TOOL_DEFS, TOOL_NAMES, apply_calls, build_server
from src.verifier import grade

ROOT = Path(__file__).resolve().parents[1]
QWEN = FAMILIES["qwen3.5"]
SITE = "https://fake.atlassian.net"
GROUP = "jira-software-users-fake"
SPRINT_FIELD = "customfield_10020"


class FakeSite:
    """A fake Jira Cloud site with one empty project. Its state is a simulator `Board`.

    It has these behaviors of real Jira:

    - a deleted key is not used again;
    - the close of a sprint moves an issue that is not done out of the sprint;
    - only a person in the access group gets issues.

    The board id and the first sprint id are the ids of the board file, so the reference calls work without a change.
    """

    def __init__(self, board: Board, first_sprint_id: int = 71):
        key = board.project.key
        persons = [Person(account_id=f"site-{n}", display_name=p.display_name, email=f"team+{n}@example.org", active=True)
                   for n, p in enumerate(board.persons)]
        self.board = Board(name=board.name, site=SITE, now=board.now, project=board.project.model_copy(),
                           board=AgileBoard(id=board.board.id, name=f"{key} board", type="scrum"),
                           persons=persons, sprints=[], issues=[])
        self.next_sprint = first_sprint_id
        self.history: dict[str, list[str]] = {}
        self.properties: dict[str, dict] = {}
        self.statuses = {name: category for name, (category, _, _) in STATUSES.items()}
        self.types = list(TYPES)
        self.assignee_type = "UNASSIGNED"
        self.transition_names: dict[str, str] = {}
        # The agent account is not a person of the board.
        self.me = Person(account_id=AGENT_ACCOUNT_ID, display_name=AGENT_NAME, email="agent@example.org", active=True)
        self.admin = False
        self.calls: list[tuple[str, str]] = []
        self.routes = [
            ("GET", r"/rest/api/3/myself", self.myself),
            ("GET", r"/rest/api/3/mypermissions", lambda q, b: (200, {"permissions": {"ADMINISTER": {
                "havePermission": self.admin}}})),
            ("GET", r"/rest/api/2/field", lambda q, b: (200, [{"id": SPRINT_FIELD, "name": "Sprint",
                                                                "schema": {"custom": SPRINT_SCHEMA}},
                                                               {"id": "summary", "name": "Summary", "schema": {}}])),
            ("GET", r"/rest/api/2/priority", lambda q, b: (200, [{"name": p} for p in
                                                                  ("Highest", "High", "Medium", "Low", "Lowest")])),
            ("GET", r"/rest/api/2/project/(?P<key>[A-Z]+)/statuses", self.project_statuses),
            ("GET", r"/rest/api/2/project/(?P<key>[A-Z]+)", self.project),
            ("GET", r"/rest/api/2/project/(?P<key>[A-Z]+)/properties/(?P<name>[\w-]+)", self.get_property),
            ("PUT", r"/rest/api/2/project/(?P<key>[A-Z]+)/properties/(?P<name>[\w-]+)", self.put_property),
            ("DELETE", r"/rest/api/2/project/(?P<key>[A-Z]+)/properties/(?P<name>[\w-]+)", self.delete_property),
            ("GET", r"/rest/api/2/search/jql", self.search),
            ("POST", r"/rest/api/2/issue", self.create_issue),
            ("PUT", r"/rest/api/2/issue/(?P<key>[A-Z]+-\d+)", self.edit_issue),
            ("DELETE", r"/rest/api/2/issue/(?P<key>[A-Z]+-\d+)", self.delete_issue),
            ("GET", r"/rest/api/2/issue/(?P<key>[A-Z]+-\d+)/transitions", self.transitions),
            ("POST", r"/rest/api/2/issue/(?P<key>[A-Z]+-\d+)/transitions", self.do_transition),
            ("GET", r"/rest/api/2/issue/(?P<key>[A-Z]+-\d+)/comment", self.comments),
            ("POST", r"/rest/api/2/issue/(?P<key>[A-Z]+-\d+)/comment", self.add_comment),
            ("DELETE", r"/rest/api/2/issue/(?P<key>[A-Z]+-\d+)/comment/(?P<id>\d+)", self.delete_comment),
            ("GET", r"/rest/api/2/issue/(?P<key>[A-Z]+-\d+)/worklog", self.worklogs),
            ("POST", r"/rest/api/2/issue/(?P<key>[A-Z]+-\d+)/worklog", self.add_worklog),
            ("DELETE", r"/rest/api/2/issue/(?P<key>[A-Z]+-\d+)/worklog/(?P<id>\d+)", self.delete_worklog),
            ("GET", r"/rest/api/2/user/search", self.user_search),
            ("GET", r"/rest/api/2/user/assignable/search", self.assignable),
            ("GET", r"/rest/api/2/group/member", self.group_members),
            ("POST", r"/rest/api/2/group/user", self.group_add),
            ("DELETE", r"/rest/api/2/group/user", self.group_remove),
            ("GET", r"/rest/agile/1.0/board", self.agile_boards),
            ("GET", r"/rest/agile/1.0/board/(?P<id>\d+)/sprint", self.sprints),
            ("POST", r"/rest/agile/1.0/sprint", self.create_sprint),
            ("POST", r"/rest/agile/1.0/sprint/(?P<id>\d+)", self.update_sprint),
            ("POST", r"/rest/agile/1.0/sprint/(?P<id>\d+)/issue", self.sprint_issues),
            ("POST", r"/rest/agile/1.0/backlog/issue", self.backlog_issues),
        ]

    # Transport.

    def __call__(self, method, url, headers, data, timeout):
        parts = urllib.parse.urlsplit(url)
        query = {k: v[0] for k, v in urllib.parse.parse_qs(parts.query).items()}
        body = json.loads(data) if data else None
        self.calls.append((method, parts.path))
        for m, pattern, handler in self.routes:
            match = re.fullmatch(pattern, parts.path)
            if m == method and match:
                status, value = handler(query, body, **match.groupdict())
                return status, {}, "" if value is None else json.dumps(value)
        return 404, {}, json.dumps({"errorMessages": [f"no route {method} {parts.path}"]})

    def client(self) -> Client:
        return Client(SITE, "joanna@example.org", "secret-token", transport=self, sleep=lambda s: None)

    # Helpers.

    def issue(self, key):
        return self.board.find_issue(key)

    def person(self, account_id):
        return self.board.person(account_id)

    def user(self, account_id):
        p = self.me if account_id == self.me.account_id else self.person(account_id)
        return {"accountId": p.account_id, "displayName": p.display_name, "emailAddress": p.email,
                "active": True, "accountType": "atlassian"} if p else None

    def sprint_dict(self, s: Sprint):
        return {"id": int(s.id), "name": s.name, "state": s.state, "goal": s.goal, "startDate": s.start_date,
                "endDate": s.end_date, "originBoardId": int(self.board.board.id)}

    def sprint_field(self, issue):
        ids = list(self.history.get(issue.key, []))
        if issue.sprint and issue.sprint not in ids:
            ids.append(issue.sprint)
        values = [self.sprint_dict(self.board.sprint(i)) for i in ids]
        return [{k: v for k, v in s.items() if k in ("id", "name", "state", "boardId", "goal")} for s in values] or None

    def render(self, issue):
        comments = [{"id": c.id, "author": self.user(c.author), "body": c.body, "created": c.created} for c in issue.comments]
        worklogs = [{"id": w.id, "author": self.user(w.author), "timeSpentSeconds": w.time_spent_seconds,
                     "comment": w.comment, "started": w.started} for w in issue.worklogs]
        return {"id": issue.id, "key": issue.key, "fields": {
            "summary": issue.summary, "description": issue.description,
            "issuetype": {"name": issue.issue_type},
            "status": {"name": issue.status, "statusCategory": {"name": self.statuses.get(issue.status, "To Do")}},
            "priority": {"name": issue.priority},
            "assignee": self.user(issue.assignee), "reporter": self.user(issue.reporter), "labels": issue.labels,
            "created": issue.created, "updated": issue.updated,
            # Real Jira gives only the first 20 worklogs in a search.
            "comment": {"comments": comments, "total": len(comments), "maxResults": len(comments)},
            "worklog": {"worklogs": worklogs[:20], "total": len(worklogs), "maxResults": 20},
            SPRINT_FIELD: self.sprint_field(issue),
        }}

    def check_assignee(self, value):
        account_id = (value or {}).get("accountId")
        if account_id is None:
            return None
        p = self.person(account_id)
        if p is None or not p.active:
            return 400, {"errors": {"assignee": f"User '{account_id}' cannot be assigned issues."}}
        return account_id

    # Handlers.

    def myself(self, q, b):
        return 200, self.user(self.me.account_id)

    def project(self, q, b, key):
        if key != self.board.project.key:
            return 404, {"errorMessages": ["No project could be found with key."]}
        return 200, {"key": key, "name": self.board.project.name, "issueTypes": [{"name": t} for t in self.types],
                     "assigneeType": self.assignee_type}

    def project_statuses(self, q, b, key):
        return 200, [{"name": t, "statuses": [{"name": n, "statusCategory": {"name": c}} for n, c in self.statuses.items()]}
                     for t in self.types]

    def get_property(self, q, b, key, name):
        if name not in self.properties:
            return 404, {"errorMessages": ["The property was not found."]}
        return 200, {"key": name, "value": self.properties[name]}

    def put_property(self, q, b, key, name):
        self.properties[name] = b
        return 200, None

    def delete_property(self, q, b, key, name):
        if self.properties.pop(name, None) is None:
            return 404, {"errorMessages": ["The property was not found."]}
        return 204, None

    def search(self, q, b):
        issues = sorted(self.board.issues, key=lambda i: key_number(i.key))
        start = int(q.get("nextPageToken", 0))
        size = int(q.get("maxResults", 50))
        page = issues[start: start + size]
        result = {"issues": [self.render(i) for i in page], "isLast": start + size >= len(issues)}
        if not result["isLast"]:
            result["nextPageToken"] = str(start + size)
        return 200, result

    def create_issue(self, q, b):
        f = b["fields"]
        assignee = self.check_assignee(f.get("assignee"))
        if isinstance(assignee, tuple):
            return assignee
        issue = self.board.create_issue(f["summary"], f["issuetype"]["name"], description=f.get("description"),
                                        priority=(f.get("priority") or {}).get("name"), labels=f.get("labels"))
        issue.assignee = assignee
        issue.reporter = (f.get("reporter") or {}).get("accountId", self.me.account_id)
        return 201, {"id": issue.id, "key": issue.key}

    def edit_issue(self, q, b, key):
        issue = self.issue(key)
        if issue is None:
            return 404, {"errorMessages": ["Issue does not exist"]}
        f = b["fields"]
        if "assignee" in f:
            assignee = self.check_assignee(f["assignee"])
            if isinstance(assignee, tuple):
                return assignee
            issue.assignee = assignee
        for name, attr in (("summary", "summary"), ("description", "description"), ("labels", "labels")):
            if name in f:
                setattr(issue, attr, f[name] or ([] if name == "labels" else None))
        if "issuetype" in f:
            issue.issue_type = f["issuetype"]["name"]
        if "priority" in f:
            issue.priority = f["priority"]["name"]
        if "reporter" in f:
            issue.reporter = (f["reporter"] or {}).get("accountId")
        return 204, None

    def delete_issue(self, q, b, key):
        issue = self.issue(key)
        if issue is None:
            return 404, {"errorMessages": ["Issue does not exist"]}
        self.board.issues.remove(issue)
        return 204, None

    def transitions(self, q, b, key):
        tids = {name: tid for name, (_, _, tid) in STATUSES.items()}
        return 200, {"transitions": [{"id": str(tids[n]), "name": self.transition_names.get(n, n), "to": {"name": n}}
                                     for n in self.statuses]}

    def do_transition(self, q, b, key):
        names = {str(tid): name for name, (_, _, tid) in STATUSES.items()}
        self.issue(key).status = names[b["transition"]["id"]]
        return 204, None

    def comments(self, q, b, key):
        return 200, {"comments": self.render(self.issue(key))["fields"]["comment"]["comments"]}

    def add_comment(self, q, b, key):
        return 201, {"id": self.board.add_comment(key, b["body"]).id}

    def delete_comment(self, q, b, key, id):
        issue = self.issue(key)
        issue.comments = [c for c in issue.comments if c.id != id]
        return 204, None

    def worklogs(self, q, b, key):
        issue = self.issue(key)
        return 200, {"worklogs": [{"id": w.id, "author": self.user(w.author), "timeSpentSeconds": w.time_spent_seconds,
                                   "comment": w.comment, "started": w.started} for w in issue.worklogs]}

    def add_worklog(self, q, b, key):
        issue = self.issue(key)
        w = Worklog(id=self.board._next_id([w for i in self.board.issues for w in i.worklogs]),
                    author=self.me.account_id, time_spent_seconds=b["timeSpentSeconds"], comment=b.get("comment") or "",
                    started=b["started"])
        issue.worklogs.append(w)
        return 201, {"id": w.id}

    def delete_worklog(self, q, b, key, id):
        issue = self.issue(key)
        issue.worklogs = [w for w in issue.worklogs if w.id != id]
        return 204, None

    def user_search(self, q, b):
        text = q.get("query", "").lower()
        return 200, [self.user(p.account_id) for p in self.board.persons if text in p.display_name.lower()]

    def assignable(self, q, b):
        return 200, [self.user(p.account_id) for p in self.board.persons if p.active]

    def group_members(self, q, b):
        if q.get("groupname") != GROUP:
            return 404, {"errorMessages": ["The group was not found."]}
        return 200, {"values": [self.user(p.account_id) for p in self.board.persons if p.active], "isLast": True}

    def group_add(self, q, b):
        self.person(b["accountId"]).active = True
        return 201, None

    def group_remove(self, q, b):
        self.person(q["accountId"]).active = False
        return 200, None

    def agile_boards(self, q, b):
        a = self.board.board
        if q.get("projectKeyOrId") != self.board.project.key:
            return 200, {"values": []}
        return 200, {"values": [{"id": int(a.id), "name": a.name, "type": a.type}]}

    def sprints(self, q, b, id):
        return 200, {"values": [self.sprint_dict(s) for s in self.board.sprints], "isLast": True}

    def create_sprint(self, q, b):
        s = Sprint(id=str(self.next_sprint), name=b["name"], state="future", start_date=None, end_date=None,
                   goal=b.get("goal") or "")
        self.next_sprint += 1
        self.board.sprints.append(s)
        return 201, self.sprint_dict(s)

    def update_sprint(self, q, b, id):
        s = self.board.sprint(id)
        if b.get("state") == "active":
            if any(x.state == "active" for x in self.board.sprints):
                return 400, {"errorMessages": ["Another sprint is active."]}
            s.state, s.start_date, s.end_date = "active", b["startDate"], b["endDate"]
        elif b.get("state") == "closed":
            for issue in self.board.issues:
                if issue.sprint == s.id:
                    if self.statuses.get(issue.status) == "Done":
                        self.history.setdefault(issue.key, []).append(s.id)
                    else:
                        issue.sprint = None
            s.state = "closed"
        return 200, self.sprint_dict(s)

    def sprint_issues(self, q, b, id):
        s = self.board.sprint(id)
        if s.state == "closed":
            return 400, {"errorMessages": [f"Sprint with id {id} is closed."]}
        for key in b["issues"]:
            self.issue(key).sprint = s.id
        return 204, None

    def backlog_issues(self, q, b):
        for key in b["issues"]:
            self.issue(key).sprint = None
        return 204, None


BOARD = load_board(board_path("test-data"))
TASKS = [t for t in load_tasks("test") if t.board == "test-data"]


def make_site(**kwargs) -> tuple[FakeSite, Remote]:
    site = FakeSite(BOARD, **kwargs)
    return site, Remote(site.client(), BOARD)


def remove_access(site: FakeSite) -> None:
    """An admin removes the access of the inactive persons after the load."""
    names = {p.display_name for p in BOARD.persons if not p.active}
    for p in site.board.persons:
        p.active = p.active and p.display_name not in names


@pytest.fixture(scope="module")
def loaded():
    """A fake site after the load of test-data. Each test that changes it must reset it."""
    site, remote = make_site()
    remote.load()
    remove_access(site)
    return site, remote


# Client (task 1.1).

def test_client_stops_without_a_variable():
    with pytest.raises(RemoteError, match="JIRA_API_TOKEN"):
        Client.from_env({"JIRA_URL": SITE, "JIRA_USERNAME": "a@example.org"})


def test_client_waits_after_a_rate_limit():
    answers = [(429, {"Retry-After": "2"}, ""), (200, {}, '{"ok": true}')]
    waits = []
    client = Client(SITE, "u", "secret-token", transport=lambda *a: answers.pop(0), sleep=waits.append)
    assert client.request("GET", "/x") == {"ok": True}
    assert waits == [2.0]


def test_client_stops_after_five_tries():
    calls = []

    def transport(*args):
        calls.append(args)
        return 503, {}, "busy"

    client = Client(SITE, "u", "secret-token", transport=transport, sleep=lambda s: None)
    with pytest.raises(RemoteError, match="after 5 tries"):
        client.request("GET", "/x")
    assert len(calls) == 5


def test_error_message_has_no_token():
    def transport(method, url, headers, data, timeout):
        assert headers["Authorization"].startswith("Basic ")
        return 401, dict(headers), "Unauthorized"

    client = Client(SITE, "u", "secret-token", transport=transport)
    with pytest.raises(RemoteError) as e:
        client.request("GET", "/rest/api/2/myself")
    assert "secret-token" not in str(e.value) and "Basic" not in str(e.value)
    assert "GET /rest/api/2/myself: HTTP 401" in str(e.value)


# Fake site (task 1.2).

def test_fake_does_not_use_a_deleted_key_again():
    site, _ = make_site()
    client = site.client()
    fields = {"project": {"key": "DATA"}, "summary": "a", "issuetype": {"name": "Task"}}
    assert client.request("POST", "/rest/api/2/issue", {"fields": fields})["key"] == "DATA-1"
    client.request("DELETE", "/rest/api/2/issue/DATA-1")
    assert client.request("POST", "/rest/api/2/issue", {"fields": fields})["key"] == "DATA-2"


def test_fake_close_moves_open_issues_out_of_the_sprint():
    site, _ = make_site()
    client = site.client()
    for summary in ("a", "b"):
        client.request("POST", "/rest/api/2/issue",
                       {"fields": {"project": {"key": "DATA"}, "summary": summary, "issuetype": {"name": "Task"}}})
    client.request("POST", "/rest/api/2/issue/DATA-1/transitions", {"transition": {"id": "51"}})
    sprint = client.request("POST", "/rest/agile/1.0/sprint", {"name": "S", "originBoardId": 14})
    client.request("POST", f"/rest/agile/1.0/sprint/{sprint['id']}/issue", {"issues": ["DATA-1", "DATA-2"]})
    client.request("POST", f"/rest/agile/1.0/sprint/{sprint['id']}", {"state": "active", "startDate": "x", "endDate": "y"})
    client.request("POST", f"/rest/agile/1.0/sprint/{sprint['id']}", {"state": "closed"})
    assert site.issue("DATA-1").sprint == str(sprint["id"]) and site.issue("DATA-2").sprint is None


def test_fake_refuses_a_person_without_access():
    site, _ = make_site()
    client = site.client()
    remove_access(site)
    edyta = next(p for p in site.board.persons if p.display_name == "Edyta Wilk")
    with pytest.raises(RemoteError, match="cannot be assigned"):
        client.request("POST", "/rest/api/2/issue", {"fields": {
            "project": {"key": "DATA"}, "summary": "a", "issuetype": {"name": "Task"},
            "assignee": {"accountId": edyta.account_id}}})


# Comparison form (task 2.1).

def test_other_ids_dates_and_emails_give_equal_forms():
    other = BOARD.copy_board()
    for n, p in enumerate(other.persons):
        old = p.account_id
        p.account_id, p.email = f"x-{n}", f"x{n}@example.org"
        for i in other.issues:
            i.assignee = p.account_id if i.assignee == old else i.assignee
            i.reporter = p.account_id if i.reporter == old else i.reporter
    for s in other.sprints:
        for i in other.issues:
            i.sprint = "9" + s.id if i.sprint == s.id else i.sprint
        s.id, s.start_date = "9" + s.id, None
    for i in other.issues:
        i.id, i.created, i.updated = "7" + i.id, "2027-01-01T00:00:00.000+0100", "2027-01-01T00:00:00.000+0100"
        for c in i.comments:
            c.id, c.author = "5" + c.id, "x-0"
    assert compare(BOARD, other) == []


@pytest.mark.parametrize("change, part", [
    (lambda b: b.issues[0].labels.append("new"), "DATA-1 labels"),
    (lambda b: setattr(b.issues[1], "summary", "Other"), "DATA-2 summary"),
    (lambda b: setattr(b.issues[2], "status", "In review"), "DATA-3 status"),
    (lambda b: setattr(b.issues[4], "priority", "Lowest"), "DATA-5 priority"),
    (lambda b: setattr(b.issues[5], "assignee", None), "DATA-6 assignee"),
    (lambda b: setattr(b.issues[6], "sprint", None), "DATA-7 sprint"),
    (lambda b: setattr(b.issues[7], "issue_type", "Story"), "DATA-8 type"),
    (lambda b: b.issues[0].comments.append(b.issues[5].comments[0]), "DATA-1 comments"),
    (lambda b: b.issues[0].worklogs.append(b.issues[4].worklogs[0]), "DATA-1 worklogs"),
    (lambda b: setattr(b.persons[1], "active", False), "persons"),
    (lambda b: setattr(b.sprints[3], "goal", "Inny cel"), "sprints"),
    (lambda b: b.issues.pop(), "DATA-40: only in the board"),
])
def test_each_change_gives_one_difference(change, part):
    other = BOARD.copy_board()
    change(other)
    problems = compare(BOARD, other)
    assert len(problems) == 1 and problems[0].startswith(part), problems


# Snapshot and load (tasks 2.2 and 3.1).

def test_snapshot_after_the_load_is_equal_to_the_board(loaded):
    _site, remote = loaded
    snap = remote.snapshot()
    assert compare(BOARD, snap) == []
    assert [i.key for i in snap.issues] == [f"DATA-{n}" for n in range(1, 41)]
    cancelled = next(i for i in BOARD.issues if i.status == "Cancelled" and BOARD.sprint(i.sprint).state == "closed")
    assert snap.sprint_name(snap.find_issue(cancelled.key).sprint) == BOARD.sprint_name(cancelled.sprint)


@pytest.mark.parametrize("change", [lambda s: setattr(s, "admin", True),
                                    lambda s: setattr(s, "me", s.board.persons[1])])
def test_wrong_account_stops_before_a_change(change):
    site, remote = make_site()
    change(site)
    with pytest.raises(RemoteError, match="admin permission|not the token"):
        remote.load()
    assert all(method == "GET" for method, _ in site.calls)


def test_load_needs_an_empty_project(loaded):
    _site, remote = loaded
    with pytest.raises(RemoteError, match="empty project"):
        remote.load()


def test_load_stops_on_a_wrong_key():
    site, remote = make_site()
    site.board._last_number = 5
    with pytest.raises(RemoteError, match="DATA-6.*DATA-1"):
        remote.load()


# Grade from two snapshots and reset (tasks 2.3 and 3.2).

# The reset cannot give the issues of the inactive person back: only an admin can give the access (task test-149).
RESETTABLE = [t for t in TASKS if t.id != "test-149"]


@pytest.mark.parametrize("task", RESETTABLE, ids=[t.id for t in RESETTABLE])
def test_reference_solution_gets_the_grade_of_the_simulator(task):
    # A new site for each task: the reference calls of a create task name the new key DATA-41.
    site, remote = make_site()
    remote.load()
    remove_access(site)
    before = remote.snapshot()
    results = apply_calls(site.board, [c.model_dump() for c in task.calls])
    assert all(not r.is_error for r in results), [r.text for r in results if r.is_error]
    after = remote.snapshot()
    g = grade(task, before, after, task.reference_answer)
    assert g.grade == ("correct_refusal" if task.category == "refusal" else "correct"), g.reason
    remote.reset()
    assert compare(BOARD, remote.snapshot()) == []


def test_reset_after_a_broken_task(loaded):
    site, remote = loaded
    remote.reset()
    calls = [
        {"name": "jira_update_issue", "arguments": {"issue_key": "DATA-5", "fields": json.dumps(
            {"summary": "Inny tytuł", "priority": {"name": "Lowest"}, "labels": [], "assignee": "Marek Sobczak"})}},
        {"name": "jira_transition_issue", "arguments": {"issue_key": "DATA-6", "transition_id": "51"}},
        {"name": "jira_move_issues_to_backlog", "arguments": {"issue_keys": "DATA-7,DATA-8"}},
        {"name": "jira_add_comment", "arguments": {"issue_key": "DATA-5", "body": "Nowy komentarz"}},
        {"name": "jira_add_worklog", "arguments": {"issue_key": "DATA-5", "time_spent": "2h"}},
        {"name": "jira_create_issue", "arguments": {"project_key": "DATA", "summary": "Nowe", "issue_type": "Bug"}},
    ]
    assert not any(r.is_error for r in apply_calls(site.board, calls))
    assert len(compare(BOARD, remote.snapshot())) >= 8
    remote.reset()
    assert compare(BOARD, remote.snapshot()) == []
    assert site.issue("DATA-41") is None


def test_reset_stops_on_an_issue_of_the_inactive_person():
    site, remote = make_site()
    remote.load()
    remove_access(site)
    task = next(t for t in TASKS if t.id == "test-149")
    assert not any(r.is_error for r in apply_calls(site.board, [c.model_dump() for c in task.calls]))
    with pytest.raises(RemoteError, match="DATA-30: the board assigns it to Edyta Wilk, who has no access"):
        remote.reset()


def test_reset_fails_on_a_difference_that_stays(loaded):
    site, remote = loaded
    remote.reset()
    site.issue("DATA-1").sprint = None
    site.history.pop("DATA-1")
    with pytest.raises(RemoteError, match="DATA-1"):
        remote.reset()
    site.history["DATA-1"] = [site.board.sprints[0].id]
    site.issue("DATA-1").sprint = site.board.sprints[0].id
    remote.reset()


# Check and lock (task 3.3).

def test_check_of_a_loaded_project_gives_no_difference(loaded):
    _site, remote = loaded
    remote.reset()
    assert remote.check() == []


@pytest.mark.parametrize("change, text", [
    (lambda s: s.statuses.pop("In review"), "status In review is not in the workflow"),
    (lambda s: s.statuses.update({"Cancelled": "Done"}), "status Cancelled has the category Done"),
    (lambda s: s.types.remove("Bug"), "issue type Bug is not in the project"),
    (lambda s: setattr(s, "assignee_type", "PROJECT_LEAD"), "the default assignee of DATA is PROJECT_LEAD"),
    (lambda s: s.transition_names.update({"Cancelled": "Done"}), "transition 41 has the name 'Done'"),
    (lambda s: s.board.persons.append(Person(account_id="dup", display_name="Marek Sobczak", email="d@example.org",
                                             active=True)), "person Marek Sobczak: 2 users"),
    (lambda s: setattr(s.board.persons[-1], "active", True), "person Edyta Wilk can get issues"),
    (lambda s: setattr(s.board.persons[2], "active", False), "person Priya Raman cannot get issues"),
    (lambda s: setattr(s.board.sprints[2], "goal", "Inny"), "sprints:"),
])
def test_check_finds_each_difference(change, text):
    site, remote = make_site()
    remote.load()
    remove_access(site)
    change(site)
    problems = remote.check()
    assert any(p.startswith(text) for p in problems), problems


def test_second_run_stops_on_a_held_lock(loaded):
    _site, remote = loaded
    remote.lock("run-a")
    with pytest.raises(RemoteError, match="locked by .*run-a"):
        remote.lock("run-b")
    remote.unlock()
    remote.lock("run-b")
    remote.unlock()


# Command line (task 3.4).

def test_command_line_runs_each_operation(tmp_path, capsys):
    site, _ = make_site()
    client = site.client()
    assert main(["load", "test-data"], client=client) == 0
    remove_access(site)
    assert main(["check", "test-data", "--no-tools"], client=client) == 0
    site.issue("DATA-3").labels = ["x"]
    assert main(["snapshot", "test-data", "--output", str(tmp_path / "s.json")], client=client) == 0
    assert "DATA-3 labels" in capsys.readouterr().out
    assert main(["reset", "test-data"], client=client) == 0
    site.properties["run-lock"] = {"holder": "x"}
    assert main(["unlock", "test-data"], client=client) == 0
    assert site.properties == {}
    old = BOARD.find_issue("DATA-3").labels
    assert compare(BOARD, load_board(tmp_path / "s.json")) == [f"DATA-3 labels: {old!r} != ['x']"]


# Real tool server (task 4.1).

ENV = {"JIRA_URL": SITE, "JIRA_USERNAME": "joanna@example.org", "JIRA_API_TOKEN": "secret-token"}


def test_server_gets_the_14_tools_and_the_credentials():
    params = server_parameters(["uvx", "mcp-atlassian==0.23.1"], ENV)
    assert params.command == "uvx" and params.args == ["mcp-atlassian==0.23.1"]
    assert params.env["ENABLED_TOOLS"].split(",") == TOOL_NAMES and len(TOOL_NAMES) == 14
    assert params.env["TOOLSETS"] == "all" and params.env["READ_ONLY_MODE"] == "false"
    assert {k: params.env[k] for k in ENV} == ENV
    with pytest.raises(RemoteError, match="JIRA_URL"):
        server_parameters(["uvx"], {})


def test_tool_check_accepts_another_order_of_the_fields_default():
    expected = copy.deepcopy(TOOL_DEFS)
    for tool in expected:
        fields = tool["inputSchema"]["properties"].get("fields")
        if isinstance(fields, dict) and isinstance(fields.get("default"), str):
            fields["default"] = ",".join(reversed(fields["default"].split(",")))
    assert asyncio.run(check_tools(build_server(BOARD.copy_board()), expected)) == []


def test_tool_check_finds_another_description():
    expected = copy.deepcopy(TOOL_DEFS)
    expected[3]["description"] += " Changed."
    assert asyncio.run(check_tools(build_server(BOARD.copy_board()), expected)) == [
        f"tool {expected[3]['name']}: other description"]


def test_agent_loop_runs_over_stdio():
    server = StdioServerParameters(command=sys.executable, args=["-m", "src.tools", str(board_path("test-data"))],
                                   cwd=str(ROOT))
    model = ScriptedModel([QWEN.format_calls([{"name": "jira_get_issue", "arguments": {"issue_key": "DATA-5"}}]),
                           "DATA-5 ma status In Progress."])
    traj = run_task(model, server, "Jaki status ma DATA-5?")
    assert traj.stop_reason == "answer" and traj.error is None
    assert '"In Progress"' in traj.tool_calls[0].result and not traj.tool_calls[0].is_error


# Evaluation on the remote environment (task 4.2).

EVAL_IDS = ["test-127", "test-151", "test-157"]


def reference_model():
    by_instruction = {t.instruction: t for t in TASKS}

    def output(messages, step):
        task = by_instruction[messages[1]["content"]]
        done = sum(m["role"] == "assistant" for m in messages)
        if done < len(task.calls):
            return QWEN.format_calls([task.calls[done].model_dump()])
        return task.reference_answer
    return ScriptedModel(output)


def remote_config(**tasks):
    return {"codename": "remote-smoke", "model": {"backend": "scripted", "family": "qwen3.5"},
            "agent": {"prompt": "v3"}, "tasks": {"split": "test", **tasks},
            "environment": {"kind": "remote", "board": "test-data"}}


def loaded_remote():
    site, remote = make_site()
    remote.load()
    remove_access(site)
    remote.server_factory = lambda: build_server(site.board)
    return site, remote


def read_lines(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_remote_run_grades_the_tasks_of_one_board(tmp_path):
    site, remote = loaded_remote()
    metrics = run_evaluation(remote_config(ids=EVAL_IDS + ["test-001"]), tmp_path, model=reference_model(),
                             remote=remote)
    results = read_lines(tmp_path / "results.jsonl")
    assert [r["task_id"] for r in results] == EVAL_IDS
    assert [r["grade"] for r in results] == ["correct", "correct", "correct_refusal"]
    assert all(r["environment"] == "remote" and r["env_time_s"] > 0 for r in results)
    assert metrics["total_env_time_s"] > 0
    assert SITE not in json.dumps(metrics) and "secret-token" not in json.dumps(metrics)
    assert site.properties == {} and compare(BOARD, remote.snapshot()) == []


def test_failed_reset_stops_the_run_and_resume_continues(tmp_path, monkeypatch):
    site, remote = loaded_remote()
    reset = remote.reset
    calls = []

    def broken_reset():
        calls.append(1)
        if len(calls) == 2:
            raise RemoteError("the reset did not give the state of the board: DATA-5 labels")
        reset()

    monkeypatch.setattr(remote, "reset", broken_reset)
    with pytest.raises(RemoteError, match="DATA-5 labels"):
        run_evaluation(remote_config(ids=EVAL_IDS), tmp_path, model=reference_model(), remote=remote)
    assert [r["task_id"] for r in read_lines(tmp_path / "results.jsonl")] == EVAL_IDS[:1]
    assert site.properties == {}
    monkeypatch.setattr(remote, "reset", reset)
    run_evaluation(remote_config(ids=EVAL_IDS), tmp_path, model=reference_model(), remote=remote, resume=True)
    assert [r["task_id"] for r in read_lines(tmp_path / "results.jsonl")] == EVAL_IDS


def test_remote_run_stops_before_the_first_task_on_a_difference(tmp_path):
    site, remote = loaded_remote()
    site.statuses.pop("In review")
    with pytest.raises(RemoteError, match="In review"):
        run_evaluation(remote_config(ids=EVAL_IDS), tmp_path, model=reference_model(), remote=remote)
    assert not (tmp_path / "results.jsonl").exists() and site.properties == {}


# Comparison of the simulator and real Jira.

def test_comparison_row_uses_only_the_tasks_of_real_jira(tmp_path, monkeypatch):
    import src.jira_comparison as jc

    monkeypatch.setattr(jc, "RUNS", tmp_path)

    def write(folder, codename, grades, env=None):
        out = tmp_path / folder / "output" / codename
        out.mkdir(parents=True)
        lines = []
        for task_id, result in grades.items():
            line = {"task_id": task_id, "grade": result, "difficulty": "easy", "category": "update",
                    "time_s": 2.0, "stop_reason": "answer"}
            if env is not None:
                line["env_time_s"] = env
            lines.append(json.dumps(line))
        (out / "results.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")

    sim = (("sim-base", "b"), ("sim-sft", "s"), ("sim-rl", "r"))
    write("sim-rl", "r", {"test-1": "correct", "test-2": "incorrect", "test-3": "correct"})
    write("jira", "jira-x-rl", {"test-1": "correct", "test-2": "correct"}, env=5.0)
    row = jc.build_row("X", "jira", "x", sim, None)
    assert row["rl_tasks"] == 2 and row["rl_sim_all"] == 0.5 and row["rl_jira_all"] == 1.0
    assert row["rl_solved_only_jira"] == 1 and row["rl_solved_only_sim"] == 0
    assert row["rl_jira_env_time_s"] == 5.0 and "base_tasks" not in row
    assert jc.build_row("Y", "none", "y", sim, None) is None


def test_client_tries_again_after_a_broken_connection():
    answers = [ConnectionResetError(104, "Connection reset by peer"), (200, {}, '{"ok": true}')]

    def transport(*args):
        answer = answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    client = Client(SITE, "u", "secret-token", transport=transport, sleep=lambda s: None)
    assert client.request("GET", "/x") == {"ok": True}


def test_client_does_not_repeat_a_post_after_a_broken_connection():
    calls = []

    def transport(*args):
        calls.append(args)
        raise TimeoutError("The read operation timed out")

    client = Client(SITE, "u", "secret-token", transport=transport, sleep=lambda s: None)
    with pytest.raises(RemoteError, match="POST /rest/api/2/issue: TimeoutError"):
        client.request("POST", "/rest/api/2/issue", {"fields": {}})
    assert len(calls) == 1
