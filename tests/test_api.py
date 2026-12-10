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
    assert response.status_code==200 and "ChatPair" in response.text and "MockAdapter" in response.text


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


def test_guided_workspace_workflow_lifecycle(client,auth):
    project=make_project(client,auth)
    engineer=make_participant(client,auth,project,"engineer","engineer")
    make_participant(client,auth,project,"customer","customer")
    run=make_run(client,auth,project)
    stages=[{"key":"first-stage","name":"First stage","objective":"UI lifecycle smoke","required_inputs":[],"allowed_next_stage_keys":[],"requires_human_approval":False,"tasks":[{"key":"first-task","title":"First task","description":"Smoke test","assigned_participant_id":engineer["id"],"acceptance_criteria":[{"key":"result","description":"A result is recorded","required":True}]}]}]
    base=f"/api/projects/{project['id']}/runs/{run['id']}"
    assert client.put(base+"/workflow",headers=auth,json={"stages":stages}).status_code==200
    assert client.post(base+"/transition",headers=auth,json={"status":"INITIALIZING","reason":"Prepare"}).status_code==200
    assert client.post(base+"/transition",headers=auth,json={"status":"RUNNING","reason":"Start"}).status_code==200
    assert client.post(base+"/workflow/start",headers=auth).status_code==200
    workflow=client.get(base+"/workflow",headers=auth).json()
    assert workflow[0]["stage"]["status"]=="ACTIVE"
    assert workflow[0]["tasks"][0]["task"]["status"]=="READY"


def test_workspace_ui_exposes_actionable_api_diagnostics(client):
    response=client.get("/")
    assert response.status_code==200
    assert "HTTP ${r.status}" in response.text
    assert "?? ??????? ??????? ??????" in response.text
    assert "?????? ??????? ?? ????????" in response.text


def test_dialog_api_lists_and_dispatches_mock_exchange(client,auth):
    project=make_project(client,auth)
    engineer=make_participant(client,auth,project,"engineer","engineer")
    customer=make_participant(client,auth,project,"customer","customer")
    run=make_run(client,auth,project); start_run(client,auth,project,run)
    message_id="dialog-test-message"
    created=client.post(f"/api/projects/{project['id']}/messages",headers=auth,json={
        "run_id":run["id"],"conversation_id":f"{project['id']}:{run['id']}",
        "sender_id":engineer["id"],"recipient_id":customer["id"],"message_type":"QUESTION",
        "content":"Please clarify the requirements.","correlation_id":message_id,
        "idempotency_key":message_id,"metadata":{"source":"dialog-test"}})
    assert created.status_code==201,created.text
    messages_path=f"/api/projects/{project['id']}/runs/{run['id']}/messages"
    assert len(client.get(messages_path,headers=auth).json())==1
    dispatched=client.post(f"/api/projects/{project['id']}/runs/{run['id']}/dispatch-next",headers=auth)
    assert dispatched.status_code==200,dispatched.text
    rows=client.get(messages_path,headers=auth).json()
    assert len(rows)==2
    assert rows[0]["queue_state"]=="DELIVERED"
    assert rows[1]["envelope"]["sender_id"]==customer["id"]
    assert rows[1]["envelope"]["recipient_id"]==engineer["id"]
    assert rows[1]["queue_state"]=="QUEUED"
    reply=client.post(f"/api/projects/{project['id']}/runs/{run['id']}/dispatch-next",headers=auth)
    assert reply.status_code==200,reply.text
    rows=client.get(messages_path,headers=auth).json()
    assert rows[1]["queue_state"]=="DELIVERED"
    assert "Mock response:" in rows[1]["envelope"]["content"]


def test_dialog_is_the_primary_workspace_tab(client):
    response=client.get("/")
    assert response.status_code==200
    assert 'data-tab="dialog"' in response.text
    assert 'id="tab-dialog"' in response.text
    assert "sendDialogMessage()" in response.text
    assert "processDialogQueue()" in response.text
    assert "MockAdapter" in response.text


def test_dialog_ui_automatically_processes_mock_exchange_after_send():
    from pathlib import Path
    html=(Path(__file__).parents[1]/"src/chatpair/static/index.html").read_text(encoding="utf-8-sig")
    assert "await processDialogQueue(true)" in html
    assert "\u0418\u043d\u0436\u0435\u043d\u0435\u0440" in html and "\u0417\u0430\u043a\u0430\u0437\u0447\u0438\u043a" in html
    assert "\u041e\u0442\u043f\u0440\u0430\u0432\u0438\u0442\u044c \u0438 \u043f\u043e\u043b\u0443\u0447\u0438\u0442\u044c \u043e\u0442\u0432\u0435\u0442" in html


