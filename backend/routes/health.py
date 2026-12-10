from fastapi import APIRouter, Request

router = APIRouter(tags=["health"])


@router.get("/health")
async def health(request: Request):
    settings = request.app.state.settings
    return {
        "status": "ok",
        "service": "KYROAI",
        "environment": settings.environment,
        "groq_configured": request.app.state.groq.configured,
        "primary_model": settings.groq_model,
        "secondary_model": settings.groq_fallback_model,
        "storage": "ephemeral-session",
    }
