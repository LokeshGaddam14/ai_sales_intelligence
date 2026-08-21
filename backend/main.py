from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import os

try:
    from backend.api.routes import router
    from backend.core.database import init_db
except ModuleNotFoundError:
    from api.routes import router
    from core.database import init_db

# Initialize database schema
init_db()

app = FastAPI(
    title="AI Sales Intelligence Platform",
    description="Multi-agent GTM engine with 5-dimension lead scoring, deep research LangGraph, 3-email sequence generation with evals & guardrails, Smartlead outbound automation, and MCP tools.",
    version="2.0.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API router
app.include_router(router, prefix="/api")
# Also mount directly on root for convenience
app.include_router(router)


@app.get("/")
def root():
    return {
        "message": "AI Sales Intelligence Engine v2.0 is running",
        "docs_url": "/docs",
        "health_check": "/api/health"
    }


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=True)
