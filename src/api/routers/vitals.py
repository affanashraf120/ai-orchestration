import time
from fastapi import APIRouter
from ...db.client import mongo_client
from ...llm.openrouter_client import _get_api_key, OpenRouterConfigError
from ..models import VitalsResponse


router = APIRouter(prefix="/v1/vitals")

_start_time = time.time()


@router.get("", response_model=VitalsResponse)
async def get_vitals():
    """Get system vitals and health status."""
    # Check MongoDB connection
    mongo_connected = False
    try:
        await mongo_client.admin.command("ping")
        mongo_connected = True
    except Exception:
        pass
    
    # Check OpenRouter configuration
    openrouter_configured = False
    try:
        _get_api_key()
        openrouter_configured = True
    except OpenRouterConfigError:
        pass
    
    uptime = time.time() - _start_time
    
    status = "healthy" if (mongo_connected and openrouter_configured) else "degraded"
    
    return VitalsResponse(
        status=status,
        mongo_connected=mongo_connected,
        openrouter_configured=openrouter_configured,
        uptime_seconds=uptime,
    )

