"""Yerel ayar dosyasını oluşturur ve isteğe bağlı yönetici hesabı açar."""

import argparse
from getpass import getpass
from pathlib import Path
import secrets


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--admin-email", help="Etkileşimli yönetici hesabı oluştur.")
    args = parser.parse_args()
    local_env = Path(__file__).with_name(".env")
    if not local_env.exists():
        with local_env.open("x", encoding="utf-8") as settings:
            settings.write(f"SECRET_KEY={secrets.token_urlsafe(48)}\n")
        print("Yerel .env oluşturuldu.")

    if args.admin_email:
        create_admin(args.admin_email)


def create_admin(email: str) -> None:
    from app.auth import get_password_hash
    from app.database import SessionLocal, engine
    from app.models import Base, User, UserRole
    from app.schemas import UserCreate

    password = getpass("Yönetici parolası (en az 12 karakter): ")
    if len(password) < 12 or password != getpass("Parola tekrarı: "):
        raise SystemExit("Parolalar eşleşmeli ve en az 12 karakter olmalı.")
    account = UserCreate(
        email=email, full_name=input("Ad soyad: "), phone=input("Telefon: "), password=password
    )
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        if db.query(User).filter(User.email == account.email).first():
            raise SystemExit("Bu e-posta adresiyle bir hesap zaten var.")
        db.add(User(
            email=account.email, full_name=account.full_name, phone=account.phone,
            hashed_password=get_password_hash(account.password), role=UserRole.ADMIN,
            is_verified=True,
        ))
        db.commit()
    print("Yerel yönetici hesabı oluşturuldu.")


if __name__ == "__main__":
    main()
