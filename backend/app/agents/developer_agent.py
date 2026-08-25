"""
Developer Agent — hybrid template + LLM generation.

Approach:
  1. TEMPLATES  for static boilerplate files that never change
     (requirements.txt, config.py, database.py, __init__.py, run.py).
     These are guaranteed correct.
  2. LLM CALLS  for entity-specific domain code only:
     - One call per entity → model + schema + service + routes (all 4)
       These are small (~250 lines) and reliably fit in 4096 tokens.
     - One call for main.py → needs to know all entities.

This completely sidesteps the 8B model's tendency to ignore file-specific
instructions and generate service files for every prompt.
"""

from __future__ import annotations

import json
import re
import time
from textwrap import dedent
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from app.agents.base_agent import BaseAgent
from app.utils.logger import get_logger

logger = get_logger(__name__)

# ── System prompt (short — saves tokens for code) ────────────────────────────

_SYSTEM = """\
You are an expert Python backend engineer.
Write complete, production-ready Python code.
Every function MUST be fully implemented. No stubs, no TODO, no pass, no ellipsis.

Use this exact output format — one block per file:

### File: path/to/file.py
```python
# full implementation
```

### File: another/file.py
```python
# full implementation
```

Start immediately with the first ### File: header. No text before or after.
"""


# ── Entity extraction ─────────────────────────────────────────────────────────

def _file_entry(path: str, content: str, lang: str = "python") -> dict:
    """Build a file dict for the generated_files list."""
    return {
        "file_path":    path,
        "description":  f"Generated {lang} file",
        "language":     lang,
        "dependencies": [],
        "content":      content,
    }


def _extract_entities(arch: str, reqs: str, max_entities: int = 3) -> list[str]:
    """Pull domain entity names from architecture / requirements text."""
    text = arch + " " + reqs
    explicit = re.findall(
        r'(?:Model|Entity|Table|Resource|Class)s?\s*[:\-]\s*`?([A-Za-z][A-Za-z0-9_]+)`?',
        text, re.IGNORECASE,
    )
    entities = [e.capitalize() for e in explicit if 2 < len(e) < 30]

    candidates = [
        "User", "Task", "Project", "Item", "Product", "Order", "Category",
        "Post", "Comment", "Article", "Note", "Event", "Ticket",
        "Todo", "Team", "Member", "Role", "Profile", "Customer",
        "Invoice", "Message", "Notification", "Tag", "Label",
    ]
    lower = text.lower()
    for c in candidates:
        if c.lower() in lower and c not in entities:
            entities.append(c)

    seen: list[str] = []
    for e in entities:
        if e not in seen:
            seen.append(e)
        if len(seen) >= max_entities:
            break
    return seen or ["Item"]


# ── Static file templates ─────────────────────────────────────────────────────

def _make_requirements() -> str:
    return dedent("""\
        fastapi==0.111.0
        uvicorn[standard]==0.29.0
        sqlalchemy==2.0.30
        aiosqlite==0.20.0
        alembic==1.13.1
        pydantic>=2.7.0
        pydantic-settings==2.2.1
        python-dotenv==1.0.1
        httpx==0.27.0
        pytest==8.2.2
        pytest-asyncio==0.23.7
        anyio==4.4.0
    """).strip()


def _make_env_example(project: str) -> str:
    return dedent(f"""\
        # {project} — environment configuration
        DATABASE_URL=sqlite+aiosqlite:///./app.db
        SECRET_KEY=change-me-in-production
        DEBUG=false
        APP_ENV=development
        HOST=0.0.0.0
        PORT=8000
    """).strip()


def _make_config() -> str:
    return dedent("""\
        \"\"\"Application configuration via pydantic-settings.\"\"\"
        from __future__ import annotations

        import secrets
        from functools import lru_cache

        from pydantic_settings import BaseSettings, SettingsConfigDict


        class Settings(BaseSettings):
            model_config = SettingsConfigDict(
                env_file=".env",
                env_file_encoding="utf-8",
                case_sensitive=True,
                extra="ignore",
            )

            DATABASE_URL: str = "sqlite+aiosqlite:///./app.db"
            SECRET_KEY: str = secrets.token_hex(32)
            DEBUG: bool = False
            APP_ENV: str = "development"
            HOST: str = "0.0.0.0"
            PORT: int = 8000


        @lru_cache(maxsize=1)
        def get_settings() -> Settings:
            return Settings()


        settings = get_settings()
    """).strip()


