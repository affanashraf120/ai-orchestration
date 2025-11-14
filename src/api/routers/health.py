from fastapi import APIRouter
from ...db.client import mongo_client


router = APIRouter(prefix="/v1/health")


@router.get("")
async def health():
    """Health check endpoint."""
    try:
        await mongo_client.admin.command("ping")
        return {"status": "ok", "mongo": "connected"}
    except Exception as e:
        return {"status": "error", "mongo": "disconnected", "error": str(e)}

