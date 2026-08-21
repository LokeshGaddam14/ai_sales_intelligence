from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import os

try:
    from backend.api.routes import router
    from backend.core.database import init_db
except ModuleNotFoundError:
    from api.routes import router
    from core.database import init_db

init_db()

app = FastAPI(
    title="AI Sales Intelligence Agent",
    description="Multi-agent GTM engine with lead scoring, deep research, 3-email sequences, Instantly outbound, and MCP tools.",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"]
)

app.include_router(router)


@app.get("/")
def root():
    return {
        "message": "AI Sales Intelligence Agent v2.0 running",
        "docs": "/docs",
        "health": "/health"
    }
