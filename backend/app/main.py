from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings as app_settings
from app.routers import auth, leads, campaigns, outreach, settings

app = FastAPI(
    title=app_settings.APP_NAME,
    description="AI-powered lead generation and outreach platform",
    version="0.1.0",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[app_settings.FRONTEND_URL],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(leads.router, prefix="/api/leads", tags=["leads"])
app.include_router(campaigns.router, prefix="/api/campaigns", tags=["campaigns"])
app.include_router(outreach.router, prefix="/api/outreach", tags=["outreach"])
app.include_router(settings.router, prefix="/api/settings", tags=["settings"])


@app.get("/api/health")
async def health_check():
    return {"status": "ok", "app": app_settings.APP_NAME}
