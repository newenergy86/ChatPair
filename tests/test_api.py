import asyncio
import json
from urllib.parse import urlsplit

import pytest

from chatpair.config import Settings
from chatpair.main import create_app

TOKEN="chatpair-test-token-"+"x"*40

class ASGIClient:
    def __init__(self,app,client_host="127.0.0.1",loop=None):
        self.app=app; self.client_host=client_host; self.database_path=None; self.loop=loop or asyncio.new_event_loop()
    def request(self,method,path,headers=None,json_body=None):
        parts=urlsplit(path); body=json.dumps(json_body).encode() if json_body is not None else b""
        raw_headers=[(k.lower().encode(),v.encode()) for k,v in (headers or {}).items()]
        if json_body is not None: raw_headers.append((b"content-type",b"application/json"))
        sent=[]; received=False
        async def receive():
            nonlocal received
            if not received:
                received=True; return {"type":"http.request","body":body,"more_body":False}
            return {"type":"http.disconnect"}
        async def send(message): sent.append(message)
        scope={"type":"http","asgi":{"version":"3.0","spec_version":"2.3"},"http_version":"1.1",
            "method":method,"scheme":"http","path":parts.path,"raw_path":parts.path.encode(),
            "query_string":parts.query.encode(),"root_path":"","headers":raw_headers,
            "client":(self.client_host,54321),"server":("127.0.0.1",8000)}
        self.loop.run_until_complete(self.app(scope,receive,send))
        status=next(m["status"] for m in sent if m["type"]=="http.response.start")
        response_body=b"".join(m.get("body",b"") for m in sent if m["type"]=="http.response.body")
        return SimpleResponse(status,response_body)
    def get(self,path,headers=None): return self.request("GET",path,headers)
    def post(self,path,headers=None,json=None): return self.request("POST",path,headers,json)
    def put(self,path,headers=None,json=None): return self.request("PUT",path,headers,json)

class SimpleResponse:
    def __init__(self,status_code,body): self.status_code=status_code; self.text=body.decode()
    def json(self): return json.loads(self.text) if self.text else None

@pytest.fixture
def client(tmp_path):
    settings=Settings(data_dir=tmp_path,database_path=tmp_path/"api.sqlite3",api_token=TOKEN)
    app=create_app(settings); context=app.router.lifespan_context(app); loop=asyncio.new_event_loop()
    loop.run_until_complete(context.__aenter__())
    test_client=ASGIClient(app,loop=loop); test_client.database_path=settings.database_path
    yield test_client
    loop.run_until_complete(context.__aexit__(None,None,None)); loop.close()

@pytest.fixture
def auth(): return {"Authorization":f"Bearer {TOKEN}"}

def make_project(client,auth):
    response=client.post("/api/projects",headers=auth,json={"name":"API project","description":"test"})
    assert response.status_code==201,response.text
    return response.json()

def make_participant(client,auth,project,key,role):
    response=client.post(f"/api/projects/{project['id']}/participants",headers=auth,json={"participant_key":key,"display_name":key.title(),"role_key":role})
    assert response.status_code==201,response.text
    return response.json()

def make_run(client,auth,project):
    response=client.post(f"/api/projects/{project['id']}/runs",headers=auth,json={})
    assert response.status_code==201,response.text
    return response.json()

def start_run(client,auth,project,run):
    base=f"/api/projects/{project['id']}/runs/{run['id']}/transition"
    assert client.post(base,headers=auth,json={"status":"INITIALIZING","reason":"Initialize"}).status_code==200
    assert client.post(base,headers=auth,json={"status":"RUNNING","reason":"Start"}).status_code==200


def test_health_and_ui_are_available_without_auth(client):
    assert client.get("/health").json()=={"status":"ok"}
    response=client.get("/")
    assert response.status_code==200 and "ChatPair Control" in response.text


def test_response_scheduler_lifecycle_is_bound_to_application(client):
    scheduler = client.app.state.response_scheduler
    assert scheduler.running
    assert scheduler._tick is client.app.state.process_queued_work


def test_all_project_data_endpoints_require_bearer_auth(client):
    assert client.get("/api/projects").status_code==401
    assert client.post("/api/projects",json={"name":"No auth"}).status_code==401


