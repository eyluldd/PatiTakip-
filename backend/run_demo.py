"""Kurgusal kayıtlarla yerel PatiTakip demosunu başlatır."""

from pathlib import Path
import os
import secrets

import uvicorn


def main():
    os.chdir(Path(__file__).resolve().parent)
    key = Path(".demo-secret")
    try:
        with key.open("x", encoding="ascii") as stream:
            stream.write(secrets.token_urlsafe(48))
    except FileExistsError:
        pass
    os.environ["SECRET_KEY"] = key.read_text(encoding="ascii").strip()
    os.environ["MAIL_OUTBOX"] = "demo_mail_outbox"
    os.environ["LOCAL_SMTP_PORT"] = ""
    os.environ["FRONTEND_URL"] = "http://127.0.0.1:8000/ui/"
    # Demo verileri kişisel kullanım için açılan veritabanından ayrı kalır.
    from seed import prepare_demo

    prepare_demo()
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000)


if __name__ == "__main__":
    main()