def _make_database() -> str:
    return dedent("""\
        \"\"\"Async SQLAlchemy database setup.\"\"\"
        from __future__ import annotations

        from collections.abc import AsyncGenerator

        from sqlalchemy.ext.asyncio import (
            AsyncSession,
            async_sessionmaker,
            create_async_engine,
        )
        from sqlalchemy.orm import DeclarativeBase

        from app.config import settings

        engine = create_async_engine(
            settings.DATABASE_URL,
            echo=settings.DEBUG,
            future=True,
        )

        AsyncSessionLocal = async_sessionmaker(
            engine,
            class_=AsyncSession,
            expire_on_commit=False,
        )


        class Base(DeclarativeBase):
            pass


        async def get_db() -> AsyncGenerator[AsyncSession, None]:
            \"\"\"FastAPI dependency that yields a database session.\"\"\"
            async with AsyncSessionLocal() as session:
                try:
                    yield session
                    await session.commit()
                except Exception:
                    await session.rollback()
                    raise


        async def init_db() -> None:
            \"\"\"Create all tables on startup.\"\"\"
            # Import all models so SQLAlchemy metadata includes them
            import app.models  # noqa: F401
            async with engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)
    """).strip()


def _make_app_init() -> str:
    return '"""Application package."""'


def _make_models_init(entities: list[str]) -> str:
    lines = ['"""Import all models so SQLAlchemy metadata includes them."""']
    for e in entities:
        lines.append(f"from app.models.{e.lower()} import {e}  # noqa: F401")
    lines.append("")
    lines.append(f"__all__ = {[e for e in entities]}")
    return "\n".join(lines)


def _make_schemas_init(entities: list[str]) -> str:
    lines = ['"""Export all schemas."""']
    for e in entities:
        lines.append(
            f"from app.schemas.{e.lower()} import "
            f"{e}Base, {e}Create, {e}Update, {e}Response  # noqa: F401"
        )
    return "\n".join(lines)


def _make_services_init(entities: list[str]) -> str:
    lines = ['"""Export all services."""']
    for e in entities:
        lines.append(f"from app.services.{e.lower()}_service import {e}Service  # noqa: F401")
    return "\n".join(lines)


def _make_routes_init() -> str:
    return '"""Routes package."""'


def _make_run() -> str:
    return dedent("""\
        \"\"\"Application entry point.\"\"\"
        import uvicorn
        from app.config import settings

        if __name__ == "__main__":
            uvicorn.run(
                "app.main:app",
                host=settings.HOST,
                port=settings.PORT,
                reload=settings.DEBUG,
            )
    """).strip()


def _make_readme_quickstart(project: str, entities: list[str]) -> str:
    entity = entities[0].lower()
    return dedent(f"""\
        # {project} — Quick Start

        ## Requirements
        Python 3.11+

        ## Setup
        ```bash
        pip install -r requirements.txt
        cp .env.example .env
        python run.py
        ```

        ## API Endpoints

        Base URL: `http://localhost:8000/api/v1`

        | Method | Path | Description |
        |--------|------|-------------|
        | POST   | `/{entity}s/` | Create |
        | GET    | `/{entity}s/` | List all |
        | GET    | `/{entity}s/{{id}}` | Get by ID |
        | PUT    | `/{entity}s/{{id}}` | Update |
        | DELETE | `/{entity}s/{{id}}` | Delete |

        ## Interactive Docs
        Open `http://localhost:8000/docs`
    """).strip()


# ── LLM prompts ───────────────────────────────────────────────────────────────