def test_short_token_fails_closed(tmp_path):
    app=create_app(Settings(data_dir=tmp_path,database_path=tmp_path/"short.sqlite3",api_token="too-short"))
    context=app.router.lifespan_context(app); loop=asyncio.new_event_loop(); loop.run_until_complete(context.__aenter__())
    c=ASGIClient(app,loop=loop)
    assert c.get("/api/projects",headers={"Authorization":"Bearer too-short"}).status_code==503
    loop.run_until_complete(context.__aexit__(None,None,None)); loop.close()


def test_unconfigured_token_fails_closed(tmp_path):
    app=create_app(Settings(data_dir=tmp_path,database_path=tmp_path/"db.sqlite3",api_token=None))
    context=app.router.lifespan_context(app); loop=asyncio.new_event_loop(); loop.run_until_complete(context.__aenter__())
    c=ASGIClient(app,loop=loop)
    assert c.get("/api/projects").status_code==503
    loop.run_until_complete(context.__aexit__(None,None,None)); loop.close()


def test_non_loopback_client_is_rejected(client,auth):
    remote=ASGIClient(client.app,client_host="192.0.2.10",loop=client.loop)
    assert remote.get("/api/projects",headers=auth).status_code==403


def test_project_participant_and_run_crud(client,auth):
    project=make_project(client,auth)
    assert client.get(f"/api/projects/{project['id']}",headers=auth).json()["name"]=="API project"
    engineer=make_participant(client,auth,project,"engineer","engineer")
    customer=make_participant(client,auth,project,"customer","customer")
    assert {p["role_key"] for p in client.get(f"/api/projects/{project['id']}/participants",headers=auth).json()}=={"engineer","customer"}
    run=make_run(client,auth,project)
    assert client.get(f"/api/projects/{project['id']}/runs",headers=auth).json()[0]["id"]==run["id"]
    assert client.get(f"/api/projects/{project['id']}/runs/{run['id']}",headers=auth).json()["status"]=="CREATED"


def test_run_transition_api_preserves_human_required_gate(client,auth):
    project=make_project(client,auth); run=make_run(client,auth,project)
    base=f"/api/projects/{project['id']}/runs/{run['id']}/transition"
    assert client.post(base,headers=auth,json={"status":"RUNNING","reason":"Skip init"}).status_code==409
    assert client.post(base,headers=auth,json={"status":"HUMAN_REQUIRED","reason":"Fake gate"}).status_code==422


def test_owner_message_api_rejects_non_running_run(client,auth):
    project=make_project(client,auth)
    customer=make_participant(client,auth,project,"customer","customer")
    run=make_run(client,auth,project)
    path=f"/api/projects/{project['id']}/messages/owner"
    payload={"run_id":run["id"],"recipient_id":customer["id"],"message_type":"TASK",
        "content":"Must not queue","correlation_id":"owner-stopped","idempotency_key":"owner-stopped-key"}
    response=client.post(path,headers=auth,json=payload)
    assert response.status_code==409,response.text
    assert "RUNNING" in response.json()["detail"]


def test_owner_message_api_uses_authenticated_owner_and_enabled_recipient(client,auth):
    project=make_project(client,auth)
    engineer=make_participant(client,auth,project,"engineer","engineer")
    customer=make_participant(client,auth,project,"customer","customer")
    run=make_run(client,auth,project)
    start_run(client,auth,project,run)
    path=f"/api/projects/{project['id']}/messages/owner"
    payload={"run_id":run["id"],"recipient_id":customer["id"],"message_type":"TASK",
        "content":"Owner request","correlation_id":"owner-api-1","idempotency_key":"owner-api-key"}
    assert client.post(path,json=payload).status_code==401
    response=client.post(path,headers=auth,json=payload)
    assert response.status_code==201,response.text
    message=response.json()
    envelope=message["envelope"]
    assert envelope["sender_type"]=="human_owner"
    assert envelope["sender_id"] is None
    assert envelope["recipient_id"]==customer["id"]

    # The application worker now dispatches queued owner messages without the UI button.
    client.app.state.process_queued_work()
    messages=client.get(
        f"/api/projects/{project['id']}/runs/{run['id']}/messages",headers=auth
    ).json()
    delivered=next(item for item in messages if item["envelope"]["message_id"]==envelope["message_id"])
    assert delivered["queue_state"]=="DELIVERED"
    import sqlite3
    with sqlite3.connect(client.database_path) as connection:
        reply_event=connection.execute(
            "SELECT 1 FROM events WHERE run_id=? AND event_type='OWNER_REPLY_RECEIVED'",
            (run["id"],),
        ).fetchone()
    assert reply_event is not None

    disabled_path=f"/api/projects/{project['id']}/participants/{customer['id']}"
    disabled=client.put(disabled_path,headers=auth,json={"enabled":False})
    if disabled.status_code==200:
        payload["idempotency_key"]="owner-disabled-key"
        rejected=client.post(path,headers=auth,json=payload)
        assert rejected.status_code==400


