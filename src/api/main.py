from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from .routers import chat, sessions, suggestions, metrics, vitals, health
from dotenv import load_dotenv

load_dotenv()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    # Startup: Auto-seed data if it doesn't exist
    print("Starting up...")
    try:
        import sys
        from pathlib import Path
        # Add project root to path for seed script import
        project_root = Path(__file__).parent.parent.parent
        if str(project_root) not in sys.path:
            sys.path.insert(0, str(project_root))
        
        from src.db.indexes import create_indexes
        from src.db.client import sessions_collection
        from scripts.seed import seed_data
        
        print("Creating database indexes...")
        await create_indexes()
        
        # Check if sample data exists, if not, seed it
        existing_session = await sessions_collection.find_one({"sessionId": "s1"})
        if not existing_session:
            print("No sample data found. Auto-seeding database...")
            await seed_data(force=False)
            print("Auto-seed complete!")
        else:
            print("Sample data already exists. Skipping auto-seed.")
    except Exception as e:
        print(f"Warning: Could not auto-seed data: {e}")
        print("You can manually seed data by running: python scripts/seed.py")
    
    yield
    
    # Shutdown (if needed)
    print("Shutting down...")


app = FastAPI(
    title="AI Orchestration Backend",
    description="Multi-agent AI orchestration backend with streaming, context-aware memory, and tool calling",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include all routers
app.include_router(chat.router)
app.include_router(sessions.router)
app.include_router(suggestions.router)
app.include_router(metrics.router)
app.include_router(vitals.router)
app.include_router(health.router)


@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "name": "AI Orchestration Backend",
        "version": "1.0.0",
        "endpoints": {
            "chat": "/v1/chat/stream",
            "sessions": "/v1/sessions",
            "suggestions": "/v1/suggestions",
            "metrics": "/v1/metrics",
            "vitals": "/v1/vitals",
            "health": "/v1/health",
        }
    }
