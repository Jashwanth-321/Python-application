from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .models import Package

# (title, destination, country, category, days, price, seats_total, seats_left, starts_in_days, description)
SAMPLE_PACKAGES = [
    ("Goa Beach Escape", "Goa", "India", "beach", 4, "18500", 20, 14, 10,
     "Sun-soaked beaches, beach shacks and a sunset cruise on the Mandovi river."),
    ("Kerala Backwaters Houseboat", "Alleppey", "India", "nature", 3, "16200", 12, 9, 20,
     "Glide through palm-lined backwaters on a traditional houseboat with Kerala cuisine onboard."),
    ("Rajasthan Royal Heritage", "Jaipur", "India", "culture", 6, "32000", 12, 5, 35,
     "Forts, palaces and bazaars of the Pink City with a desert safari at Jaisalmer."),
    ("Tirupati Temple Yatra", "Tirupati", "India", "spiritual", 2, "6500", 30, 22, 7,
     "Darshan at the Venkateswara temple with comfortable stay and guided local tour."),
    ("Manali Snow Adventure", "Manali", "India", "mountain", 5, "21000", 15, 11, 45,
     "Snow point trek, river rafting and cosy evenings in the Himalayan foothills."),
    ("Nepal Everest Base Camp Trek", "Lukla", "Nepal", "adventure", 12, "95000", 10, 4, 60,
     "A guided trek to Everest Base Camp with experienced sherpas and acclimatisation days."),
    ("Bali Island Retreat", "Ubud", "Indonesia", "beach", 7, "58000", 10, 8, 30,
     "Rice terraces, temple visits, surf lessons and spa days in Bali."),
    ("Dubai Skyline Getaway", "Dubai", "UAE", "city", 5, "98000", 14, 10, 25,
     "Burj Khalifa, desert dune safari and a dhow cruise along the Dubai Marina."),
    ("Maldives Overwater Stay", "Male", "Maldives", "beach", 5, "120000", 8, 8, 90,
     "Private overwater villa with snorkelling, sunset dolphin cruise and island hopping."),
    ("Paris City of Lights", "Paris", "France", "city", 6, "145000", 8, 3, 75,
     "Eiffel Tower, Louvre and a Seine river cruise with a day trip to Versailles."),
    ("Swiss Alps Explorer", "Interlaken", "Switzerland", "mountain", 8, "189000", 6, 6, 120,
     "Scenic train rides, Jungfraujoch summit and lake cruises across the Swiss Alps."),
    ("Kyoto Cherry Blossom Tour", "Kyoto", "Japan", "culture", 9, "165000", 10, 0, 100,
     "Ancient temples, geisha districts and cherry blossoms in full bloom."),
]


def seed_if_empty(db: Session) -> None:
    if db.scalar(select(func.count()).select_from(Package)) > 0:
        return

    today = date.today()
    db.add_all(
        Package(
            title=title,
            destination=destination,
            country=country,
            category=category,
            duration_days=days,
            price=Decimal(price),
            seats_total=total,
            seats_left=left,
            start_date=today + timedelta(days=offset),
            description=description,
        )
        for title, destination, country, category, days, price, total, left, offset, description in SAMPLE_PACKAGES
    )
    db.commit()