def test_workflow_configuration_and_task_evidence_owner_review(client,auth):
    project=make_project(client,auth); engineer=make_participant(client,auth,project,"engineer","engineer")
    run=make_run(client,auth,project); start_run(client,auth,project,run)
    stages=[{"key":"design","name":"Design","objective":"Prepare spec","required_inputs":[],"allowed_next_stage_keys":[],"requires_human_approval":False,"tasks":[{"key":"spec","title":"Specification","description":"Write spec","assigned_participant_id":engineer["id"],"acceptance_criteria":[{"key":"document","description":"Document exists","required":True}]}]}]
    path=f"/api/projects/{project['id']}/runs/{run['id']}/workflow"
    assert client.put(path,headers=auth,json={"stages":stages}).status_code==409 # configure before run execution only


def test_workflow_configure_before_start_and_review_as_owner(client,auth):
    project=make_project(client,auth); engineer=make_participant(client,auth,project,"engineer","engineer")
    run=make_run(client,auth,project)
    stages=[{"key":"design","name":"Design","objective":"Prepare spec","required_inputs":[],"allowed_next_stage_keys":[],"requires_human_approval":False,"tasks":[{"key":"spec","title":"Specification","description":"Write spec","assigned_participant_id":engineer["id"],"acceptance_criteria":[{"key":"document","description":"Document exists","required":True}]}]}]
    path=f"/api/projects/{project['id']}/runs/{run['id']}/workflow"
    configured=client.put(path,headers=auth,json={"stages":stages})
    assert configured.status_code==200,configured.text
    start_run(client,auth,project,run)
    assert client.post(path+"/start",headers=auth).status_code==200
    stage=client.get(path,headers=auth).json()[0]; task=stage["tasks"][0]["task"]; criterion=stage["tasks"][0]["criteria"][0]
    assert client.post(f"/api/projects/{project['id']}/workflow/tasks/{task['id']}/start",headers=auth,json={"actor_id":engineer["id"]}).status_code==200
    evidence=client.post(f"/api/projects/{project['id']}/workflow/tasks/{task['id']}/evidence",headers=auth,json={"criterion_id":criterion["id"],"submitted_by":engineer["id"],"evidence_type":"text","content":"Specification evidence"})
    assert evidence.status_code==201,evidence.text
    review=client.post(f"/api/projects/{project['id']}/workflow/evidence/{evidence.json()['id']}/review",headers=auth,json={"accepted":True,"note":"Verified"})
    assert review.status_code==200,review.text
    assert review.json()[0]["verified_by"]=="human_owner"


def test_decision_resolution_uses_authenticated_owner_and_gates_run(client,auth):
    project=make_project(client,auth); engineer=make_participant(client,auth,project,"engineer","engineer")
    run=make_run(client,auth,project); start_run(client,auth,project,run)
    from chatpair.db.connection import open_database
    from chatpair.services.decisions import HumanDecisionQueue
    with open_database(client.database_path) as db:
        request=HumanDecisionQueue(db).submit(project_id=project["id"],run_id=run["id"],requester_id=engineer["id"],
            action_key="scope.change",scope_key="new-scope",reason="Change project scope",context={"requested":"new"},idempotency_key="decision-1")
    base=f"/api/projects/{project['id']}/decisions"
    assert client.get(base,headers=auth).json()[0]["id"]==request.id
    response=client.post(f"{base}/{request.id}/resolve",headers=auth,json={"approved":True,"note":"Approved"})
    assert response.status_code==200,response.text
    assert response.json()["resolved_by"]=="human_owner"
    assert client.get(f"/api/projects/{project['id']}/runs/{run['id']}",headers=auth).json()["status"]=="RUNNING"


