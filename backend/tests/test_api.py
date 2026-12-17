import os
import tempfile

# Must be set before the app package is imported so the engine uses a throwaway SQLite file.
os.environ["DATABASE_URL"] = f"sqlite:///{os.path.join(tempfile.mkdtemp(), 'test.db')}"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def _first_package(client, **params):
    packages = client.get("/api/packages", params=params).json()
    assert packages, "seed data should provide packages"
    return packages[0]


def _booking_payload(package_id, travelers=2, email="traveler@example.com"):
    return {
        "package_id": package_id,
        "customer_name": "Test Traveler",
        "customer_email": email,
        "phone": "+91 98765 43210",
        "travelers": travelers,
    }


def test_booking_reduces_seats_and_cancel_restores_them(client):
    package = _first_package(client)
    before = package["seats_left"]

    created = client.post("/api/bookings", json=_booking_payload(package["id"], travelers=2))
    assert created.status_code == 201
    booking = created.json()
    assert booking["total_price"] == pytest.approx(package["price"] * 2)

    after_booking = client.get(f"/api/packages/{package['id']}").json()["seats_left"]
    assert after_booking == before - 2

    cancelled = client.post(f"/api/bookings/{booking['reference']}/cancel")
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"
    assert client.get(f"/api/packages/{package['id']}").json()["seats_left"] == before

    second_cancel = client.post(f"/api/bookings/{booking['reference']}/cancel")
    assert second_cancel.status_code == 409


def test_overbooking_is_rejected(client):
    # Choose a package with few seats so seats_left + 1 stays within the 20-traveler limit.
    package = next(p for p in client.get("/api/packages").json() if 0 < p["seats_left"] < 20)
    response = client.post(
        "/api/bookings",
        json=_booking_payload(package["id"], travelers=package["seats_left"] + 1),
    )
    assert response.status_code == 409
    assert "seat" in response.json()["detail"]


def test_sold_out_package_rejects_any_booking(client):
    sold_out = [p for p in client.get("/api/packages").json() if p["seats_left"] == 0]
    assert sold_out, "seed data includes one sold-out package"
    response = client.post("/api/bookings", json=_booking_payload(sold_out[0]["id"], travelers=1))
    assert response.status_code == 409


def test_invalid_booking_input_is_rejected(client):
    package = _first_package(client)
    response = client.post("/api/bookings", json=_booking_payload(package["id"], email="not-an-email"))
    assert response.status_code == 422


def test_bookings_lookup_is_case_insensitive_on_email(client):
    package = _first_package(client)
    client.post("/api/bookings", json=_booking_payload(package["id"], travelers=1, email="Lookup@Example.com"))

    results = client.get("/api/bookings", params={"email": "lookup@example.com"}).json()
    assert any(b["customer_email"] == "lookup@example.com" for b in results)


def test_package_filters(client):
    beach = client.get("/api/packages", params={"category": "beach"}).json()
    assert beach and all(p["category"] == "beach" for p in beach)

    cheap = client.get("/api/packages", params={"max_price": 20000}).json()
    assert cheap and all(p["price"] <= 20000 for p in cheap)

    search = client.get("/api/packages", params={"q": "goa"}).json()
    assert any(p["destination"] == "Goa" for p in search)
