"""Yerel geliştirme posta kutusu ve e-posta aktivasyon anahtarı."""

from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from email.policy import SMTP
import os
from pathlib import Path
import smtplib

from jose import JWTError, jwt

from app.auth import ALGORITHM, SECRET_KEY


def activation_reference(token: str) -> str | None:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError:
        return None
    if payload.get("purpose") != "email_activation":
        return None
    return payload.get("sub")


def send_activation(recipient: str, reference: str) -> None:
    expires = datetime.now(timezone.utc) + timedelta(hours=24)
    token = jwt.encode(
        {"sub": reference, "purpose": "email_activation", "exp": expires},
        SECRET_KEY,
        algorithm=ALGORITHM,
    )
    frontend = os.getenv("FRONTEND_URL", "http://127.0.0.1:8000/ui/").rstrip("/")
    message = EmailMessage(policy=SMTP)
    message["From"] = "no-reply@patitakip.test"
    message["To"] = recipient
    message["Subject"] = "PatiTakip üyelik doğrulaması"
    message.set_content(
        f"E-posta adresinizi doğrulamak için 24 saat içinde bağlantıyı açın:\n"
        f"{frontend}/#dogrula={token}\n"
    )

    # İstenirse ileti aynı bilgisayarda çalışan SMTP alıcısına teslim edilir.
    smtp_port = os.getenv("LOCAL_SMTP_PORT")
    if smtp_port:
        with smtplib.SMTP("127.0.0.1", int(smtp_port), timeout=5) as client:
            client.send_message(message)
        return

    outbox = Path(os.getenv("MAIL_OUTBOX", "mail_outbox"))
    outbox.mkdir(parents=True, exist_ok=True)
    with (outbox / f"{reference}.eml").open("xb") as mail_file:
        mail_file.write(message.as_bytes())
