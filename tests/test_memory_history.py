import sqlite3

import pytest

from chatpair.db.connection import open_database
from chatpair.db.migrations import apply_migrations
from chatpair.repositories.messages import MessageRepository
from chatpair.repositories.participants import ParticipantRepository
from chatpair.repositories.projects import ProjectRepository
from chatpair.repositories.runs import RunRepository
from chatpair.services.audit import AuditLog
from chatpair.services.decisions import HumanDecisionQueue
from chatpair.services.history import HistoryManager
from chatpair.services.memory import ProjectMemoryService
from chatpair.services.state import StateManager
from chatpair.models.message import MessageType


def setup(tmp_path):
    connection=open_database(tmp_path/"memory-history.sqlite3"); apply_migrations(connection)
    project=ProjectRepository(connection).create("Memory and history")
    engineer=ParticipantRepository(connection).create(project.id,"engineer","Engineer","engineer")
    customer=ParticipantRepository(connection).create(project.id,"customer","Customer","customer")
    run=RunRepository(connection).create(project.id)
    state=StateManager(connection); state.transition(run.id,"INITIALIZING",reason="Initialize")
    state.transition(run.id,"RUNNING",reason="Start")
    return connection,project,engineer,customer,run


def add_message(connection,project,engineer,customer,run,*,content="Task details",key="m1",message_type=MessageType.TASK):
    return MessageRepository(connection).enqueue(project_id=project.id,run_id=run.id,
        conversation_id="conversation-1",sender_id=engineer.id,recipient_id=customer.id,
        message_type=message_type,content=content,correlation_id="corr-1",idempotency_key=key)


def propose(memory,project,engineer,*,key="project.goal",category="objective",content=None,source_type="manual",source_id=None,supersedes=None):
    return memory.propose(project_id=project.id,memory_key=key,category=category,
        content=content or {"text":"Build a reliable coordination core"},source_type=source_type,source_id=source_id,
        created_by_type="participant",created_by_id=engineer.id,supersedes_entry_id=supersedes)


def test_memory_proposal_is_not_automatically_approved(tmp_path):
    connection,project,engineer,customer,run=setup(tmp_path); memory=ProjectMemoryService(connection)
    entry=propose(memory,project,engineer)
    assert entry.status=="PROPOSED"
    assert memory.approved_context(project.id)==[]
    assert memory.list_entries(project.id,status="PROPOSED")==[entry]
    event=connection.execute("SELECT event_type,payload_json FROM events WHERE event_type='PROJECT_MEMORY_PROPOSED'").fetchone()
    assert event["event_type"]=="PROJECT_MEMORY_PROPOSED"
    assert entry.id in event["payload_json"]


def test_only_human_owner_can_approve_or_reject_memory(tmp_path):
    connection,project,engineer,customer,run=setup(tmp_path); memory=ProjectMemoryService(connection)
    entry=propose(memory,project,engineer)
    with pytest.raises(PermissionError,match="human owner"):
        memory.approve(entry_id=entry.id,approved_by_role="engineer")
    with pytest.raises(PermissionError,match="human owner"):
        memory.reject(entry_id=entry.id,rejected_by_role="customer",reason="No")
    assert memory.repo.get(entry.id).status=="PROPOSED"


def test_owner_approval_adds_memory_to_approved_context_and_audit(tmp_path):
    connection,project,engineer,customer,run=setup(tmp_path); memory=ProjectMemoryService(connection)
    entry=propose(memory,project,engineer)
    approved=memory.approve(entry_id=entry.id,approved_by_role="human_owner")
    assert approved.status=="APPROVED"
    assert approved.approved_by=="human_owner" and approved.approved_at
    assert memory.approved_context(project.id)==[approved]
    event=connection.execute("SELECT actor_type,actor_id,event_type FROM events WHERE event_type='PROJECT_MEMORY_APPROVED'").fetchone()
    assert tuple(event)==("human_owner","human_owner","PROJECT_MEMORY_APPROVED")


