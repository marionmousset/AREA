from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import Settings, get_settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup : engine DB, scheduler des hooks, registre des connecteurs...
    yield
    # Shutdown : arrêt propre du scheduler, fermeture des connexions


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()

    app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="AREA application server: authentication, service catalogue, workflows.",
    debug=settings.debug,
    lifespan=lifespan,
    openapi_url="/openapi.json",   # la spec, contrat avec les clients
    docs_url="/docs",              # Swagger UI, interface navigable
    redoc_url="/redoc",            # optionnel, lecture seule
    openapi_tags=[
        {"name": "health", "description": "État du serveur et de ses dépendances"},
        {"name": "auth", "description": "Inscription, connexion locale, OIDC"},
        {"name": "catalog", "description": "Services, Actions et REActions disponibles"},
        {"name": "workflows", "description": "Création et gestion des workflows"},
    ],
)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[str(o).rstrip("/") for o in settings.cors_origins],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(api_router, prefix=settings.api_v1_prefix)
    return app


app = create_app()