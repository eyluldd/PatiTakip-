"""
PatiTakip - Veritabanı Bağlantı ve Oturum Yönetimi
"""

import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import sessionmaker

# .env dosyasındaki değişkenleri yükle
load_dotenv()

# Veritabanı bağlantı adresi (.env yoksa varsayılan SQLite)
SQLALCHEMY_DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./patitakip.db")

# SQLite için thread güvenliği ayarı (PostgreSQL'e geçildiğinde bu parametre gerekmez)
connect_args = {"check_same_thread": False} if SQLALCHEMY_DATABASE_URL.startswith("sqlite") else {}

# Veritabanı motoru (Engine)
engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args=connect_args
)

# Her istek için açılacak yerel oturum sınıfı
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def initialize_database():
    from app.models import Base

    # Önceki sürümlerdeki ilanlar açıklık ve sahiplik bilgilerini korur.
    with engine.begin() as connection:
        if engine.dialect.name == "sqlite":
            connection.exec_driver_sql("BEGIN IMMEDIATE")
        Base.metadata.create_all(bind=connection)
        columns = inspect(connection).get_columns("pets")
        if not any(column["name"] == "is_private" for column in columns):
            connection.exec_driver_sql("ALTER TABLE pets ADD COLUMN is_private BOOLEAN NOT NULL DEFAULT FALSE")
        health_columns = inspect(connection).get_columns("vaccine_schedules")
        if not any(column["name"] == "category" for column in health_columns):
            connection.exec_driver_sql(
                "ALTER TABLE vaccine_schedules ADD COLUMN category VARCHAR(16) NOT NULL DEFAULT 'vaccination'"
            )


def get_db():
    """
    FastAPI Dependency Injection için veritabanı oturumu oluşturucu.
    İşlem bitince oturumu otomatik güvenli şekilde kapatır.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close() 
