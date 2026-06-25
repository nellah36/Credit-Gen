import logging

from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates

from app.config import settings

logging.basicConfig(level=logging.INFO)
from app.database import init_db
from app.routers.trust_score import router as trust_router
import app.models.models  # noqa: F401 — register tables with Base.metadata

# Create tables and run lightweight migrations
init_db()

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


@app.get("/ui/report/{assessment_id}")
async def ui_report(request: Request, assessment_id: int):
    return templates.TemplateResponse(
        request=request,
        name="report.html",
        context={"assessment_id": assessment_id},
    )


@app.get("/report/{assessment_id}")
async def report_shortcut(assessment_id: int):
    """Shortcut URL for sharing assessment reports."""
    return RedirectResponse(url=f"/ui/report/{assessment_id}")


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
