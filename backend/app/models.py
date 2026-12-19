"""
PatiTakip - Veritabanı Modelleri
SQLAlchemy 2.0 standardında hazırlanmıştır.
"""

from datetime import datetime, date
import enum
from typing import List, Optional
from sqlalchemy import (
    String,
    Integer,
    Boolean,
    Float,
    ForeignKey,
    DateTime,
    Date,
    Text,
    Enum,
    false,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class UserRole(str, enum.Enum):
    ADMIN = "admin"
    USER = "user"


class ApplicationStatus(str, enum.Enum):
    PENDING = "pending"          # Değerlendirme bekliyor
    REVIEWING = "reviewing"      # İnceleniyor
    APPROVED = "approved"        # Onaylandı
    REJECTED = "rejected"        # Reddedildi


class VaccinationStatus(str, enum.Enum):
    UPCOMING = "upcoming"        # Yaklaşıyor / Planlandı
    COMPLETED = "completed"      # Yapıldı
    OVERDUE = "overdue"          # Günü Geçti


# -------------------------------------------------------------
# 1. KULLANICI MODELİ (Auth, Rol ve E-posta Onay Mekanizması)
# -------------------------------------------------------------
class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    full_name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(150), unique=True, index=True, nullable=False)
    phone: Mapped[str] = mapped_column(String(20), nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(Enum(UserRole), default=UserRole.USER, nullable=False)
    
    # E-posta aktivasyon ve onay kontrolü (Hoca gereksinimi)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    verification_token: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    # İlişkiler
    applications: Mapped[List["AdoptionApplication"]] = relationship(back_populates="applicant")
    owned_pets: Mapped[List["Pet"]] = relationship(back_populates="owner")


# -------------------------------------------------------------
# 2. HAYVAN / İLAN MODELİ
# -------------------------------------------------------------
class Pet(Base):
    __tablename__ = "pets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    species: Mapped[str] = mapped_column(String(30), nullable=False)  # Köpek, Kedi vb.
    breed: Mapped[str] = mapped_column(String(50), nullable=False)    # Golden, Tekir vb.
    age_months: Mapped[int] = mapped_column(Integer, nullable=False)
    gender: Mapped[str] = mapped_column(String(10), nullable=False)   # Dişi / Erkek
    description: Mapped[str] = mapped_column(Text, nullable=False)
    image_url: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    is_adopted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_private: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false(), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    # Sahiplenildiğinde eşleşen kullanıcı (opsiyonel)
    owner_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id"), nullable=True)

    # İlişkiler
    owner: Mapped[Optional["User"]] = relationship(back_populates="owned_pets")
    applications: Mapped[List["AdoptionApplication"]] = relationship(back_populates="pet")
    vaccine_schedules: Mapped[List["VaccineSchedule"]] = relationship(back_populates="pet")


# -------------------------------------------------------------
# 3. BAŞVURU VE PUANLAMA MODELİ (Karar Algoritması)
# -------------------------------------------------------------
class AdoptionApplication(Base):
    __tablename__ = "adoption_applications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    pet_id: Mapped[int] = mapped_column(Integer, ForeignKey("pets.id"), nullable=False)
    
    # Uygunluk Algoritması Girdileri
    has_previous_pet_experience: Mapped[bool] = mapped_column(Boolean, nullable=False)
    home_type: Mapped[str] = mapped_column(String(30), nullable=False)          # Müstakil, Apartman
    has_garden: Mapped[bool] = mapped_column(Boolean, nullable=False)
    daily_alone_hours: Mapped[int] = mapped_column(Integer, nullable=False)     # Evde yalnız kalacağı saat
    monthly_budget_allocated: Mapped[float] = mapped_column(Float, nullable=False)
    additional_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Karar Motoru Tarafından Hesaplanacak Skor (0 - 100 arası)
    eligibility_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    status: Mapped[ApplicationStatus] = mapped_column(
        Enum(ApplicationStatus), default=ApplicationStatus.PENDING, nullable=False
    )
    applied_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    # İlişkiler
    applicant: Mapped["User"] = relationship(back_populates="applications")
    pet: Mapped["Pet"] = relationship(back_populates="applications")


# -------------------------------------------------------------
# 4. DİJİTAL AŞI KARNESİ & ZAMANLAYICI MODELİ
# -------------------------------------------------------------
class VaccineSchedule(Base):
    __tablename__ = "vaccine_schedules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    pet_id: Mapped[int] = mapped_column(Integer, ForeignKey("pets.id"), nullable=False)
    vaccine_name: Mapped[str] = mapped_column(String(100), nullable=False)  # Karma, Kuduz vb.
    category: Mapped[str] = mapped_column(String(16), default="vaccination", server_default="vaccination", nullable=False)
    due_date: Mapped[date] = mapped_column(Date, nullable=False)            # Planlanan aşı tarihi
    administered_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True) # Yapıldığı tarih
    status: Mapped[VaccinationStatus] = mapped_column(
        Enum(VaccinationStatus), default=VaccinationStatus.UPCOMING, nullable=False
    )
    reminder_sent: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False) # Gece cron'u için bayrak

    # İlişkiler
    pet: Mapped["Pet"] = relationship(back_populates="vaccine_schedules")
