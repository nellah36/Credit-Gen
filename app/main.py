import logging

from fastapi import FastAPI, Request
from fastapi.templating import Jinja2Templates

from app.config import settings

logging.basicConfig(level=logging.INFO)
from app.database import engine, Base
from app.routers.trust_score import router as trust_router
import app.models.models  # noqa: F401 — register tables with Base.metadata

# Create tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.APP_NAME,
    description="Trust Score Generator Prototype for Gupshup Internship",
    version="0.1.0"
)

templates = Jinja2Templates(directory="app/templates")

app.include_router(trust_router)


@app.get("/ui")
async def ui(request: Request):
    return templates.TemplateResponse(request=request, name="index.html")

@app.get("/ui/history")
async def ui_history(request: Request):
    return templates.TemplateResponse(request=request, name="history.html")


@app.get("/")
async def root():
    return {
        "message": "Credit-Gen Trust Score API is running! 🚀",
        "docs": "/docs",
        "ui": "/ui",
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
