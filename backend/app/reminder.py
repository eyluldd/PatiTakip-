"""
PatiTakip - Otomatik Aşı Takip ve Hatırlatıcı Kontrol Motoru
"""

from datetime import date, timedelta
from sqlalchemy import select, update
from sqlalchemy.orm import Session
from app.models import Pet, VaccinationStatus, VaccineSchedule


def run_vaccine_status_check(db: Session, pet_id: int | None = None, *, public_only: bool = False) -> dict:
    """
    Veritabanındaki planlı aşıları tarar:
    1. Tarihi geçmiş (due_date < bugün) olanları OVERDUE (Günü Geçti) yapar.
    2. Önümüzdeki 7 gün içindeki aşılar için hatırlatma bayrağını tetikler.
    """
    today = date.today()
    upcoming_limit = today + timedelta(days=7)

    plan = update(VaccineSchedule).where(VaccineSchedule.status == VaccinationStatus.UPCOMING)
    if pet_id is not None:
        plan = plan.where(VaccineSchedule.pet_id == pet_id)
    if public_only:
        plan = plan.where(VaccineSchedule.pet_id.in_(select(Pet.id).where(Pet.is_private.is_(False))))

    # Koşullar güncelleme sırasında değerlendirilir. Tamamlanan kayıtlar korunur.
    overdue = db.execute(
        plan.where(VaccineSchedule.due_date < today)
        .values(status=VaccinationStatus.OVERDUE, reminder_sent=False)
    )
    upcoming = db.execute(
        plan.where(VaccineSchedule.due_date.between(today, upcoming_limit), VaccineSchedule.reminder_sent.is_(False))
        .values(reminder_sent=True)
    )
    db.commit()

    return {
        "checked_date": str(today),
        "marked_overdue": overdue.rowcount,
        "new_reminders_triggered": upcoming.rowcount,
    }