def test_memory_same_key_requires_explicit_supersession_and_preserves_old_entry(tmp_path):
    connection,project,engineer,customer,run=setup(tmp_path); memory=ProjectMemoryService(connection)
    first=memory.approve(entry_id=propose(memory,project,engineer).id,approved_by_role="human_owner")
    second=propose(memory,project,engineer,content={"text":"Updated objective"})
    with pytest.raises(ValueError,match="explicitly supersede"):
        memory.approve(entry_id=second.id,approved_by_role="human_owner")
    replacement=propose(memory,project,engineer,content={"text":"Updated objective"},supersedes=first.id)
    approved=memory.approve(entry_id=replacement.id,approved_by_role="human_owner")
    assert approved.status=="APPROVED"
    superseded=memory.repo.get(first.id)
    assert superseded.status=="SUPERSEDED"
    assert superseded.approved_by=="human_owner" and superseded.approved_at==first.approved_at
    assert memory.approved_context(project.id)==[approved]
    assert connection.execute("SELECT COUNT(*) FROM project_memory_entries WHERE project_id=?",(project.id,)).fetchone()[0]==3


def test_rejected_memory_is_retained_and_not_in_approved_context(tmp_path):
    connection,project,engineer,customer,run=setup(tmp_path); memory=ProjectMemoryService(connection)
    entry=propose(memory,project,engineer)
    rejected=memory.reject(entry_id=entry.id,rejected_by_role="human_owner",reason="Not supported by evidence")
    assert rejected.status=="REJECTED"
    assert memory.repo.get(entry.id) is not None
    assert memory.approved_context(project.id)==[]


def test_memory_source_must_exist_in_same_project(tmp_path):
    connection,project,engineer,customer,run=setup(tmp_path); memory=ProjectMemoryService(connection)
    other=ProjectRepository(connection).create("Other project")
    other_run=RunRepository(connection).create(other.id)
    other_engineer=ParticipantRepository(connection).create(other.id,"engineer","Engineer","engineer")
    foreign_message=add_message(connection,other,other_engineer,
        ParticipantRepository(connection).create(other.id,"customer","Customer","customer"),other_run)
    with pytest.raises(ValueError,match="does not exist in this project"):
        propose(memory,project,engineer,source_type="message",source_id=foreign_message.envelope.message_id)
    with pytest.raises(ValueError,match="does not exist in this project"):
        propose(memory,project,engineer,source_type="event",source_id="missing-event")


def test_memory_can_reference_message_and_add_multiple_sources(tmp_path):
    connection,project,engineer,customer,run=setup(tmp_path); memory=ProjectMemoryService(connection)
    message=add_message(connection,project,engineer,customer,run)
    entry=propose(memory,project,engineer,source_type="message",source_id=message.envelope.message_id)
    link=memory.link_source(entry_id=entry.id,source_type="message",source_id=message.envelope.message_id)
    assert link
    assert len(memory.repo.list_links(entry.id))==1
    assert memory.repo.list_links(entry.id)[0]["source_id"]==message.envelope.message_id


def test_memory_content_and_provenance_are_immutable(tmp_path):
    connection,project,engineer,customer,run=setup(tmp_path); memory=ProjectMemoryService(connection)
    entry=propose(memory,project,engineer)
    with pytest.raises(sqlite3.IntegrityError,match="immutable"):
        connection.execute("UPDATE project_memory_entries SET content_json='{}' WHERE id=?",(entry.id,))
    with pytest.raises(sqlite3.IntegrityError,match="invalid project memory status"):
        connection.execute("UPDATE project_memory_entries SET status='SUPERSEDED' WHERE id=?",(entry.id,))
    with pytest.raises(sqlite3.IntegrityError,match="retained"):
        connection.execute("DELETE FROM project_memory_entries WHERE id=?",(entry.id,))


def test_memory_audit_failure_rolls_back_proposal(tmp_path):
    connection,project,engineer,customer,run=setup(tmp_path); memory=ProjectMemoryService(connection)
    connection.execute("CREATE TRIGGER reject_memory_audit BEFORE INSERT ON events WHEN NEW.event_type='PROJECT_MEMORY_PROPOSED' BEGIN SELECT RAISE(ABORT,'audit unavailable'); END")
    connection.commit()
    with pytest.raises(sqlite3.IntegrityError,match="audit unavailable"):
        propose(memory,project,engineer)
    assert connection.execute("SELECT COUNT(*) FROM project_memory_entries").fetchone()[0]==0