def _entity_prompt(project: str, entity: str, reqs: str, arch: str) -> str:
    """One prompt → 4 files: model, schema, service, routes for one entity."""
    el = entity.lower()
    return (
        f"Project: {project}\n"
        f"Entity to implement: {entity}\n\n"
        f"Requirements (excerpt):\n{reqs[:600]}\n\n"
        f"Architecture (excerpt):\n{arch[:600]}\n\n"
        f"Generate exactly these 4 files for the {entity} entity:\n\n"
        f"1. app/models/{el}.py\n"
        f"   - SQLAlchemy ORM model using Mapped[] / mapped_column() syntax\n"
        f"   - Import Base from app.database\n"
        f"   - id: Mapped[int] primary key, created_at, updated_at as Mapped[datetime]\n"
        f"   - All relevant domain fields for {entity} in a {project} application\n\n"
        f"2. app/schemas/{el}.py\n"
        f"   - Pydantic v2 schemas\n"
        f"   - {entity}Base, {entity}Create, {entity}Update (all Optional fields), {entity}Response\n"
        f"   - {entity}Response has: model_config = ConfigDict(from_attributes=True)\n\n"
        f"3. app/services/{el}_service.py\n"
        f"   - Async service class {entity}Service\n"
        f"   - Methods: create, get_all, get_by_id, update, delete — all async\n"
        f"   - Use: await db.execute(select(...)), .scalars().first(), await db.commit()\n"
        f"   - Import AsyncSession from sqlalchemy.ext.asyncio\n"
        f"   - Raise HTTPException(404) when not found\n\n"
        f"4. app/routes/{el}_routes.py\n"
        f"   - FastAPI APIRouter\n"
        f"   - POST / (201), GET / (200), GET /{{id}} (200), PUT /{{id}} (200), DELETE /{{id}} (204)\n"
        f"   - db: AsyncSession = Depends(get_db) from app.database\n"
        f"   - Call {entity}Service methods\n\n"
        f"Output all 4 files now using ### File: headers."
    )


def _main_prompt(project: str, entities: list[str]) -> str:
    router_imports = "\n".join(
        f"from app.routes.{e.lower()}_routes import router as {e.lower()}_router"
        for e in entities
    )
    include_routers = "\n".join(
        f'    app.include_router({e.lower()}_router, prefix="/api/v1/{e.lower()}s", tags=["{e}s"])'
        for e in entities
    )
    return (
        f"Project: {project}\n"
        f"Entities: {', '.join(entities)}\n\n"
        f"Generate ONLY the file: app/main.py\n\n"
        f"Complete FastAPI application:\n"
        f"- Import FastAPI, CORSMiddleware\n"
        f"- from contextlib import asynccontextmanager\n"
        f"- from app.database import init_db\n"
        f"- {router_imports}\n"
        f"- @asynccontextmanager lifespan that calls: await init_db()\n"
        f"- app = FastAPI(title='{project}', lifespan=lifespan)\n"
        f"- CORSMiddleware(allow_origins=['*'], allow_methods=['*'], allow_headers=['*'])\n"
        f"- Include routers:\n{include_routers}\n"
        f"- GET /health returns {{\"status\": \"ok\"}}\n"
    )


# ── Agent ─────────────────────────────────────────────────────────────────────

