"""
PatiTakip - Sahiplendirme İlanları (Pet) CRUD Router'ı
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Pet, User, UserRole
from app.schemas import PetCreate, PetUpdate, PetResponse
from app.auth import get_current_user

router = APIRouter(prefix="/pets", tags=["Sahiplendirme İlanları"])


@router.post("/", response_model=PetResponse, status_code=status.HTTP_201_CREATED)
def create_pet(
    pet_data: PetCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Yeni sahiplendirme ilanı oluşturur (Sadece giriş yapmış kullanıcılar)."""
    new_pet = Pet(
        **pet_data.model_dump(),
        owner_id=current_user.id
    )
    db.add(new_pet)
    db.commit()
    db.refresh(new_pet)
    return new_pet


@router.get("/", response_model=List[PetResponse])
def list_pets(
    species: Optional[str] = Query(None, description="Türe göre filtrele (Örn: Kedi, Köpek)"),
    only_available: bool = Query(True, description="Sadece henüz sahiplendirilmemiş ilanları getir"),
    db: Session = Depends(get_db)
):
    """İlanları listeler ve tür/durum bazlı dinamik filtreleme yapar."""
    query = db.query(Pet).filter(Pet.is_private.is_(False))
    
    if only_available:
        query = query.filter(Pet.is_adopted == False)
    if species:
        query = query.filter(Pet.species.ilike(f"%{species}%"))
        
    return query.order_by(Pet.created_at.desc()).all()


@router.get("/mine", response_model=List[PetResponse])
def list_my_pets(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(Pet).filter(Pet.owner_id == current_user.id).order_by(Pet.created_at.desc()).all()


@router.get("/{pet_id}", response_model=PetResponse)
def get_pet_detail(pet_id: int, db: Session = Depends(get_db)):
    """Tek bir ilanın tüm detaylarını getirir."""
    pet = db.query(Pet).filter(Pet.id == pet_id, Pet.is_private.is_(False)).first()
    if not pet:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="İlan bulunamadı.")
    return pet


@router.put("/{pet_id}", response_model=PetResponse)
def update_pet(
    pet_id: int,
    pet_data: PetUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Mevcut ilanı günceller (Yalnızca ilan sahibi veya Admin)."""
    pet = db.query(Pet).filter(Pet.id == pet_id).first()
    if not pet:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="İlan bulunamadı.")

    # Yetki kontrolü: Başkasının ilanını düzenlemeyi engeller
    if pet.owner_id != current_user.id and (pet.is_private or current_user.role != UserRole.ADMIN):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Bu ilanı düzenleme yetkiniz yok.")

    # Sadece dolu gönderilen alanları günceller
    update_fields = pet_data.model_dump(exclude_unset=True)
    for key, value in update_fields.items():
        setattr(pet, key, value)

    db.commit()
    db.refresh(pet)
    return pet


@router.delete("/{pet_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_pet(
    pet_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """İlanı sistemden siler (Yalnızca ilan sahibi veya Admin)."""
    pet = db.query(Pet).filter(Pet.id == pet_id).first()
    if not pet:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="İlan bulunamadı.")

    if pet.owner_id != current_user.id and (pet.is_private or current_user.role != UserRole.ADMIN):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Bu ilanı silme yetkiniz yok.")

    db.delete(pet)
    db.commit()
    return None
