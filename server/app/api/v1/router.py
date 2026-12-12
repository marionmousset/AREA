from fastapi import APIRouter

from app.api.v1 import admin, auth, catalog, gmail, health, subscriptions, workflows

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(catalog.router)
api_router.include_router(gmail.router)
api_router.include_router(subscriptions.router)
api_router.include_router(workflows.router)
api_router.include_router(admin.router)