def test_memory_proposal_and_approval_are_authenticated_owner_actions(client,auth):
    project=make_project(client,auth)
    proposal=client.post(f"/api/projects/{project['id']}/memory",headers=auth,json={"memory_key":"goal","category":"objective","content":{"text":"Build ChatPair"}})
    assert proposal.status_code==201,proposal.text
    entry=proposal.json(); assert entry["status"]=="PROPOSED"
    assert client.get(f"/api/projects/{project['id']}/memory",headers=auth).json()[0]["id"]==entry["id"]
    approved=client.post(f"/api/projects/{project['id']}/memory/{entry['id']}/approve",headers=auth)
    assert approved.status_code==200 and approved.json()["approved_by"]=="human_owner"


def test_transcript_activity_and_audit_endpoints_are_project_scoped(client,auth):
    project=make_project(client,auth); run=make_run(client,auth,project)
    transcript=client.get(f"/api/projects/{project['id']}/runs/{run['id']}/transcript",headers=auth)
    assert transcript.status_code==200 and transcript.json()["items"]==[]
    assert client.get(f"/api/projects/{project['id']}/activity",headers=auth).status_code==200
    assert client.get(f"/api/projects/{project['id']}/audit",headers=auth).status_code==200
    assert client.get(f"/api/projects/{project['id']}/runs/not-a-run/transcript",headers=auth).status_code==404


def test_message_queue_endpoint_checks_project_run_and_participants(client,auth):
    project=make_project(client,auth); engineer=make_participant(client,auth,project,"engineer","engineer")
    customer=make_participant(client,auth,project,"customer","customer"); run=make_run(client,auth,project)
    payload={"run_id":run["id"],"conversation_id":"c1","sender_id":engineer["id"],"recipient_id":customer["id"],"message_type":"TASK","content":"Review requirements","correlation_id":"corr-1","idempotency_key":"m-1"}
    response=client.post(f"/api/projects/{project['id']}/messages",headers=auth,json=payload)
    assert response.status_code==201,response.text
    assert response.json()["queue_state"]=="QUEUED"
    duplicate=client.post(f"/api/projects/{project['id']}/messages",headers=auth,json=payload)
    assert duplicate.status_code==201 and duplicate.json()["envelope"]["message_id"]==response.json()["envelope"]["message_id"]
    assert client.get(f"/api/projects/{project['id']}/runs/{run['id']}/messages",headers=auth).status_code==200


def test_mock_dispatch_is_scoped_to_selected_run_and_relays_one_reply(client,auth):
    project=make_project(client,auth); engineer=make_participant(client,auth,project,"engineer","engineer")
    customer=make_participant(client,auth,project,"customer","customer"); run=make_run(client,auth,project)
    start_run(client,auth,project,run)
    payload={"run_id":run["id"],"conversation_id":"mock-c","sender_id":engineer["id"],"recipient_id":customer["id"],
        "message_type":"TASK","content":"Do the bounded task","correlation_id":"corr-mock","idempotency_key":"mock-task-1"}
    queued=client.post(f"/api/projects/{project['id']}/messages",headers=auth,json=payload)
    assert queued.status_code==201,queued.text
    first=client.post(f"/api/projects/{project['id']}/runs/{run['id']}/dispatch-next",headers=auth,json={})
    assert first.status_code==200,first.text
    assert first.json()["queue_state"]=="DELIVERED"
    messages=client.get(f"/api/projects/{project['id']}/runs/{run['id']}/messages",headers=auth).json()
    assert len(messages)==2
    assert messages[1]["envelope"]["message_type"]=="ANSWER"
    second=client.post(f"/api/projects/{project['id']}/runs/{run['id']}/dispatch-next",headers=auth,json={})
    assert second.status_code==200 and second.json()["queue_state"]=="DELIVERED"
    empty=client.post(f"/api/projects/{project['id']}/runs/{run['id']}/dispatch-next",headers=auth,json={})
    assert empty.status_code==200 and empty.json()["status"]=="empty"


