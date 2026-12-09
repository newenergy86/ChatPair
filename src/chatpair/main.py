"""FastAPI application factory."""

from contextlib import asynccontextmanager
import hmac
import logging

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from chatpair.config import Settings
from chatpair.logging_config import configure_logging
from chatpair.service import create_project, get_project, initialize_database

logger = logging.getLogger(__name__)


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=4000)


class ProjectResponse(BaseModel):
    id: str
    name: str
    description: str
    created_at: str
    updated_at: str


def create_app(settings: Settings | None = None) -> FastAPI:
    app_settings = settings or Settings.from_env()
    configure_logging(app_settings.log_level)

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        initialize_database(app_settings.database_path)
        logger.info("ChatPair Core initialized")
        yield

    app = FastAPI(title="ChatPair Core", version="0.1.0", lifespan=lifespan)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/projects", response_model=ProjectResponse, status_code=201)
    def post_project(
        payload: ProjectCreate, authorization: str | None = Header(default=None)
    ) -> ProjectResponse:
        if not app_settings.api_token:
            raise HTTPException(status_code=503, detail="CHATPAIR_API_TOKEN is not configured")
        supplied_token = authorization.removeprefix("Bearer ") if authorization else ""
        if not hmac.compare_digest(supplied_token, app_settings.api_token):
            raise HTTPException(status_code=401, detail="Invalid or missing bearer token")
        try:
            project = create_project(
                app_settings.database_path, payload.name, payload.description
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return ProjectResponse(
            id=project.id,
            name=project.name,
            description=project.description,
            created_at=project.created_at,
            updated_at=project.updated_at,
        )

    @app.get("/projects/{project_id}", response_model=ProjectResponse)
    def read_project(project_id: str) -> ProjectResponse:
        project = get_project(app_settings.database_path, project_id)
        if project is None:
            raise HTTPException(status_code=404, detail="Project not found")
        return ProjectResponse(
            id=project.id,
            name=project.name,
            description=project.description,
            created_at=project.created_at,
            updated_at=project.updated_at,
        )

    return app


app = create_app()