def test_memory_approval_and_supersession_are_atomic(tmp_path):
    connection,project,engineer,customer,run=setup(tmp_path); memory=ProjectMemoryService(connection)
    first=memory.approve(entry_id=propose(memory,project,engineer).id,approved_by_role="human_owner")
    second=propose(memory,project,engineer,content={"text":"Replacement"},supersedes=first.id)
    connection.execute("CREATE TRIGGER reject_memory_approval BEFORE INSERT ON events WHEN NEW.event_type='PROJECT_MEMORY_APPROVED' BEGIN SELECT RAISE(ABORT,'audit unavailable'); END")
    connection.commit()
    with pytest.raises(sqlite3.IntegrityError,match="audit unavailable"):
        memory.approve(entry_id=second.id,approved_by_role="human_owner")
    assert memory.repo.get(first.id).status=="APPROVED"
    assert memory.repo.get(second.id).status=="PROPOSED"


def test_memory_and_approval_state_survive_database_reopen(tmp_path):
    path=tmp_path/"memory-history.sqlite3"; connection,project,engineer,customer,run=setup(tmp_path)
    memory=ProjectMemoryService(connection); entry=memory.approve(entry_id=propose(memory,project,engineer).id,approved_by_role="human_owner")
    connection.close(); reopened=open_database(path); apply_migrations(reopened)
    restored=ProjectMemoryService(reopened)
    assert restored.repo.get(entry.id).status=="APPROVED"
    assert restored.approved_context(project.id)[0].content==entry.content
    reopened.close()


def test_history_transcript_is_chronological_and_cursor_paginated(tmp_path):
    connection,project,engineer,customer,run=setup(tmp_path)
    first=add_message(connection,project,engineer,customer,run,content="First",key="first")
    second=add_message(connection,project,engineer,customer,run,content="Second",key="second",message_type=MessageType.QUESTION)
    history=HistoryManager(connection)
    page1=history.transcript(project.id,run.id,limit=1)
    assert [item.content for item in page1.items]==["First"]
    assert page1.next_cursor is not None
    page2=history.transcript(project.id,run.id,cursor=page1.next_cursor,limit=1)
    assert [item.content for item in page2.items]==["Second"]
    assert page2.next_cursor is None


def test_history_activity_combines_messages_events_and_decisions(tmp_path):
    connection,project,engineer,customer,run=setup(tmp_path)
    message=add_message(connection,project,engineer,customer,run)
    audit=AuditLog(connection); event=audit.record(project.id,"CUSTOM_AUDIT_EVENT",run_id=run.id,
        actor_type="human_owner",actor_id="human_owner",reason="Test event",payload={"ok":True})
    decision=HumanDecisionQueue(connection).submit(project_id=project.id,run_id=run.id,requester_id=engineer.id,
        action_key="requirements.confirm",scope_key="req-1",reason="Need owner confirmation",context={"item":"req-1"},idempotency_key="decision-1")
    page=HistoryManager(connection).activity(project.id,run_id=run.id,limit=100)
    kinds={item.kind for item in page.items}
    ids={item.id for item in page.items}
    assert {"message","event","decision"} <= kinds
    assert message.envelope.message_id in ids and event.id in ids and decision.id in ids
    assert page.items==sorted(page.items,key=lambda item:(item.created_at,item.id))


def test_history_is_project_scoped_and_rejects_foreign_run(tmp_path):
    connection,project,engineer,customer,run=setup(tmp_path)
    other=ProjectRepository(connection).create("Other")
    other_run=RunRepository(connection).create(other.id)
    history=HistoryManager(connection)
    with pytest.raises(ValueError,match="does not belong"):
        history.transcript(project.id,other_run.id)
    activity=history.activity(project.id)
    assert activity.items
    assert all(item.project_id==project.id for item in activity.items)
    assert all(item.run_id!=other_run.id for item in activity.items)


