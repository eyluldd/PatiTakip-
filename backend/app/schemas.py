"""
PatiTakip - Pydantic Veri Doğrulama ve Aktarım Şemaları (DTO)
Kullanıcı, Hayvan (İlan) ve Sahiplendirme Başvurusu şemaları burada yer alır.
"""

from datetime import datetime, date
import re
import unicodedata
from typing import Literal, Optional
from pydantic import AliasPath, BaseModel, EmailStr, Field, field_validator, model_validator
from app.models import ApplicationStatus, UserRole, VaccinationStatus


# -------------------------------------------------------------
# 1. KULLANICI ŞEMALARI (Auth)
# -------------------------------------------------------------
class UserCreate(BaseModel):
    full_name: str
    email: EmailStr
    phone: str = Field(max_length=25)
    password: str

    @field_validator("full_name")
    def validate_full_name(cls, v: str) -> str:
        """İsim alanında rakam veya anlamsız sembol bulunmasını engeller."""
        clean_name = v.strip()
        if len(clean_name) < 3:
            raise ValueError("Ad Soyad en az 3 karakter olmalıdır.")
        if re.search(r"\d", clean_name):
            raise ValueError("Ad Soyad alanına rakam girilemez.")
        return clean_name

    @field_validator("phone")
    def validate_phone(cls, v: str) -> str:
        """Telefon numarasının sadece rakam ve standart formatta olmasını sağlar."""
        clean_phone = re.sub(r"[\s\-\(\)]", "", v)
        if not re.fullmatch(r"(?:0|\+90)?5[0-9]{9}", clean_phone):
            raise ValueError("Geçerli bir Türkiye cep telefonu giriniz (Örn: 05xxxxxxxxx).")
        return "0" + clean_phone[-10:]

    @field_validator("password")
    def validate_password(cls, v: str) -> str:
        """Yeni parolalarda uzunluk ve karakter koşullarını denetler."""
        has_symbol = any(unicodedata.category(char).startswith(("P", "S")) for char in v)
        if len(v) < 8 or not any(char.isupper() for char in v) or not any(char.islower() for char in v) or not has_symbol:
            raise ValueError("Parola en az 8 karakter, bir büyük harf, bir küçük harf ve bir özel karakter içermelidir.")
        if len(v.encode("utf-8")) > 72:
            raise ValueError("Parola en fazla 72 UTF-8 baytı olabilir.")
        return v


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: int
    full_name: str
    email: str
    phone: str
    role: UserRole
    is_verified: bool

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str


# -------------------------------------------------------------
# 2. HAYVAN / İLAN ŞEMALARI (Pets)
# -------------------------------------------------------------
class PetCreate(BaseModel):
    name: str = Field(max_length=50)
    species: str = Field(max_length=30)
    breed: str = Field(max_length=50)
    age_months: int
    gender: str        # Erkek / Dişi
    description: str = Field(default="", max_length=1500)
    image_url: Optional[str] = Field(default=None, max_length=255)
    is_private: bool = False

    @model_validator(mode="after")
    def validate_description(self):
        self.description = self.description.strip()
        if not self.is_private and not self.description:
            raise ValueError("İlan açıklaması boş olamaz.")
        return self

    @field_validator("name", "species", "breed")
    def validate_text_fields(cls, v: str) -> str:
        """İsim, tür ve ırk alanlarının boş veya sadece rakam olmasını engeller."""
        clean_val = v.strip()
        if len(clean_val) < 2:
            raise ValueError("Bu alan en az 2 karakter olmalıdır.")
        if clean_val.isdigit():
            raise ValueError("Metin alanına yalnızca rakam girilemez.")
        return clean_val

    @field_validator("age_months")
    def validate_age(cls, v: int) -> int:
        """Yaş bilgisinin mantıklı aralıkta (0 - 300 ay) olmasını sağlar."""
        if v < 0 or v > 300:
            raise ValueError("Hayvan yaşı 0 ile 300 ay arasında olmalıdır.")
        return v

    @field_validator("gender")
    def validate_gender(cls, v: str) -> str:
        """Cinsiyet alanını standartlaştırır."""
        clean_gender = v.strip().capitalize()
        if clean_gender not in ["Erkek", "Dişi"]:
            raise ValueError("Cinsiyet yalnızca 'Erkek' veya 'Dişi' olabilir.")
        return clean_gender


