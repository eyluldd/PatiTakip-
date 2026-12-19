"""
PatiTakip - Kimlik Doğrulama Router'ı (Kayıt, Giriş, Aktivasyon)
"""

import uuid
import smtplib
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User, UserRole
from app.schemas import UserCreate, UserResponse, Token
from app.auth import get_password_hash, verify_password, create_access_token, get_current_user
from app.activation import activation_reference, send_activation

router = APIRouter(prefix="/auth", tags=["Kimlik Doğrulama"])


class VerificationRequest(BaseModel):
    token: str = Field(min_length=1, max_length=2048)


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(user_data: UserCreate, db: Session = Depends(get_db)):
    """Açık kayıt üzerinden yalnızca standart kullanıcı hesabı oluşturur."""
    existing_user = db.query(User).filter(User.email == user_data.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Bu e-posta adresiyle kayıtlı bir hesap zaten var."
        )

    activation_token = str(uuid.uuid4())

    new_user = User(
        full_name=user_data.full_name,
        email=user_data.email,
        phone=user_data.phone,
        hashed_password=get_password_hash(user_data.password),
        role=UserRole.USER,
        is_verified=False,
        verification_token=activation_token
    )

    db.add(new_user)
    try:
        db.flush()
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(status_code=400, detail="Bu e-posta adresiyle kayıtlı bir hesap zaten var.") from error
    try:
        send_activation(new_user.email, activation_token)
    except (OSError, ValueError, smtplib.SMTPException) as error:
        db.rollback()
        raise HTTPException(status_code=503, detail="Doğrulama iletisi oluşturulamadı. Yerel posta ayarını kontrol edin.") from error
    db.commit()
    db.refresh(new_user)
    return new_user


@router.post("/verify-email")
def verify_email(verification: VerificationRequest, db: Session = Depends(get_db)):
    """Süreli aktivasyon anahtarını yalnızca bir kez kullanır."""
    reference = activation_reference(verification.token)
    if reference is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Geçersiz veya süresi dolmuş aktivasyon anahtarı."
        )
    updated = db.execute(
        update(User)
        .where(User.verification_token == reference, User.is_verified.is_(False))
        .values(is_verified=True, verification_token=None)
    )
    if updated.rowcount != 1:
        db.rollback()
        raise HTTPException(status_code=404, detail="Aktivasyon bağlantısı kullanılmış veya geçersiz.")
    db.commit()
    return {"message": "E-posta başarıyla doğrulandı. Artık giriş yapabilirsiniz."}


@router.post("/login", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """Kullanıcı girişi yapar (Swagger Authorize ve Frontend form uyumlu) ve JWT döner."""
    # OAuth2 standardında e-posta alanı 'username' olarak gelir
    user = db.query(User).filter(User.email == form_data.username).first()
    
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="E-posta veya parola hatalı."
        )

    if not user.is_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Lütfen önce e-posta adresinizi doğrulayınız."
        )

    access_token = create_access_token(
        data={"sub": user.email, "role": user.role.value, "id": user.id}
    )
    return {"access_token": access_token, "token_type": "bearer"}


@router.get("/me", response_model=UserResponse)
def read_current_user(user: User = Depends(get_current_user)):
    """Doğrulanmış oturum sahibinin kimliğini ve güncel rolünü döndürür."""
    return user
