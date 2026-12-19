"""
PatiTakip - Kimlik Doğrulama ve Yetkilendirme Modülü
Kullanıcı parolalarının güvenli şekilde özetlenmesi (hashing), JWT oturum anahtarı üretimi
ve rol tabanlı (Admin / User) erişim denetimi işlemlerini yürütür.
"""

from datetime import datetime, timedelta
import os
from typing import Optional
import bcrypt
from dotenv import load_dotenv
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User, UserRole

# .env dosyasındaki gizli anahtar ve ortam değişkenlerini sisteme yükler
load_dotenv()

# JWT imzalama anahtarı, şifreleme algoritması ve oturum süresi ayarları
SECRET_KEY = os.getenv("SECRET_KEY", "")
if len(SECRET_KEY.encode("utf-8")) < 32:
    raise RuntimeError("SECRET_KEY için en az 32 baytlık rastgele bir anahtar yapılandırın.")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))

# İstek başlığındaki (Header) Bearer token'ı yakalayan ve /auth/login uç noktasına bağlayan güvenlik şeması
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Giriş sırasında kullanıcının girdiği düz metin parolayı, veritabanında saklanan
    BCrypt özet (hash) değeriyle karşılaştırır. Eşleşirse True, aksi halde False döner.
    """
    if len(plain_password.encode("utf-8")) > 72:
        return False
    return bcrypt.checkpw(
        plain_password.encode("utf-8"),
        hashed_password.encode("utf-8")
    )


def get_password_hash(password: str) -> str:
    """
    Kullanıcı kayıt olurken düz metin parolayı UTF-8 bayt dizisine çevirir,
    rastgele bir tuz (salt) üreterek BCrypt algoritmasıyla tek yönlü şifreler.
    """
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
    return hashed.decode("utf-8")


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """
    Kimliği doğrulanan kullanıcı bilgilerini (örneğin e-posta adresini) içeren
    ve belirlenen süre sonunda geçersiz olacak imzalı bir JWT oturum anahtarı üretir.
    """
    to_encode = data.copy()
    # Jetonun geçerlilik bitiş zamanını hesaplar
    expire = datetime.utcnow() + (expires_delta if expires_delta else timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    to_encode["purpose"] = "access"
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    """
    Korumalı API uç noktalarına gelen isteklerdeki JWT token'ı çözer, imzasını ve süresini doğrular.
    Geçerliyse ilgili kullanıcı nesnesini veritabanından getirir; geçersizse 401 hatası fırlatır.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Oturum doğrulanamadı. Lütfen tekrar giriş yapın.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        # Token imzasını SECRET_KEY kullanarak çözer ve kullanıcı e-postasını okur
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None or payload.get("purpose") != "access":
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    # E-posta adresine karşılık gelen aktif kullanıcıyı veritabanında sorgular
    user = db.query(User).filter(User.email == email).first()
    if user is None or not user.is_verified:
        raise credentials_exception
    return user


def get_current_admin(current_user: User = Depends(get_current_user)) -> User:
    """
    Yalnızca Yönetici (Admin) yetkisi gerektiren uç noktalarda aktif kullanıcının rolünü denetler.
    Kullanıcı Admin değilse 403 Forbidden hatası döndürerek erişimi engeller.
    """
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bu işlem için Yönetici (Admin) yetkisi gereklidir."
        )
    return current_user