class PetUpdate(BaseModel):
    name: Optional[str] = None
    species: Optional[str] = None
    breed: Optional[str] = None
    age_months: Optional[int] = None
    gender: Optional[str] = None
    description: Optional[str] = None
    image_url: Optional[str] = None


class PetResponse(BaseModel):
    id: int
    name: str
    species: str
    breed: str
    age_months: int
    gender: str
    description: str
    image_url: Optional[str]
    is_adopted: bool
    is_private: bool = False
    owner_id: Optional[int]

    class Config:
        from_attributes = True


# -------------------------------------------------------------
# 3. SAHİPLENDİRME BAŞVURUSU ŞEMALARI (Adoption Applications)
# -------------------------------------------------------------
class ApplicationCreate(BaseModel):
    pet_id: int
    has_previous_pet_experience: bool
    home_type: str                     # "Müstakil" veya "Apartman"
    has_garden: bool
    daily_alone_hours: int
    monthly_budget_allocated: float = Field(allow_inf_nan=False)
    additional_notes: Optional[str] = Field(default=None, max_length=1000)

    @field_validator("home_type")
    def validate_home_type(cls, v: str) -> str:
        """Konut tipinin standart değerlerden biri olmasını sağlar."""
        clean_val = v.strip().capitalize()
        if clean_val not in ["Müstakil", "Apartman"]:
            raise ValueError("Konut tipi yalnızca 'Müstakil' veya 'Apartman' olabilir.")
        return clean_val

    @field_validator("daily_alone_hours")
    def validate_alone_hours(cls, v: int) -> int:
        """Hayvanın evde tek kalacağı sürenin mantıklı aralıkta olmasını denetler."""
        if v < 0 or v > 24:
            raise ValueError("Günlük yalnız kalma süresi 0 ile 24 saat arasında olmalıdır.")
        return v

    @field_validator("monthly_budget_allocated")
    def validate_budget(cls, v: float) -> float:
        """Aylık bütçeye negatif değer girilmesini engeller."""
        if v < 0:
            raise ValueError("Aylık ayrılan bütçe negatif olamaz.")
        return v


class ApplicationStatusUpdate(BaseModel):
    status: ApplicationStatus


class ApplicationResponse(BaseModel):
    id: int
    user_id: int
    pet_id: int
    has_previous_pet_experience: bool
    home_type: str
    has_garden: bool
    daily_alone_hours: int
    monthly_budget_allocated: float
    additional_notes: Optional[str]
    eligibility_score: float
    score_breakdown: Optional[dict[str, float]] = None
    status: ApplicationStatus
    applied_at: datetime

    class Config:
        from_attributes = True


class IncomingApplicationResponse(ApplicationResponse):
    applicant_name: Optional[str] = Field(default=None, validation_alias=AliasPath("applicant", "full_name"))


# -------------------------------------------------------------
# 4. DİJİTAL AŞI KARNESİ ŞEMALARI (Vaccine Schedules)
# -------------------------------------------------------------
HealthCategory = Literal["vaccination", "parasite", "checkup"]


class VaccineCreate(BaseModel):
    pet_id: int
    vaccine_name: str = Field(max_length=100)
    category: HealthCategory = "vaccination"
    due_date: date

    @field_validator("vaccine_name")
    def validate_vaccine_name(cls, v: str) -> str:
        clean_val = v.strip()
        if len(clean_val) < 2:
            raise ValueError("Aşı adı en az 2 karakter olmalıdır.")
        return clean_val


class VaccineComplete(BaseModel):
    administered_date: Optional[date] = None  # Boş gönderilirse bugünün tarihi atanır

    @field_validator("administered_date")
    def validate_administered_date(cls, value: Optional[date]) -> Optional[date]:
        if value is not None and value > date.today():
            raise ValueError("Uygulama tarihi gelecekte olamaz.")
        return value


class VaccineResponse(BaseModel):
    id: int
    pet_id: int
    vaccine_name: str
    category: HealthCategory
    due_date: date
    administered_date: Optional[date]
    status: VaccinationStatus
    reminder_sent: bool

    class Config:
        from_attributes = True


class VaccineNotification(BaseModel):
    id: int
    pet_id: int
    pet_name: str
    vaccine_name: str
    category: HealthCategory
    due_date: date
