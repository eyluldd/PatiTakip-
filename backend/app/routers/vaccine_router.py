"""
PatiTakip - Dijital Aşı Karnesi ve Takip Router'ı
"""

from datetime import date, timedelta
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import update
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Pet, User, UserRole, VaccinationStatus, VaccineSchedule
from app.schemas import VaccineComplete, VaccineCreate, VaccineNotification, VaccineResponse
from app.auth import get_current_admin, get_current_user
from app.reminder import run_vaccine_status_check

router = APIRouter(prefix="/vaccines", tags=["Dijital Aşı Karnesi"])


def require_pet_access(db: Session, pet_id: int, user: User, *, for_write: bool = False) -> Pet:
    """Aşı karnesi için güncel sahipliği denetler ve yazarken sahiplik devriyle işlemi sıralar."""
    pet = db.get(Pet, pet_id)
    if pet is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Evcil hayvan bulunamadı.")
    if user.role == UserRole.ADMIN and not pet.is_private:
        return pet
    if pet.owner_id != user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Bu hayvanın aşı karnesine erişim yetkiniz yok.")
    if for_write:
        result = db.execute(update(Pet).where(Pet.id == pet.id, Pet.owner_id == user.id).values(owner_id=user.id))
        if result.rowcount != 1:
            db.rollback()
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Hayvanın sahipliği değişti.")
    return pet


@router.post("/", response_model=VaccineResponse, status_code=status.HTTP_201_CREATED)
def add_vaccine_schedule(
    vaccine_data: VaccineCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Belirli bir hayvana yeni aşı planı ekler (Yalnızca hayvan sahibi veya Admin)."""
    require_pet_access(db, vaccine_data.pet_id, current_user, for_write=True)

    initial_status = (
        VaccinationStatus.OVERDUE
        if vaccine_data.due_date < date.today()
        else VaccinationStatus.UPCOMING
    )

    new_vaccine = VaccineSchedule(
        pet_id=vaccine_data.pet_id,
        vaccine_name=vaccine_data.vaccine_name,
        category=vaccine_data.category,
        due_date=vaccine_data.due_date,
        status=initial_status
    )

    db.add(new_vaccine)
    db.commit()
    db.refresh(new_vaccine)
    return new_vaccine


@router.get("/pet/{pet_id}", response_model=List[VaccineResponse])
def get_pet_vaccine_card(
    pet_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Bir hayvanın dijital aşı karnesini getirir.
    Sorgu öncesinde otomatik tarih kontrolünü çalıştırarak gecikmiş aşıları günceller.
    """
    require_pet_access(db, pet_id, current_user)

    # Tarihi geçmiş aşıları anlık senkronize et
    run_vaccine_status_check(db, pet_id)

    return (
        db.query(VaccineSchedule)
        .filter(VaccineSchedule.pet_id == pet_id)
        .order_by(VaccineSchedule.due_date.asc())
        .all()
    )


@router.get("/notifications", response_model=list[VaccineNotification])
def vaccine_notifications(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    today = date.today()
    return (
        db.query(VaccineSchedule.id, VaccineSchedule.pet_id, Pet.name.label("pet_name"),
                 VaccineSchedule.vaccine_name, VaccineSchedule.category, VaccineSchedule.due_date)
        .join(Pet, Pet.id == VaccineSchedule.pet_id)
        .filter(Pet.owner_id == current_user.id,
                VaccineSchedule.status == VaccinationStatus.UPCOMING,
                VaccineSchedule.due_date.between(today, today + timedelta(days=7)))
        .order_by(VaccineSchedule.due_date, VaccineSchedule.id)
        .all()
    )


@router.patch("/{vaccine_id}/complete", response_model=VaccineResponse)
def mark_vaccine_completed(
    vaccine_id: int,
    complete_data: VaccineComplete,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Planlanan aşıyı 'Yapıldı' (COMPLETED) olarak işaretler."""
    vaccine = db.query(VaccineSchedule).filter(VaccineSchedule.id == vaccine_id).first()
    if not vaccine:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Aşı kaydı bulunamadı.")

    require_pet_access(db, vaccine.pet_id, current_user, for_write=True)
    # Yeniden gönderilen istek ilk uygulama tarihini değiştirmez.
    db.execute(
        update(VaccineSchedule)
        .where(VaccineSchedule.id == vaccine.id, VaccineSchedule.status != VaccinationStatus.COMPLETED)
        .values(
            status=VaccinationStatus.COMPLETED,
            administered_date=complete_data.administered_date or date.today(),
            reminder_sent=False,
        )
    )
    db.commit()
    db.refresh(vaccine)
    return vaccine


@router.post("/run-reminders")
def trigger_reminder_scan(
    db: Session = Depends(get_db),
    _admin: User = Depends(get_current_admin),
):
    """Tüm sistemdeki yaklaşan ve geciken aşılar için hatırlatma taramasını manuel tetikler."""
    return run_vaccine_status_check(db, public_only=True)
