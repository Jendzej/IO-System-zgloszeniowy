import asyncio
import contextlib
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import text

from .config import get_settings
from .db import engine
from .routers import auth, meta, tickets
from .services.inbound import inbound_loop

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(inbound_loop()) if settings.inbound_enabled else None
    yield
    if task:
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await task


app = FastAPI(
    title="System zgłoszeń IT – API",
    description="API systemu zgłoszeń IT (helpdesk wewnętrzny).",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
)

app.include_router(auth.router)
app.include_router(tickets.router)
app.include_router(meta.router)


@app.get("/api/public-config", tags=["System"])
def public_config():
    return {"mailpit_url": settings.mailpit_public_url, "helpdesk_email": settings.helpdesk_email}


@app.get("/api/health", tags=["System"])
def health():
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return {"status": "ok"}
