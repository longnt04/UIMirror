from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from src.routes import auth_routes
from src.routes import comparison_routes
from src.routes import advanced_comparison_routes
from src.routes import figma_analysis_routes
from src.routes import layout_comparison_routes
from src.config.settings import settings

app = FastAPI(title="FastAPI Figma OAuth & Image Comparison")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_URL],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_routes.router)
app.include_router(comparison_routes.router)
app.include_router(advanced_comparison_routes.router)
app.include_router(figma_analysis_routes.router)
app.include_router(layout_comparison_routes.router)
