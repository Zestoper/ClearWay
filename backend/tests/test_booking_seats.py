"""같은 좌석이 두 번 예약되지 않는지 확인한다."""
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from threading import Barrier

import pytest
from fastapi.testclient import TestClient

from app.core.security import create_access_token
from app.main import app
from app.models.booking import Booking, BookingStatus
from app.models.flight import Flight
from app.models.user import User

client = TestClient(app)


@pytest.fixture
def make_flight(db):
    def _make(**kwargs) -> int:
        flight = Flight(**{
            "flight_no": "CW101",
            "from_city": "서울", "from_code": "ICN", "from_airport": "인천국제공항",
            "to_city": "도쿄", "to_code": "NRT", "to_airport": "나리타국제공항",
            "date": date.today() + timedelta(days=30),
            "depart_time": "09:00", "arrival_time": "11:30", "duration": "2h 30m",
            "economy_price": 200000, "business_price": 600000,
            "economy_seats": 120, "business_seats": 20,
            **kwargs,
        })
        db.add(flight)
        db.commit()
        return flight.id
    return _make


def book(flight_id: int, seat: str | None = "10A", fare_class: str = "economy", headers=None, http=client):
    return http.post("/api/v1/bookings", headers=headers, json={
        "flight_id": flight_id, "fare_class": fare_class, "seat_number": seat,
        "passenger_name_ko": "TEST USER", "passenger_last_name_en": "USER",
        "passport_no": "M12345678", "email": "test@example.com", "phone": "010-0000-0000",
    })


def book_at_once(flight_id: int, seats: list[str]) -> list[int]:
    """여러 명이 정확히 동시에 예약 버튼을 누른 상황. 응답 코드 목록을 돌려준다."""
    barrier = Barrier(len(seats))

    def _one(seat: str) -> int:
        with TestClient(app) as http:
            barrier.wait()
            return book(flight_id, seat, http=http).status_code

    with ThreadPoolExecutor(len(seats)) as pool:
        return list(pool.map(_one, seats))


def economy_left(db, flight_id: int) -> int:
    db.expire_all()
    return db.get(Flight, flight_id).economy_seats


def test_same_seat_is_rejected(db, make_flight):
    flight_id = make_flight()
    assert book(flight_id, "10A").status_code == 201

    second = book(flight_id, "10A")

    assert second.status_code == 409
    assert "10A" in second.json()["detail"]
    assert db.query(Booking).count() == 1
    assert economy_left(db, flight_id) == 119  # 거절된 예약이 남은 좌석 수를 줄이면 안 된다


def test_same_seat_at_once_only_one_wins(db, make_flight):
    flight_id = make_flight()

    codes = book_at_once(flight_id, ["10A"] * 8)

    assert sorted(codes) == [201] + [409] * 7
    assert db.query(Booking).count() == 1
    assert economy_left(db, flight_id) == 119


def test_last_seat_at_once_is_not_oversold(db, make_flight):
    flight_id = make_flight(economy_seats=1)

    codes = book_at_once(flight_id, [f"{row}A" for row in range(10, 18)])

    assert sorted(codes) == [201] + [400] * 7
    assert economy_left(db, flight_id) == 0


def test_cancelled_seat_can_be_booked_again(db, make_flight):
    flight_id = make_flight()
    user = User(name="테스트", email="user@example.com", hashed_password="x")
    db.add(user)
    db.commit()
    headers = {"Authorization": f"Bearer {create_access_token({'sub': str(user.id)})}"}
    ref = book(flight_id, "10A", headers=headers).json()["booking_ref"]
    assert client.post(f"/api/v1/bookings/{ref}/cancel", headers=headers).status_code == 200

    assert book(flight_id, "10A").status_code == 201
    active = db.query(Booking).filter(Booking.status != BookingStatus.cancelled).count()
    assert active == 1


def test_same_seat_number_in_other_class_or_flight_is_allowed(make_flight):
    """1A는 이코노미와 비즈니스에 모두 있고 항공편마다도 따로 있다."""
    flight_id, other_id = make_flight(), make_flight(flight_no="CW102")
    assert book(flight_id, "1A", "economy").status_code == 201
    assert book(flight_id, "1A", "business").status_code == 201
    assert book(other_id, "1A", "economy").status_code == 201


def test_bookings_without_seat_do_not_conflict(make_flight):
    flight_id = make_flight()
    assert book(flight_id, None).status_code == 201
    assert book(flight_id, None).status_code == 201
