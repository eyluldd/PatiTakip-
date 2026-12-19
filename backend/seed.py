"""Kurgusal kayıtları bağımsız PatiTakip demo veritabanına yükler."""

from datetime import date, timedelta
from pathlib import Path
import os

DEMO_DB = Path(__file__).with_name("patitakip_demo.db")
os.environ["DATABASE_URL"] = f"sqlite:///{DEMO_DB.as_posix()}"

from sqlalchemy import select
from app.auth import get_password_hash
from app.database import SessionLocal, initialize_database
from app.models import (
    AdoptionApplication, ApplicationStatus, Pet, User, UserRole, VaccinationStatus, VaccineSchedule,
)
from app.scoring import calculate_eligibility_score
from app.reminder import run_vaccine_status_check

DEMO_PASSWORD = "PatiDemo10!"
PROFILES = [
    ("Derya Aydın", "derya"), ("Kemal Arı", "kemal"), ("Elif Kaya", "elif"),
    ("Deniz Eren", "deniz"), ("Selin Uçar", "selin"), ("Nehir Aslan", "nehir"),
]

# Kayıt sırası, frontend/public/demo altındaki portrelerin numaralarıyla eşleşir.
PETS = [
    ("Tarçın", "Kedi", "Turuncu tekir", 5, "Erkek", "Oyun çubuklarını seviyor ve kum kabını kullanıyor."),
    ("Düğme", "Kedi", "Siyah beyaz", 28, "Dişi", "Sessiz odalarda rahatlıyor, insanlara kendi temposunda yaklaşıyor."),
    ("Pamuk", "Kedi", "Uzun tüylü beyaz", 102, "Dişi", "Pencere kenarında uyumayı seviyor ve sakin bir ev arıyor."),
    ("Duman", "Kedi", "British Shorthair", 36, "Erkek", "Rutinlerine bağlı, oyun saatinde yumuşak topları kovalıyor."),
    ("Bal", "Köpek", "Golden Retriever", 6, "Dişi", "Temel tasma eğitimine yeni başladı. Bol oyun ve ilgi istiyor."),
    ("Atlas", "Köpek", "Siyah Labrador", 68, "Erkek", "Düzenli yürüyüşlere alışkın ve ödülle komut öğreniyor."),
    ("Kestane", "Köpek", "Melez", 20, "Dişi", "Yeni insanlarla yavaş tanışmayı ve açık havada keşif yapmayı seviyor."),
    ("Çakıl", "Köpek", "Jack Russell Terrier", 32, "Erkek", "Hareketli, oyun oynamayı seviyor ve günlük yürüyüş istiyor."),
    ("Çizgi", "Kedi", "Gri tekir", 10, "Dişi", "Tırmalama direğine alışkın, meraklı ve oyuncu."),
    ("Gece", "Kedi", "Siyah kısa tüylü", 25, "Erkek", "Yeşil gözlü ve sakin. Gürültüsüz bir ortama daha kolay alışıyor."),
    ("Boncuk", "Kedi", "Üç renkli", 44, "Dişi", "İnsanlarla vakit geçirmeyi ve yüksek raflardan etrafı izlemeyi seviyor."),
    ("Fındık", "Köpek", "Dachshund", 108, "Erkek", "Kısa, sakin yürüyüşleri ve güneşte dinlenmeyi tercih ediyor."),
    ("Bulut", "Köpek", "Çoban köpeği melezi", 51, "Erkek", "Geniş alanlarda rahat ediyor ve düzenli egzersize alışkın."),
    ("Misket", "Tavşan", "Gri beyaz lop", 16, "Dişi", "Güvenli bir alanda gezmeye ve saklanma kutusuna alışkın."),
    ("Kakao", "Tavşan", "Benekli kahverengi", 27, "Erkek", "Sessiz bir ortamda insanlara yaklaşıyor ve tünellerde dolaşıyor."),
    ("Limon", "Kuş", "Sarı yeşil muhabbet kuşu", 14, "Erkek", "Dallarda tırmanmayı seviyor. İnsan sesine merakla tepki veriyor."),
    ("Maviş", "Kuş", "Mavi beyaz muhabbet kuşu", 20, "Dişi", "Sakin seslere alışkın ve oyuncaklarla vakit geçiriyor."),
    ("Lokum", "Ginepig", "Turuncu beyaz kısa tüylü", 11, "Dişi", "Saklanma alanı olan geniş bir yuva ve sakin bir ortam arıyor."),
]


