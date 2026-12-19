"""
PatiTakip - Ağırlıklı Uygunluk Puanlama Motoru (Karar Algoritması)
Adayın beyanını proje için belirlenen dört ölçütle puanlar.
"""


def calculate_eligibility_score(
    has_previous_pet_experience: bool,
    home_type: str,
    has_garden: bool,
    daily_alone_hours: int,
    monthly_budget_allocated: float,
    species: str
) -> float:
    return round(sum(eligibility_breakdown(
        has_previous_pet_experience, home_type, has_garden, daily_alone_hours,
        monthly_budget_allocated, species,
    ).values()), 2)


def eligibility_breakdown(
    has_previous_pet_experience: bool,
    home_type: str,
    has_garden: bool,
    daily_alone_hours: int,
    monthly_budget_allocated: float,
    species: str,
) -> dict[str, float]:
    """
    Kriter Ağırlıkları (Toplam 100 Puan):
    1. Evcil Hayvan Bakım Deneyimi : 25 Puan
    2. Yaşam Alanı ve Bahçe Durumu : 25 Puan (Tür bazlı dinamik ağırlık)
    3. Günlük Yalnız Kalma Süresi  : 25 Puan
    4. Aylık Bakım/Sağlık Bütçesi  : 25 Puan
    """
    experience = 25.0 if has_previous_pet_experience else 10.0

    # 2. Konut ve Bahçe Uygunluğu (Max 25)
    clean_home = home_type.strip().lower()
    clean_species = species.strip().lower()

    if "müstakil" in clean_home and has_garden:
        housing = 25.0
    elif has_garden:
        housing = 20.0
    elif "apartman" in clean_home:
        housing = 18.0 if clean_species in ["kedi", "kuş"] else 12.0
    else:
        housing = 10.0

    # 3. Günlük Yalnız Kalma Süresi (Max 25 - Az yalnız kalması avantajdır)
    if daily_alone_hours <= 3:
        alone_time = 25.0
    elif daily_alone_hours <= 6:
        alone_time = 18.0
    elif daily_alone_hours <= 9:
        alone_time = 10.0
    else:
        alone_time = 3.0

    # 4. Aylık Ayrılan Bütçe (Max 25 - Mama, kum ve rutin veteriner giderleri)
    if monthly_budget_allocated >= 3000:
        budget = 25.0
    elif monthly_budget_allocated >= 1500:
        budget = 18.0
    elif monthly_budget_allocated >= 750:
        budget = 10.0
    else:
        budget = 4.0

    return {"experience": experience, "housing": housing, "alone_time": alone_time, "budget": budget}