class DeveloperAgent(BaseAgent):
    """Developer Agent — template infrastructure + LLM entity files."""

    def __init__(self, llm: Any, enable_multi_pass: bool = True) -> None:
        super().__init__(llm=llm, agent_name="DeveloperAgent", temperature=0.1)

    def run(self, state: dict[str, Any]) -> dict[str, Any]:
        start   = time.perf_counter()
        project = state.get("project_name", "Project")
        arch    = state.get("architecture_document", "")
        reqs    = state.get("requirements_document", "")
        rev     = state.get("revision_iteration", 0)
        bug_ctx = state.get("developer_revision_context", "")

        logger.info("DeveloperAgent project=%s revision=%d", project, rev)

        # Always start from existing files so revisions never wipe out
        # a good initial generation.  existing_files is [] on first run.
        existing_files: list[dict] = list(state.get("generated_files") or [])

        if rev > 0 and existing_files:
            # REVISION MODE — fix specific bugs on top of the full existing set.
            # We do NOT call _revision_files() with LLM alone because the 8B
            # model just re-generates services. Instead:
            #   1. Keep all existing files (guaranteed correct from initial run)
            #   2. Run the full generation again to pick up any improvements
            #   3. Merge: new files override old ones by path
            logger.info(
                "Revision %d: merging fixes on top of %d existing files",
                rev, len(existing_files),
            )
            try:
                new_files = self._generate_all(project, reqs, arch)
            except Exception as exc:
                logger.warning("Revision generation failed: %s — keeping existing files", exc)
                new_files = []

            # Build merged set: existing first, then new (new overrides by path)
            all_files = existing_files + new_files
        else:
            all_files = self._generate_all(project, reqs, arch)

        # Deduplicate by path — last write wins
        seen: dict[str, dict] = {}
        for f in all_files:
            path = f.get("file_path", "").strip()
            if path and len(f.get("content", "").strip()) > 4:
                seen[path] = f
        all_files = list(seen.values())

        elapsed = round(time.perf_counter() - start, 2)
        logger.info("DeveloperAgent done — %d files in %.1fs", len(all_files), elapsed)

        code_doc = json.dumps({
            "agent":                 "DeveloperAgent",
            "project_name":          project,
            "total_files_generated": len(all_files),
            "elapsed_seconds":       elapsed,
            "files":                 all_files,
        }, indent=2)

        updated = dict(state)
        updated["generated_code_document"]        = code_doc
        updated["generated_files"]                = all_files
        updated["generated_file_paths"]           = [f.get("file_path", "") for f in all_files]
        updated["developer_implementation_notes"] = []
        updated["developer_missing_info"]         = []
        updated["developer_elapsed_seconds"]      = elapsed

        completed = list(updated.get("completed_agents", []))
        if "developer" not in completed:
            completed.append("developer")
        updated["completed_agents"]     = completed
        updated["current_agent"]        = "developer"
        updated["last_completed_agent"] = "developer"
        return updated

    # ── Generation ────────────────────────────────────────────────────────────

    def _generate_all(self, project: str, reqs: str, arch: str) -> list[dict]:
        entities = _extract_entities(arch, reqs)
        logger.info("Entities detected: %s", entities)

        all_files: list[dict] = []

        # ── 1. Entity files: stubs FIRST, then LLM output on top.
        #    Since dedup is last-wins, LLM output overrides stubs for matching
        #    paths, while stubs guarantee coverage for any paths LLM misses.
        for entity in entities:
            logger.info("LLM generating entity: %s (stubs loaded, LLM will override)", entity)
            # Always add stubs first as guaranteed fallback
            all_files.extend(self._fallback_entity_stubs(project, entity))
            # Then try LLM (its output for matching paths wins via dedup)
            prompt = _entity_prompt(project, entity, reqs, arch)
            try:
                llm_files = self._call_llm(prompt)
                logger.info("  -> LLM returned %d file(s) for entity %s", len(llm_files), entity)
                all_files.extend(llm_files)  # LLM output added after stubs → overrides stubs
            except Exception as exc:
                logger.warning("  -> LLM failed for %s: %s — stubs remain", entity, exc)

        # ── 2. LLM: main.py
        logger.info("LLM generating main.py")
        try:
            files = self._call_llm(_main_prompt(project, entities))
            main_files = [f for f in files if "main" in f.get("file_path", "")]
            if main_files:
                all_files.extend(main_files)
                logger.info("  -> main.py from LLM")
            else:
                logger.warning("  -> LLM returned no main.py — using template")
                all_files.append(_file_entry("app/main.py", _make_main_template(project, entities), "python"))
        except Exception as exc:
            logger.warning("  -> main.py LLM failed: %s — using template", exc)
            all_files.append(_file_entry("app/main.py", _make_main_template(project, entities), "python"))

        # ── 3. Static templates LAST — they always override LLM output (last wins)
        #    This guarantees requirements.txt, config.py, database.py etc. are always
        #    the known-good versions even if the LLM happened to generate a bad one.
        static = [
            ("requirements.txt",        _make_requirements(),             "text"),
            (".env.example",            _make_env_example(project),       "text"),
            ("app/__init__.py",         _make_app_init(),                  "python"),
            ("app/config.py",           _make_config(),                    "python"),
            ("app/database.py",         _make_database(),                  "python"),
            ("app/models/__init__.py",  _make_models_init(entities),      "python"),
            ("app/schemas/__init__.py", _make_schemas_init(entities),     "python"),
            ("app/services/__init__.py",_make_services_init(entities),    "python"),
            ("app/routes/__init__.py",  _make_routes_init(),               "python"),
            ("run.py",                  _make_run(),                       "python"),
            ("README_QUICKSTART.md",    _make_readme_quickstart(project, entities), "markdown"),
        ]
        for path, content, lang in static:
            all_files.append(_file_entry(path, content, lang))
        logger.info("Added %d static template files (will override any LLM duplicates)", len(static))

        return all_files

    def _revision_files(
        self, project: str, bug_ctx: str, arch: str, reqs: str
    ) -> list[dict]:
        entities = _extract_entities(arch, reqs)
        prompt = (
            f"Project: {project}\nEntities: {', '.join(entities)}\n\n"
            f"BUGS TO FIX:\n{bug_ctx[:1200]}\n\n"
            "Generate complete corrected files. No stubs, no TODO."
        )
        try:
            return self._call_llm(prompt)
        except Exception as exc:
            logger.warning("Revision LLM failed: %s", exc)
            return []

    def _call_llm(self, human: str) -> list[dict]:
        raw = self._safe_invoke([
            SystemMessage(content=_SYSTEM),
            HumanMessage(content=human),
        ])
        return _parse_markdown_files(raw)

    def _fallback_entity_stubs(self, project: str, entity: str) -> list[dict]:
        """Minimal correct stubs when LLM fails for an entity."""
        el = entity.lower()
        results = []

        model_content = dedent(f"""\
            \"\"\"SQLAlchemy ORM model for {entity}.\"\"\"
            from __future__ import annotations
            from datetime import datetime
            from sqlalchemy import func
            from sqlalchemy.orm import Mapped, mapped_column
            from app.database import Base


            class {entity}(Base):
                __tablename__ = "{el}s"

                id:         Mapped[int]      = mapped_column(primary_key=True, autoincrement=True)
                name:       Mapped[str]      = mapped_column(nullable=False)
                created_at: Mapped[datetime] = mapped_column(server_default=func.now())
                updated_at: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())

                def __repr__(self) -> str:
                    return f"<{entity} id={{self.id}} name={{self.name!r}}>"
        """).strip()

        schema_content = dedent(f"""\
            \"\"\"Pydantic v2 schemas for {entity}.\"\"\"
            from datetime import datetime
            from typing import Optional
            from pydantic import BaseModel, ConfigDict


            class {entity}Base(BaseModel):
                name: str


            class {entity}Create({entity}Base):
                pass


            class {entity}Update(BaseModel):
                name: Optional[str] = None


            class {entity}Response({entity}Base):
                id: int
                created_at: datetime
                updated_at: datetime
                model_config = ConfigDict(from_attributes=True)
        """).strip()

        service_content = dedent(f"""\
            \"\"\"Async CRUD service for {entity}.\"\"\"
            from fastapi import HTTPException
            from sqlalchemy import select
            from sqlalchemy.ext.asyncio import AsyncSession
            from app.models.{el} import {entity}
            from app.schemas.{el} import {entity}Create, {entity}Update


            class {entity}Service:

                @staticmethod
                async def create(db: AsyncSession, data: {entity}Create) -> {entity}:
                    obj = {entity}(**data.model_dump())
                    db.add(obj)
                    await db.commit()
                    await db.refresh(obj)
                    return obj

                @staticmethod
                async def get_all(db: AsyncSession, skip: int = 0, limit: int = 100) -> list[{entity}]:
                    result = await db.execute(select({entity}).offset(skip).limit(limit))
                    return list(result.scalars().all())

                @staticmethod
                async def get_by_id(db: AsyncSession, id: int) -> {entity}:
                    result = await db.execute(select({entity}).where({entity}.id == id))
                    obj = result.scalars().first()
                    if obj is None:
                        raise HTTPException(status_code=404, detail="{entity} not found")
                    return obj

                @staticmethod
                async def update(db: AsyncSession, id: int, data: {entity}Update) -> {entity}:
                    result = await db.execute(select({entity}).where({entity}.id == id))
                    obj = result.scalars().first()
                    if obj is None:
                        raise HTTPException(status_code=404, detail="{entity} not found")
                    for k, v in data.model_dump(exclude_unset=True).items():
                        setattr(obj, k, v)
                    await db.commit()
                    await db.refresh(obj)
                    return obj

                @staticmethod
                async def delete(db: AsyncSession, id: int) -> bool:
                    result = await db.execute(select({entity}).where({entity}.id == id))
                    obj = result.scalars().first()
                    if obj is None:
                        raise HTTPException(status_code=404, detail="{entity} not found")
                    await db.delete(obj)
                    await db.commit()
                    return True
        """).strip()

        routes_content = dedent(f"""\
            \"\"\"FastAPI routes for {entity}.\"\"\"
            from fastapi import APIRouter, Depends, status
            from sqlalchemy.ext.asyncio import AsyncSession
            from app.database import get_db
            from app.schemas.{el} import {entity}Create, {entity}Update, {entity}Response
            from app.services.{el}_service import {entity}Service

            router = APIRouter()


            @router.post("/", response_model={entity}Response, status_code=status.HTTP_201_CREATED)
            async def create_{el}(data: {entity}Create, db: AsyncSession = Depends(get_db)):
                return await {entity}Service.create(db, data)


            @router.get("/", response_model=list[{entity}Response])
            async def list_{el}s(skip: int = 0, limit: int = 100, db: AsyncSession = Depends(get_db)):
                return await {entity}Service.get_all(db, skip=skip, limit=limit)


            @router.get("/{{id}}", response_model={entity}Response)
            async def get_{el}(id: int, db: AsyncSession = Depends(get_db)):
                return await {entity}Service.get_by_id(db, id)


            @router.put("/{{id}}", response_model={entity}Response)
            async def update_{el}(id: int, data: {entity}Update, db: AsyncSession = Depends(get_db)):
                return await {entity}Service.update(db, id, data)


            @router.delete("/{{id}}", status_code=status.HTTP_204_NO_CONTENT)
            async def delete_{el}(id: int, db: AsyncSession = Depends(get_db)):
                await {entity}Service.delete(db, id)
        """).strip()

        for path, content, lang in [
            (f"app/models/{el}.py",          model_content,   "python"),
            (f"app/schemas/{el}.py",          schema_content,  "python"),
            (f"app/services/{el}_service.py", service_content, "python"),
            (f"app/routes/{el}_routes.py",    routes_content,  "python"),
        ]:
            results.append({
                "file_path":    path,
                "description":  f"Generated {lang} file",
                "language":     lang,
                "dependencies": [],
                "content":      content,
            })
        return results


