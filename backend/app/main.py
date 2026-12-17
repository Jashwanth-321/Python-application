import secrets
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from .database import Base, SessionLocal, engine, get_db
from .models import Booking, Package
from .schemas import BookingCreate, BookingOut, PackageOut
from .seed import seed_if_empty


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_if_empty(db)
    yield


app = FastAPI(title="Wanderlust Travels API", version="1.0.0", lifespan=lifespan)


def to_booking_out(booking: Booking) -> BookingOut:
    return BookingOut(
        id=booking.id,
        reference=booking.reference,
        package_id=booking.package_id,
        package_title=booking.package.title,
        customer_name=booking.customer_name,
        customer_email=booking.customer_email,
        phone=booking.phone,
        travelers=booking.travelers,
        total_price=booking.total_price,
        status=booking.status,
        created_at=booking.created_at,
    )


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/packages", response_model=list[PackageOut])
def list_packages(
    q: str | None = Query(default=None, max_length=100),
    category: str | None = Query(default=None, max_length=40),
    max_price: float | None = Query(default=None, ge=0),
    db: Session = Depends(get_db),
):
    stmt = select(Package).order_by(Package.start_date, Package.id)
    if q and q.strip():
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(Package.title.ilike(pattern), Package.destination.ilike(pattern), Package.country.ilike(pattern))
        )
    if category:
        stmt = stmt.where(Package.category == category)
    if max_price is not None:
        stmt = stmt.where(Package.price <= max_price)
    return db.scalars(stmt).all()


@app.get("/api/packages/{package_id}", response_model=PackageOut)
def get_package(package_id: int, db: Session = Depends(get_db)):
    package = db.get(Package, package_id)
    if package is None:
        raise HTTPException(status_code=404, detail="Package not found")
    return package


@app.post("/api/bookings", response_model=BookingOut, status_code=201)
def create_booking(payload: BookingCreate, db: Session = Depends(get_db)):
    # Lock the package row so two bookings can't oversell the last seats (no-op on SQLite).
    package = db.scalar(select(Package).where(Package.id == payload.package_id).with_for_update())
    if package is None:
        raise HTTPException(status_code=404, detail="Package not found")
    if package.seats_left < payload.travelers:
        raise HTTPException(
            status_code=409,
            detail=f"Only {package.seats_left} seat(s) left for this package",
        )

    package.seats_left -= payload.travelers
    booking = Booking(
        reference=secrets.token_hex(5).upper(),
        package=package,
        customer_name=payload.customer_name.strip(),
        customer_email=payload.customer_email.strip().lower(),
        phone=payload.phone.strip(),
        travelers=payload.travelers,
        total_price=package.price * payload.travelers,
    )
    db.add(booking)
    db.commit()
    db.refresh(booking)
    return to_booking_out(booking)


@app.get("/api/bookings", response_model=list[BookingOut])
def list_bookings(
    email: str = Query(min_length=5, max_length=254),
    db: Session = Depends(get_db),
):
    stmt = (
        select(Booking)
        .where(Booking.customer_email == email.strip().lower())
        .order_by(Booking.created_at.desc(), Booking.id.desc())
    )
    return [to_booking_out(b) for b in db.scalars(stmt).all()]


@app.post("/api/bookings/{reference}/cancel", response_model=BookingOut)
def cancel_booking(reference: str, db: Session = Depends(get_db)):
    booking = db.scalar(select(Booking).where(Booking.reference == reference).with_for_update())
    if booking is None:
        raise HTTPException(status_code=404, detail="Booking not found")
    if booking.status == "cancelled":
        raise HTTPException(status_code=409, detail="Booking is already cancelled")

    booking.status = "cancelled"
    booking.package.seats_left += booking.travelers
    db.commit()
    db.refresh(booking)
    return to_booking_out(booking)