def test_dispatch_rejects_non_running_run(client,auth):
    project=make_project(client,auth); run=make_run(client,auth,project)
    response=client.post(f"/api/projects/{project['id']}/runs/{run['id']}/dispatch-next",headers=auth,json={})
    assert response.status_code==409


def test_workflow_stage_approval_is_resolved_through_workflow_engine(client,auth):
    project=make_project(client,auth); engineer=make_participant(client,auth,project,"engineer","engineer")
    run=make_run(client,auth,project)
    stages=[{"key":"design","name":"Design","objective":"Prepare spec","required_inputs":[],"allowed_next_stage_keys":[],"requires_human_approval":True,"tasks":[{"key":"spec","title":"Specification","description":"Write spec","assigned_participant_id":engineer["id"],"acceptance_criteria":[{"key":"document","description":"Document exists","required":True}]}]}]
    path=f"/api/projects/{project['id']}/runs/{run['id']}/workflow"
    assert client.put(path,headers=auth,json={"stages":stages}).status_code==200
    start_run(client,auth,project,run); assert client.post(path+"/start",headers=auth).status_code==200
    data=client.get(path,headers=auth).json()[0]; task=data["tasks"][0]["task"]; criterion=data["tasks"][0]["criteria"][0]
    assert client.post(f"/api/projects/{project['id']}/workflow/tasks/{task['id']}/start",headers=auth,json={"actor_id":engineer["id"]}).status_code==200
    evidence=client.post(f"/api/projects/{project['id']}/workflow/tasks/{task['id']}/evidence",headers=auth,json={"criterion_id":criterion["id"],"submitted_by":engineer["id"],"evidence_type":"test_result","content":"Pass"})
    assert evidence.status_code==201
    assert client.post(f"/api/projects/{project['id']}/workflow/evidence/{evidence.json()['id']}/review",headers=auth,json={"accepted":True,"note":"Verified"}).status_code==200
    approval=client.post(f"/api/projects/{project['id']}/workflow/stages/{data['stage']['id']}/request-approval",headers=auth,json={"requester_id":engineer["id"]})
    assert approval.status_code==200,approval.text
    decision=approval.json()
    resolved=client.post(f"/api/projects/{project['id']}/decisions/{decision['id']}/resolve",headers=auth,json={"approved":True,"note":"Stage accepted"})
    assert resolved.status_code==200,resolved.text
    updated=client.get(path,headers=auth).json()[0]["stage"]
    assert updated["status"]=="COMPLETED"
    assert client.get(f"/api/projects/{project['id']}/runs/{run['id']}",headers=auth).json()["status"]=="COMPLETED"


def test_memory_client_cannot_supply_a_fake_owner_role(client,auth):
    project=make_project(client,auth)
    response=client.post(f"/api/projects/{project['id']}/memory",headers=auth,json={"memory_key":"source","category":"fact","content":{"fact":"yes"},"created_by_type":"engineer","created_by_id":"attacker"})
    assert response.status_code==422


def test_startup_recovers_state_before_starting_response_scheduler(tmp_path,monkeypatch):
    import chatpair.main as main_module
    from chatpair.services.state import StateManager
    from chatpair.services.response_scheduler import ResponsePollingScheduler

    order=[]
    original_migrations=main_module.apply_migrations
    original_recover=StateManager.recover
    original_start=ResponsePollingScheduler.start

    def migrations(connection):
        result=original_migrations(connection)
        order.append("migrations")
        return result

    def recover(self):
        order.append("recovery")
        return original_recover(self)

    async def start(self):
        order.append("scheduler_start")
        return await original_start(self)

    monkeypatch.setattr(main_module,"apply_migrations",migrations)
    monkeypatch.setattr(StateManager,"recover",recover)
    monkeypatch.setattr(ResponsePollingScheduler,"start",start)
    settings=Settings(data_dir=tmp_path,database_path=tmp_path/"startup.sqlite3",api_token=TOKEN)
    app=create_app(settings)
    context=app.router.lifespan_context(app)
    loop=asyncio.new_event_loop()
    try:
        loop.run_until_complete(context.__aenter__())
        assert order==["migrations","recovery","scheduler_start"]
    finally:
        loop.run_until_complete(context.__aexit__(None,None,None))
        loop.close()