# ── Main.py template (always correct fallback) ────────────────────────────────

def _make_main_template(project: str, entities: list[str]) -> str:
    router_imports = "\n".join(
        f"from app.routes.{e.lower()}_routes import router as {e.lower()}_router"
        for e in entities
    )
    include_routers = "\n".join(
        f'    app.include_router({e.lower()}_router, prefix="/api/v1/{e.lower()}s", tags=["{e}s"])'
        for e in entities
    )
    return dedent(f"""\
        \"\"\"FastAPI application for {project}.\"\"\"
        from contextlib import asynccontextmanager
        from fastapi import FastAPI
        from fastapi.middleware.cors import CORSMiddleware
        from app.database import init_db
        {router_imports}


        @asynccontextmanager
        async def lifespan(app: FastAPI):
            await init_db()
            yield


        app = FastAPI(title="{project}", lifespan=lifespan)

        app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

        {include_routers}


        @app.get("/health", tags=["Health"])
        async def health_check():
            return {{"status": "ok", "project": "{project}"}}
    """).strip()


# ── Parsing ───────────────────────────────────────────────────────────────────

def _parse_markdown_files(raw: str) -> list[dict]:
    """Extract ### File: ... ``` ... ``` blocks."""
    files: list[dict] = []

    pattern = re.compile(
        r'###\s+[Ff]ile:\s*([^\n`]+)\n'
        r'```(?:\w+)?\n'
        r'([\s\S]*?)'
        r'```',
        re.MULTILINE,
    )

    for m in pattern.finditer(raw):
        path    = m.group(1).strip().strip('`').strip()
        content = m.group(2).strip()
        if not path or len(content) < 5:
            continue
        ext = path.rsplit(".", 1)[-1].lower() if "." in path else ""
        lang_map = {
            "py": "python", "js": "javascript", "ts": "typescript",
            "md": "markdown", "txt": "text", "yaml": "yaml", "yml": "yaml",
            "json": "json", "sh": "bash", "toml": "toml", "ini": "ini",
            "cfg": "ini", "env": "text",
        }
        files.append({
            "file_path":    path,
            "description":  f"Generated {lang_map.get(ext, 'text')} file",
            "language":     lang_map.get(ext, "text"),
            "dependencies": [],
            "content":      content,
        })

    # Fallback: plain ``` blocks
    if not files:
        plain = re.compile(r'```(?:python)?\n([\s\S]+?)```', re.MULTILINE)
        for i, m in enumerate(plain.finditer(raw)):
            content = m.group(1).strip()
            if len(content) < 20:
                continue
            if "FastAPI()" in content:              name = "app/main.py"
            elif "declarative_base" in content \
              or "DeclarativeBase" in content \
              or "mapped_column" in content:        name = f"app/models/model_{i}.py"
            elif "BaseModel" in content \
              and "class" in content:               name = f"app/schemas/schema_{i}.py"
            elif "AsyncSession" in content \
              and "select" in content:              name = f"app/services/service_{i}.py"
            elif "APIRouter" in content:            name = f"app/routes/route_{i}.py"
            elif "create_async_engine" in content:  name = "app/database.py"
            elif "uvicorn.run" in content:          name = "run.py"
            else:                                   name = f"app/module_{i}.py"
            files.append({
                "file_path":    name,
                "description":  f"Code block {i + 1}",
                "language":     "python",
                "dependencies": [],
                "content":      content,
            })

    return files