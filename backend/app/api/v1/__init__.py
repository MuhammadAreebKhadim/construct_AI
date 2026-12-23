from fastapi import APIRouter
from app.api.v1 import auth, users, sites, inspections, dashboard, media

api_router = APIRouter()

api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(sites.router)
api_router.include_router(inspections.router)
api_router.include_router(dashboard.router)
api_router.include_router(media.router)