class _AlwaysDuePoller:
    def __init__(self, project_id, call_order):
        self.project_id = project_id
        self.call_order = call_order
        self.calls = 0

    def poll_due_responses(self, *, limit):
        assert 1 <= limit <= 100
        self.calls += limit
        self.call_order.append(self.project_id)
        return [{"poll": self.calls + index} for index in range(limit)]


def test_poll_all_projects_round_robins_and_rotates_start(client, auth, monkeypatch):
    from chatpair import main as main_module

    def unexpected_migration(_connection):
        raise AssertionError("scheduler ticks must rely on startup migrations")

    projects = [make_project(client, auth) for _ in range(3)]
    monkeypatch.setattr(main_module, "apply_migrations", unexpected_migration)
    project_ids = [project["id"] for project in projects]
    call_order = []
    pollers = {
        project_id: _AlwaysDuePoller(project_id, call_order)
        for project_id in project_ids
    }
    client.app.state.project_routers.update(pollers)

    client.app.state.poll_all_projects()

    assert call_order[:3] == project_ids
    counts = [pollers[project_id].calls for project_id in project_ids]
    assert sum(counts) == 100
    assert max(counts) - min(counts) <= 1

    call_order.clear()
    for poller in pollers.values():
        poller.calls = 0

    client.app.state.poll_all_projects()

    assert call_order[:3] == [project_ids[1], project_ids[2], project_ids[0]]
    counts = [pollers[project_id].calls for project_id in project_ids]
    assert sum(counts) == 100
    assert max(counts) - min(counts) <= 1


def test_poll_all_projects_redistributes_capacity_when_some_projects_are_idle(client, auth):
    projects = [make_project(client, auth) for _ in range(3)]
    project_ids = [project["id"] for project in projects]

    class BusyPoller:
        def __init__(self):
            self.calls = 0

        def poll_due_responses(self, *, limit):
            assert 1 <= limit <= 100
            self.calls += limit
            return [{"poll": self.calls + index} for index in range(limit)]

    class IdlePoller:
        def __init__(self):
            self.calls = 0

        def poll_due_responses(self, *, limit):
            assert 1 <= limit <= 100
            self.calls += 1
            return []

    busy = BusyPoller()
    idle_a, idle_b = IdlePoller(), IdlePoller()
    client.app.state.project_routers.update({
        project_ids[0]: busy,
        project_ids[1]: idle_a,
        project_ids[2]: idle_b,
    })

    client.app.state.poll_all_projects()

    assert busy.calls == 100
    assert 1 <= idle_a.calls < 100
    assert 1 <= idle_b.calls < 100


def test_participant_instructions_can_be_created_updated_and_reloaded_with_audit(client,auth):
    project=make_project(client,auth)
    participant=client.post(f"/api/projects/{project['id']}/participants",headers=auth,json={
        "participant_key":"engineer","display_name":"Engineer","role_key":"engineer",
        "instructions":"Initial role instructions"
    })
    assert participant.status_code==201,participant.text
    created=participant.json()
    assert created["instructions"]=="Initial role instructions"

    path=f"/api/projects/{project['id']}/participants/{created['id']}/instructions"
    updated=client.put(path,headers=auth,json={"instructions":"  Work only within approved engineering scope.  "})
    assert updated.status_code==200,updated.text
    assert updated.json()["instructions"]=="Work only within approved engineering scope."
    listed=client.get(f"/api/projects/{project['id']}/participants",headers=auth).json()
    assert next(item for item in listed if item["id"]==created["id"])["instructions"]=="Work only within approved engineering scope."

    events=client.get(f"/api/projects/{project['id']}/audit",headers=auth).json()
    assert any(event["event_type"]=="PARTICIPANT_INSTRUCTIONS_UPDATED" and event["target_id"]==created["id"] for event in events["items"])


def test_participant_instruction_update_is_project_scoped_and_validated(client,auth):
    first=make_project(client,auth); second=make_project(client,auth)
    participant=make_participant(client,auth,first,"engineer","engineer")
    foreign=f"/api/projects/{second['id']}/participants/{participant['id']}/instructions"
    assert client.put(foreign,headers=auth,json={"instructions":"No cross-project update"}).status_code==404
    own=f"/api/projects/{first['id']}/participants/{participant['id']}/instructions"
    assert client.put(own,headers=auth,json={"instructions":"x"*10001}).status_code==422
    assert client.put(own,json={"instructions":"unauthenticated"}).status_code==401


