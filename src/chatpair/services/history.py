"""Read-only transcript and unified activity history."""
import sqlite3
from chatpair.models.history import HistoryPage
from chatpair.repositories.history import HistoryRepository

class HistoryManager:
    def __init__(self, connection: sqlite3.Connection):
        self.repository=HistoryRepository(connection)
    def transcript(self, project_id: str, run_id: str, *, cursor=None, limit=100) -> HistoryPage:
        return self.repository.list_transcript(project_id,run_id,cursor=cursor,limit=limit)
    def activity(self, project_id: str, *, run_id=None, cursor=None, limit=100) -> HistoryPage:
        return self.repository.list_activity(project_id,run_id=run_id,cursor=cursor,limit=limit)
