"""
PatiTakip - Sahiplendirme Başvuruları ve Karar Değerlendirme Router'ı
"""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import update
from sqlalchemy.orm import Session, joinedload
from app.database import get_db
from app.models import AdoptionApplication, ApplicationStatus, Pet, User, UserRole
from app.schemas import ApplicationCreate, ApplicationResponse, ApplicationStatusUpdate, IncomingApplicationResponse
from app.auth import get_current_user
from app.scoring import calculate_eligibility_score, eligibility_breakdown

router = APIRouter(prefix="/applications", tags=["Sahiplendirme Başvuruları"])


def application_details(application, species, response=ApplicationResponse):
    entry = response.model_validate(application)
    parts = eligibility_breakdown(
        application.has_previous_pet_experience, application.home_type, application.has_garden,
        application.daily_alone_hours, application.monthly_budget_allocated, species,
    )
    if sum(parts.values()) == application.eligibility_score:
        entry.score_breakdown = parts
    return entry


@router.post("/", response_model=ApplicationResponse, status_code=status.HTTP_201_CREATED)
def submit_application(
    app_data: ApplicationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Kullanıcının bir ilan için sahiplendirme başvurusu oluşturmasını sağlar.
    Arka planda Karar Motorunu çalıştırarak uygunluk puanını otomatik hesaplar.
    """
    # 1. İlan mevcut mu ve hala sahiplendirilmeye açık mı?
    pet = db.query(Pet).filter(Pet.id == app_data.pet_id, Pet.is_private.is_(False)).first()
    if not pet:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="İlan bulunamadı.")
    if pet.is_adopted:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Bu hayvan zaten sahiplendirilmiş.")

    # 2. Kullanıcı kendi açtığı ilana başvuramaz
    if pet.owner_id == current_user.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Kendi ilanınıza başvuramazsınız.")

    # 3. İlan açıkken yazma hakkı al. SQLite eşzamanlı başvuru ve onayları sıraya koyar.
    available = db.execute(
        update(Pet).where(Pet.id == pet.id, Pet.is_adopted.is_(False)).values(is_adopted=False)
    )
    if available.rowcount != 1:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Bu hayvan zaten sahiplendirilmiş.")

    # Kilit alındıktan sonra aynı ilana mükerrer başvuru kontrolü.
    existing_app = db.query(AdoptionApplication).filter(
        AdoptionApplication.user_id == current_user.id,
        AdoptionApplication.pet_id == app_data.pet_id
    ).first()
    if existing_app:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Bu ilan için zaten aktif bir başvurunuz var.")

    # 4. Ağırlıklı Uygunluk Skorunu hesapla
    score = calculate_eligibility_score(
        has_previous_pet_experience=app_data.has_previous_pet_experience,
        home_type=app_data.home_type,
        has_garden=app_data.has_garden,
        daily_alone_hours=app_data.daily_alone_hours,
        monthly_budget_allocated=app_data.monthly_budget_allocated,
        species=pet.species
    )

    new_application = AdoptionApplication(
        user_id=current_user.id,
        **app_data.model_dump(),
        eligibility_score=score,
        status=ApplicationStatus.PENDING
    )

    db.add(new_application)
    db.commit()
    db.refresh(new_application)
    return application_details(new_application, pet.species)


@router.get("/my-applications", response_model=List[ApplicationResponse])
def get_my_applications(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Giriş yapmış kullanıcının kendi yaptığı başvuruları ve puanlarını listeler."""
    applications = (
        db.query(AdoptionApplication)
        .options(joinedload(AdoptionApplication.pet))
        .filter(AdoptionApplication.user_id == current_user.id)
        .order_by(AdoptionApplication.applied_at.desc())
        .all()
    )
    return [application_details(item, item.pet.species) if item.pet is not None
            else ApplicationResponse.model_validate(item) for item in applications]


@router.get("/pet/{pet_id}", response_model=List[IncomingApplicationResponse])
def get_pet_applications(
    pet_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Belirli bir ilana gelen tüm başvuruları UYGUNLUK PUANINA göre yüksekten düşüğe sıralar.
    Yalnızca ilan sahibi veya Admin erişebilir.
    """
    pet = db.query(Pet).filter(Pet.id == pet_id, Pet.is_private.is_(False)).first()
    if not pet:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="İlan bulunamadı.")

    if pet.owner_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Bu ilanın başvurularını görme yetkiniz yok.")
    # Yeni sahip önceki adayların başvuru ayrıntılarına erişmez.
    if pet.is_adopted and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Kapanan ilanın başvurularını yalnızca yönetici görebilir.")

    applications = (
        db.query(AdoptionApplication)
        .options(joinedload(AdoptionApplication.applicant))
        .filter(AdoptionApplication.pet_id == pet_id)
        .order_by(
            AdoptionApplication.eligibility_score.desc(),
            AdoptionApplication.applied_at.asc(),
            AdoptionApplication.id.asc(),
        )
        .all()
    )
    return [application_details(item, pet.species, IncomingApplicationResponse) for item in applications]


@router.patch("/{application_id}/status", response_model=ApplicationResponse)
def update_application_status(
    application_id: int,
    status_data: ApplicationStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Başvuruyu onaylar veya reddeder.
    Başvuru ONAYLANDIĞINDA (APPROVED):
    - İlan otomatik olarak 'sahiplendirildi' (is_adopted = True) işaretlenir.
    - Aynı ilana gelen diğer bekleyen başvurular otomatik olarak REDDEDİLİR (REJECTED).
    """
    application = db.query(AdoptionApplication).filter(AdoptionApplication.id == application_id).first()
    if not application:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Başvuru bulunamadı.")

    pet = db.query(Pet).filter(Pet.id == application.pet_id).first()
    if pet.owner_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Bu başvuruyu sonuçlandırma yetkiniz yok.")
    if pet.is_adopted or application.status in (ApplicationStatus.APPROVED, ApplicationStatus.REJECTED):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Sonuçlanmış başvuru değiştirilemez.")

    # İlan açık olduğu sürece yazma hakkı al; eşzamanlı kararlar sahipliği iki kez devretmesin.
    approving = status_data.status == ApplicationStatus.APPROVED
    locked = db.execute(
        update(Pet)
        .where(Pet.id == pet.id, Pet.is_adopted.is_(False))
        .values(is_adopted=approving)
    )
    db.refresh(application)
    if locked.rowcount != 1 or application.status in (ApplicationStatus.APPROVED, ApplicationStatus.REJECTED):
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Başvuru başka bir işlemde sonuçlandı.")

    application.status = status_data.status

    if approving:
        pet.owner_id = application.user_id  # Hayvanın yeni sahibi atanır
        
        # Diğer bekleyen başvuruları otomatik kapat
        db.query(AdoptionApplication).filter(
            AdoptionApplication.pet_id == pet.id,
            AdoptionApplication.id != application.id,
            AdoptionApplication.status.in_([ApplicationStatus.PENDING, ApplicationStatus.REVIEWING])
        ).update({"status": ApplicationStatus.REJECTED}, synchronize_session=False)

    db.commit()
    db.refresh(application)
    return application_details(application, pet.species)
