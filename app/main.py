"""
IRIS Website + Robot API — main entrypoint.

Run with:
    uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

On first run, creates a default admin account from IRIS_ADMIN_USER /
IRIS_ADMIN_PASS (set these in .env — change the password immediately
after first login).
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from app.routers import health, robots, robot_qa, register, auth, admin
from app.auth.db import init_db
from app.auth.users import ensure_default_admin
from app.core.config import settings

app = FastAPI(title="IRIS Website", version="0.1.0")

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"], allow_credentials=True)


@app.on_event("startup")
def on_startup():
    init_db()
    ensure_default_admin(settings.default_admin_username, settings.default_admin_password)


app.include_router(health.router)
app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(robots.router)
app.include_router(robot_qa.router)
app.include_router(register.router)

# ---- Website (static frontend) ----
app.mount("/assets", StaticFiles(directory="static"), name="assets")


@app.get("/")
def serve_login():
    return FileResponse("static/login.html")


@app.get("/dashboard")
def serve_dashboard():
    return FileResponse("static/dashboard.html")


@app.get("/admin")
def serve_admin():
    return FileResponse("static/admin.html")