def test_audit_log_filters_and_cursor_pagination(tmp_path):
    connection,project,engineer,customer,run=setup(tmp_path); audit=AuditLog(connection)
    for i in range(3):
        audit.record(project.id,"TRACE",run_id=run.id,actor_type="participant",actor_id=engineer.id,
                     correlation_id=f"corr-{i}",payload={"index":i})
    first=audit.list_events(project.id,run_id=run.id,event_type="TRACE",limit=2)
    assert len(first.events)==2 and first.next_cursor is not None
    second=audit.list_events(project.id,run_id=run.id,event_type="TRACE",cursor=first.next_cursor,limit=2)
    assert len(second.events)==1 and second.next_cursor is None
    filtered=audit.list_events(project.id,actor_id=engineer.id,correlation_id="corr-1")
    assert len(filtered.events)==1 and filtered.events[0].payload=={"index":1}


def test_audit_events_are_append_only_and_audit_pages_are_bounded(tmp_path):
    connection,project,engineer,customer,run=setup(tmp_path); audit=AuditLog(connection)
    event=audit.record(project.id,"IMMUTABLE",payload={"v":1})
    with pytest.raises(sqlite3.IntegrityError,match="append-only"):
        connection.execute("UPDATE events SET reason='changed' WHERE id=?",(event.id,))
    with pytest.raises(ValueError,match="between 1 and 500"):
        audit.list_events(project.id,limit=501)


def test_message_envelopes_are_immutable_but_queue_state_can_change(tmp_path):
    connection,project,engineer,customer,run=setup(tmp_path)
    message=add_message(connection,project,engineer,customer,run)
    with pytest.raises(sqlite3.IntegrityError,match="immutable"):
        connection.execute("UPDATE messages SET content='tampered' WHERE id=?",(message.envelope.message_id,))
    with pytest.raises(sqlite3.IntegrityError,match="retained"):
        connection.execute("DELETE FROM messages WHERE id=?",(message.envelope.message_id,))
    connection.execute("UPDATE message_queue SET state='DELIVERED' WHERE message_id=?",(message.envelope.message_id,))
    assert MessageRepository(connection).get(message.envelope.message_id).queue_state.value=="DELIVERED"


def test_memory_links_cannot_cross_project_boundaries(tmp_path):
    connection,project,engineer,customer,run=setup(tmp_path); memory=ProjectMemoryService(connection)
    entry=propose(memory,project,engineer)
    other=ProjectRepository(connection).create("Other")
    with pytest.raises(sqlite3.IntegrityError):
        connection.execute("INSERT INTO project_memory_links(id,project_id,entry_id,source_type,source_id,created_at) VALUES('bad',? ,?,'manual',NULL,'2026-01-01T00:00:00Z')",(other.id,entry.id))


def test_memory_can_use_decision_and_audit_event_as_sources(tmp_path):
    connection,project,engineer,customer,run=setup(tmp_path); memory=ProjectMemoryService(connection)
    event=AuditLog(connection).record(project.id,"SOURCE_EVENT",run_id=run.id,payload={"evidence":"trace"})
    decision=HumanDecisionQueue(connection).submit(project_id=project.id,run_id=run.id,requester_id=engineer.id,
        action_key="requirements.confirm",scope_key="req-2",reason="Confirm requirement",context={},idempotency_key="source-decision")
    from_event=propose(memory,project,engineer,key="event.fact",source_type="event",source_id=event.id)
    from_decision=propose(memory,project,engineer,key="decision.fact",source_type="decision",source_id=decision.id)
    assert from_event.source_id==event.id
    assert from_decision.source_id==decision.id


def test_memory_replacement_rejects_stale_supersession_reference(tmp_path):
    connection,project,engineer,customer,run=setup(tmp_path); memory=ProjectMemoryService(connection)
    first=memory.approve(entry_id=propose(memory,project,engineer).id,approved_by_role="human_owner")
    replacement=propose(memory,project,engineer,content={"text":"v2"},supersedes=first.id)
    second=memory.approve(entry_id=replacement.id,approved_by_role="human_owner")
    with pytest.raises(ValueError,match="must be an approved entry"):
        propose(memory,project,engineer,content={"text":"v3"},supersedes=first.id)
    assert memory.repo.get(second.id).status=="APPROVED"
    assert memory.repo.get(first.id).status=="SUPERSEDED"