def test_owner_can_pause_resume_complete_and_stop_run(client,auth):
    project=make_project(client,auth); run=make_run(client,auth,project); start_run(client,auth,project,run)
    path=f"/api/projects/{project['id']}/runs/{run['id']}/transition"
    paused=client.post(path,headers=auth,json={"status":"PAUSED","reason":"Owner pause"})
    assert paused.status_code==200 and paused.json()["status"]=="PAUSED"
    resumed=client.post(path,headers=auth,json={"status":"RUNNING","reason":"Owner resume"})
    assert resumed.status_code==200 and resumed.json()["status"]=="RUNNING"
    completed=client.post(path,headers=auth,json={"status":"COMPLETED","reason":"Owner finished dialogue"})
    assert completed.status_code==200 and completed.json()["status"]=="COMPLETED"
    assert client.post(path,headers=auth,json={"status":"RUNNING","reason":"Cannot restart"}).status_code==409


def test_owner_can_stop_paused_run(client,auth):
    project=make_project(client,auth); run=make_run(client,auth,project); start_run(client,auth,project,run)
    path=f"/api/projects/{project['id']}/runs/{run['id']}/transition"
    assert client.post(path,headers=auth,json={"status":"PAUSED","reason":"Pause"}).status_code==200
    stopped=client.post(path,headers=auth,json={"status":"STOPPED","reason":"Owner stop"})
    assert stopped.status_code==200 and stopped.json()["status"]=="STOPPED"


def test_dialog_ui_exposes_run_controls_limits_and_localized_roles():
    from pathlib import Path
    html=(Path(__file__).parents[1]/"src/chatpair/static/index.html").read_text(encoding="utf-8-sig")
    assert "pauseRunButton" in html and "resumeRunButton" in html
    assert "completeRunButton" in html and "stopRunButton" in html
    assert "active.handoff_count" in html and "active.max_handoffs" in html
    assert "\\u0418\\u043d\\u0436\\u0435\\u043d\\u0435\\u0440" in html
    assert "\\u0417\\u0430\\u043a\\u0430\\u0437\\u0447\\u0438\\u043a" in html


def test_participant_update_api_edits_role_instructions_and_enabled_state(client,auth):
    project=make_project(client,auth)
    participant=make_participant(client,auth,project,"engineer","engineer")
    path=f"/api/projects/{project['id']}/participants/{participant['id']}"
    updated=client.put(path,headers=auth,json={
        "display_name":"Lead Engineer","role_key":"customer",
        "instructions":"Clarify requirements only","enabled":False
    })
    assert updated.status_code==200,updated.text
    data=updated.json()
    assert data["id"]==participant["id"]
    assert data["display_name"]=="Lead Engineer"
    assert data["role_key"]=="customer"
    assert data["instructions"]=="Clarify requirements only"
    assert data["enabled"] is False
    assert client.get(f"/api/projects/{project['id']}/participants",headers=auth).json()[0]["updated_at"]==data["updated_at"]


def test_participant_update_api_enforces_auth_scope_and_role(client,auth):
    project=make_project(client,auth)
    other=make_project(client,auth)
    participant=make_participant(client,auth,project,"engineer","engineer")
    path=f"/api/projects/{project['id']}/participants/{participant['id']}"
    payload={"display_name":"Engineer","role_key":"engineer","instructions":"","enabled":True}
    assert client.put(path,json=payload).status_code==401
    assert client.put(f"/api/projects/{other['id']}/participants/{participant['id']}",headers=auth,json=payload).status_code==404
    payload["role_key"]="human_owner"
    assert client.put(path,headers=auth,json=payload).status_code==422


def test_participant_cards_visibly_distinguish_enabled_and_disabled_states():
    from pathlib import Path
    html=(Path(__file__).parents[1]/"src/chatpair/static/index.html").read_text(encoding="utf-8-sig")
    assert '.person-state.enabled' in html
    assert '.person-state.disabled' in html
    assert "person-state ${enabled?'enabled':'disabled'}" in html
    assert 'Участник активен' in html
    assert 'Участник отключён' in html
    assert 'person-card ${enabled?' in html