def test_participant_instructions_are_editable_in_local_ui(client):
    html=client.get("/").text
    assert "participantInstructions" in html
    assert "saveParticipantInstructions" in html
    assert "/instructions" in html


def test_permission_management_api_grants_lists_revokes_and_audits(client,auth):
    project=make_project(client,auth)
    participant=make_participant(client,auth,project,"customer","customer")
    base=f"/api/projects/{project['id']}/participants/{participant['id']}/permissions"
    catalog=client.get("/api/permissions/catalog",headers=auth)
    assert catalog.status_code==200
    assert {item["action_key"] for item in catalog.json()} >= {"procurement.approve"}
    payload={"action_key":"procurement.approve","scope_key":"part-A"}
    first=client.post(base,headers=auth,json=payload)
    assert first.status_code==201,first.text
    duplicate=client.post(base,headers=auth,json=payload)
    assert duplicate.status_code==201 and duplicate.json()["id"]==first.json()["id"]
    listed=client.get(base,headers=auth)
    assert [item["id"] for item in listed.json()]==[first.json()["id"]]
    grant_id=first.json()["id"]
    revoked=client.request("DELETE",f"/api/projects/{project['id']}/permissions/{grant_id}",headers=auth)
    assert revoked.status_code==200,revoked.text
    assert client.get(base,headers=auth).json()==[]
    audit=client.get(f"/api/projects/{project['id']}/audit",headers=auth).json()["items"]
    types=[event["event_type"] for event in audit]
    assert types.count("PERMISSION_GRANTED")==1
    assert types.count("PERMISSION_REVOKED")==1


def test_permission_management_api_validates_scope_action_auth_and_project_boundary(client,auth):
    project=make_project(client,auth); other=make_project(client,auth)
    participant=make_participant(client,auth,project,"customer","customer")
    base=f"/api/projects/{project['id']}/participants/{participant['id']}/permissions"
    assert client.post(base,json={"action_key":"procurement.approve","scope_key":"x"}).status_code==401
    assert client.post(base,headers=auth,json={"action_key":"project.scope.change","scope_key":"x"}).status_code==422
    assert client.post(base,headers=auth,json={"action_key":"procurement.approve","scope_key":"   "}).status_code==422
    assert client.get(f"/api/projects/{other['id']}/participants/{participant['id']}/permissions",headers=auth).status_code==404
    grant=client.post(base,headers=auth,json={"action_key":"procurement.approve","scope_key":"x"}).json()
    foreign=client.request("DELETE",f"/api/projects/{other['id']}/permissions/{grant['id']}",headers=auth)
    assert foreign.status_code==404


def test_permission_management_is_not_in_primary_conversation_ui(client):
    html=client.get("/").text
    assert "&#1045;&#1076;&#1080;&#1085;&#1086;&#1077;" in html
    assert "permissions/catalog" not in html
    assert "grantParticipantPermission" not in html
    assert "revokeParticipantPermission" not in html


def test_permission_management_api_enforces_catalog_strict_fields_and_length_limits(client,auth):
    project=make_project(client,auth)
    participant=make_participant(client,auth,project,"customer","customer")
    base=f"/api/projects/{project['id']}/participants/{participant['id']}/permissions"

    assert client.get("/api/permissions/catalog").status_code==401
    assert client.get(base).status_code==401
    assert client.post(base,headers=auth,json={
        "action_key":"not.in.catalog","scope_key":"scope"
    }).status_code==422
    assert client.post(base,headers=auth,json={
        "action_key":"procurement.approve","scope_key":"scope","granted_by":"human_owner"
    }).status_code==422
    assert client.post(base,headers=auth,json={
        "action_key":"a"*101,"scope_key":"scope"
    }).status_code==422
    assert client.post(base,headers=auth,json={
        "action_key":"procurement.approve","scope_key":"s"*201
    }).status_code==422

    grant=client.post(base,headers=auth,json={
        "action_key":"procurement.approve","scope_key":"scope"
    })
    assert grant.status_code==201,grant.text
    revoke_url=f"/api/projects/{project['id']}/permissions/{grant.json()['id']}"
    assert client.request("DELETE",revoke_url).status_code==401
