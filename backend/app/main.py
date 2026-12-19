"""
PatiTakip - FastAPI Ana Uygulama Dosyası
"""

from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from app.database import initialize_database, SessionLocal
from app.routers import (
    auth_router,
    pet_router,
    application_router,
    vaccine_router,
    dashboard_router,
)
from app.reminder import run_vaccine_status_check

# 1. Veritabanı tablolarını otomatik oluşturur
initialize_database()

# 2. FastAPI uygulamasını başlatır
app = FastAPI(
    title="PatiTakip API",
    description="Evcil Hayvan Sahiplendirme ve Aşı Takip Sistemi",
    version="4.4.0",
)


@app.exception_handler(RequestValidationError)
async def validate_without_echoing_credentials(request: Request, error: RequestValidationError):
    if request.url.path.startswith("/auth/"):
        details = [{key: item[key] for key in ("type", "loc", "msg")} for item in error.errors()]
        return JSONResponse(status_code=422, content={"detail": details})
    return await request_validation_exception_handler(request, error)

# 3. CORS ayarları
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)


# 4. Sunucu ayağa kalkarken yaklaşan/geciken aşıları otomatik tarar
@app.on_event("startup")
def startup_vaccine_check():
    db = SessionLocal()
    try:
        run_vaccine_status_check(db)
    finally:
        db.close()


# 5. Modüler Router'ları sisteme bağlar
app.include_router(auth_router.router)
app.include_router(pet_router.router)
app.include_router(application_router.router)
app.include_router(vaccine_router.router)
app.include_router(dashboard_router.router)


# 6. Sağlık kontrolü
@app.get("/")
def read_root():
    return {"status": "online", "proje": "PatiTakip API"}


frontend_dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if frontend_dist.is_dir():
    app.mount("/ui", StaticFiles(directory=frontend_dist, html=True), name="frontend")
