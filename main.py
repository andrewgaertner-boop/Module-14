"""Module 14 app – JWT auth + calculation BREAD UI."""

import math
import os

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.database import init_db
from app.logger import logger
from app.operations import add, divide, multiply, subtract
from app.routers import calculations, users

app = FastAPI(
    title="Module 14 – Calculation BREAD",
    version="5.0.0",
    description="JWT auth plus Browse/Read/Edit/Add/Delete for calculations.",
)

templates = Jinja2Templates(directory="templates")
app.mount("/static", StaticFiles(directory="static"), name="static")

app.include_router(users.router)
app.include_router(calculations.router)


def sanitize_result(value: float):
    if not math.isfinite(value):
        return "Infinity or NaN (result too large)"
    return value


@app.on_event("startup")
def on_startup():
    init_db()
    logger.info("Module 14 startup – tables ready.")


@app.on_event("shutdown")
def on_shutdown():
    logger.info("Application shutdown.")


@app.get("/favicon.ico", include_in_schema=False)
async def favicon():
    return FileResponse(os.path.join("static", "favicon.ico"))


@app.get("/", response_class=HTMLResponse)
def read_root(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/register", response_class=HTMLResponse, include_in_schema=False)
def register_page(request: Request):
    return templates.TemplateResponse("register.html", {"request": request})


@app.get("/login", response_class=HTMLResponse, include_in_schema=False)
def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})


@app.get("/app", response_class=HTMLResponse, include_in_schema=False)
def calculations_page(request: Request):
    """HTML UI for calculation BREAD (JSON API remains at /calculations)."""
    return templates.TemplateResponse("calculations.html", {"request": request})


@app.get("/health")
def health():
    return {"status": "ok", "module": 14}


@app.post("/add", tags=["quick-calc"])
async def perform_addition(payload: dict):
    try:
        a, b = payload.get("a"), payload.get("b")
        return {"result": sanitize_result(add(a, b))}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@app.post("/subtract", tags=["quick-calc"])
async def perform_subtraction(payload: dict):
    try:
        a, b = payload.get("a"), payload.get("b")
        return {"result": sanitize_result(subtract(a, b))}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@app.post("/multiply", tags=["quick-calc"])
async def perform_multiplication(payload: dict):
    try:
        a, b = payload.get("a"), payload.get("b")
        return {"result": sanitize_result(multiply(a, b))}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@app.post("/divide", tags=["quick-calc"])
async def perform_division(payload: dict):
    try:
        a, b = payload.get("a"), payload.get("b")
        return {"result": sanitize_result(divide(a, b))}
    except ValueError as ve:
        return JSONResponse(status_code=400, content={"error": str(ve)})
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@app.exception_handler(HTTPException)
async def custom_http_exception_handler(request: Request, exc: HTTPException):
    logger.error(f"HTTPException: {exc.detail}")
    return JSONResponse(status_code=exc.status_code, content={"error": exc.detail})


@app.exception_handler(Exception)
async def custom_general_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unexpected error: {exc}")
    return JSONResponse(status_code=500, content={"error": "Internal Server Error"})


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