def prepare_demo() -> bool:
    initialize_database()
    with SessionLocal.begin() as db:
        if db.scalar(select(User.id).limit(1)) is not None:
            return False

        users = [
            User(
                full_name=name, email=f"{slug}@example.com", phone=f"0500000000{index}",
                hashed_password=get_password_hash(DEMO_PASSWORD),
                role=UserRole.ADMIN if index == 1 else UserRole.USER, is_verified=True,
            )
            for index, (name, slug) in enumerate(PROFILES, start=1)
        ]
        db.add_all(users)
        db.flush()
        pets = [
            Pet(
                name=name, species=species, breed=breed, age_months=age, gender=gender,
                description=description, image_url=f"demo/pet-{index:02}.jpg",
                is_adopted=index in (3, 12, 17), owner_id=users[(index - 1) % len(users)].id,
            )
            for index, (name, species, breed, age, gender, description) in enumerate(PETS, start=1)
        ]
        private_pet = Pet(name="Yumoş", species="Kedi", breed="Tekir", age_months=30, gender="Dişi",
                          description="Pencere önünde güneşlenmeyi, tüy oyuncağını ve sessiz köşeleri seviyor.",
                          image_url="personal/cat.jpg", is_private=True, owner_id=users[4].id)
        db.add_all([*pets, private_pet])
        db.flush()
        add_applications(db, pets, users)
        add_vaccines(db, [*pets, private_pet])

    with SessionLocal() as db:
        run_vaccine_status_check(db)
    return True


def add_applications(db, pets, users):
    examples = (
        (0, 1, True, "Apartman", False, 3, 3900, ApplicationStatus.PENDING),
        (0, 2, False, "Apartman", False, 8, 1800, ApplicationStatus.REVIEWING),
        (0, 3, True, "Müstakil", True, 2, 5100, ApplicationStatus.PENDING),
        (4, 3, True, "Müstakil", True, 4, 4800, ApplicationStatus.PENDING),
        (4, 5, False, "Apartman", False, 7, 3000, ApplicationStatus.PENDING),
        (2, 2, True, "Apartman", False, 3, 3500, ApplicationStatus.APPROVED),
        (2, 0, False, "Apartman", False, 6, 2000, ApplicationStatus.REJECTED),
        (11, 5, True, "Müstakil", True, 3, 4200, ApplicationStatus.APPROVED),
    )
    for pet_index, user_index, experienced, home, garden, hours, budget, status in examples:
        pet = pets[pet_index]
        db.add(AdoptionApplication(
            pet_id=pet.id, user_id=users[user_index].id, has_previous_pet_experience=experienced,
            home_type=home, has_garden=garden, daily_alone_hours=hours, monthly_budget_allocated=budget,
            eligibility_score=calculate_eligibility_score(experienced, home, garden, hours, budget, pet.species),
            status=status,
        ))


def add_vaccines(db, pets):
    today = date.today()
    for index, pet in enumerate(pets):
        due_soon = index % 7 + 1
        for name, category, days, done in health_examples(pet.species, pet.age_months, due_soon):
            day = today + timedelta(days=days)
            status = (VaccinationStatus.COMPLETED if done else
                      VaccinationStatus.OVERDUE if days < 0 else VaccinationStatus.UPCOMING)
            db.add(VaccineSchedule(pet_id=pet.id, vaccine_name=name, category=category, due_date=day,
                                   administered_date=day if done else None, status=status))


def health_examples(species: str, age_months: int, due_soon: int):
    """Kurgusal sunum kayıtları. Tarihler klinik aralıkları temsil etmez."""
    if species in {"Kedi", "Köpek"}:
        vaccine = "Kedi Karma Aşısı" if species == "Kedi" else "Köpek Karma Aşısı"
        if age_months < 12:
            vaccine += " · Yavru Serisi"
        visit = "İleri Yaş Genel Muayenesi" if age_months >= 84 else "Genel Veteriner Muayenesi"
        return (
            (vaccine, "vaccination", -35 if age_months < 12 else -160, True),
            ("Kuduz Aşısı", "vaccination", -24 if age_months < 12 else -111, True),
            ("İç Parazit Uygulaması", "parasite", -24, True),
            ("Dış Parazit Uygulaması", "parasite", due_soon, False),
            (visit, "checkup", -4 if age_months >= 84 else 19, False),
        )
    if species == "Tavşan":
        return (("RHDV-2 Aşı Kaydı", "vaccination", -60, True),
                ("Diş ve Ağız Muayenesi", "checkup", due_soon, False),
                ("Kilo ve Beslenme Değerlendirmesi", "checkup", 15, False))
    if species == "Kuş":
        return (("Kuş Sağlığı Muayenesi", "checkup", -57, True),
                ("Tüy, Gaga ve Tırnak Kontrolü", "checkup", due_soon, False),
                ("Dışkı İncelemesi", "checkup", 20, False))
    return (("Kilo ve Beslenme Kontrolü", "checkup", -29, True),
            ("Diş ve Cilt Muayenesi", "checkup", due_soon, False))


if __name__ == "__main__":
    print("Demo verileri hazırlandı." if prepare_demo() else "Demo veritabanı zaten hazır.")
