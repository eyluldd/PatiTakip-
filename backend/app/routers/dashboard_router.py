"""
PatiTakip - Sistem Özet İstatistikleri ve Analitik Router'ı
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import (
    AdoptionApplication,
    ApplicationStatus,
    Pet,
    User,
    UserRole,
    VaccinationStatus,
    VaccineSchedule,
)
from app.auth import get_current_user
from app.reminder import run_vaccine_status_check

router = APIRouter(prefix="/dashboard", tags=["Sistem İstatistikleri"])


@router.get("/summary")
def get_system_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Arayüzdeki özet kartları (Dashboard) için genel sistem istatistiklerini
    ve giriş yapmış kullanıcının kişisel durum özetini döndürür.
    """
    my_pets_count = db.query(Pet).filter(Pet.owner_id == current_user.id).count()
    my_applications_count = db.query(AdoptionApplication).filter(AdoptionApplication.user_id == current_user.id).count()
    user_stats = {
        "full_name": current_user.full_name, "role": current_user.role,
        "my_owned_pets": my_pets_count, "my_applications": my_applications_count,
    }
    if current_user.role != UserRole.ADMIN:
        return {"platform_stats": None, "user_stats": user_stats}

    run_vaccine_status_check(db, public_only=True)
    public_pets = db.query(Pet).filter(Pet.is_private.is_(False))
    public_vaccines = db.query(VaccineSchedule).join(Pet).filter(Pet.is_private.is_(False))
    total_pets = public_pets.count()
    adopted_pets = public_pets.filter(Pet.is_adopted.is_(True)).count()
    available_pets = total_pets - adopted_pets

    pending_applications = (
        db.query(AdoptionApplication)
        .filter(AdoptionApplication.status == ApplicationStatus.PENDING)
        .count()
    )

    upcoming_vaccines = (
        public_vaccines
        .filter(VaccineSchedule.status == VaccinationStatus.UPCOMING)
        .count()
    )
    overdue_vaccines = (
        public_vaccines
        .filter(VaccineSchedule.status == VaccinationStatus.OVERDUE)
        .count()
    )

    return {
        "platform_stats": {
            "total_pets": total_pets,
            "available_pets": available_pets,
            "adopted_pets": adopted_pets,
            "pending_applications": pending_applications,
            "upcoming_vaccines": upcoming_vaccines,
            "overdue_vaccines": overdue_vaccines,
        },
        "user_stats": user_stats,
    }
