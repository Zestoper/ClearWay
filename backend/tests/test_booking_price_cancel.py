"""결제 금액은 서버가 정하고, 취소는 동시에 눌러도 한 번만 처리되는지 확인한다."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from fastapi.testclient import TestClient

from app.core.security import create_access_token
from app.main import app
from app.models.booking import Booking
from app.models.flight import Flight
from app.models.user import User
from tests.test_booking_seats import book, client, economy_left, make_flight  # noqa: F401


@pytest.fixture
def member(db):
    user = User(name="테스트", email="user@example.com", hashed_password="x")
    db.add(user)
    db.commit()
    return user.id, {"Authorization": f"Bearer {create_access_token({'sub': str(user.id)})}"}


def at_once(*calls) -> list[int]:
    """여러 요청을 정확히 동시에 보내고 응답 코드를 돌려준다."""
    barrier = Barrier(len(calls))

    def _one(call) -> int:
        with TestClient(app) as http:
            barrier.wait()
            return call(http).status_code

    with ThreadPoolExecutor(len(calls)) as pool:
        return list(pool.map(_one, calls))


@pytest.mark.parametrize("sent", [-199_000, 0, 999_999])
def test_client_cannot_change_price(make_flight, sent):  # noqa: F811
    flight_id = make_flight(economy_price=200_000)
    res = client.post("/api/v1/bookings", json={
        "flight_id": flight_id, "fare_class": "economy", "seat_number": "20B", "seat_surcharge": sent,
        "passenger_name_ko": "TEST USER", "passenger_last_name_en": "USER",
        "passport_no": "M12345678", "email": "test@example.com", "phone": "010-0000-0000",
    })
    assert res.status_code == 201
    assert float(res.json()["price"]) == 200_000


@pytest.mark.parametrize("fare_class, seat, surcharge", [
    ("economy", "20B", 0),
    ("economy", "5C", 15_000),    # 앞쪽 선호 좌석
    ("economy", "10A", 15_000),   # 창가 선호 좌석
    ("economy", "10B", 0),
    ("economy", "15A", 10_000),   # 비상구
    ("business", "3F", 15_000),
    ("business", "3B", 0),
    ("economy", None, 0),
])
def test_server_adds_seat_surcharge(make_flight, fare_class, seat, surcharge):  # noqa: F811
    flight_id = make_flight(economy_price=200_000, business_price=600_000)
    base = 200_000 if fare_class == "economy" else 600_000
    assert float(book(flight_id, seat, fare_class).json()["price"]) == base + surcharge


@pytest.mark.parametrize("fare_class, seat", [
    ("economy", "31A"), ("economy", "0A"), ("economy", "10G"), ("business", "9A"), ("economy", "A1"),
])
def test_unknown_seat_is_rejected(db, make_flight, fare_class, seat):  # noqa: F811
    assert book(make_flight(), seat, fare_class).status_code == 400
    assert db.query(Booking).count() == 0


def test_unknown_fare_class_is_rejected(make_flight):  # noqa: F811
    assert book(make_flight(), "10A", "first").status_code == 422


def test_cancel_at_once_returns_one_seat(db, make_flight, member):  # noqa: F811
    user_id, headers = member
    flight_id = make_flight()
    ref = book(flight_id, "20B", headers=headers).json()["booking_ref"]

    codes = at_once(*[lambda http: http.post(f"/api/v1/bookings/{ref}/cancel", headers=headers)] * 6)

    assert sorted(codes) == [200] + [400] * 5
    assert economy_left(db, flight_id) == 120
    assert db.get(User, user_id).miles == 0


def test_cancel_and_book_at_once_keeps_seat_count(db, make_flight, member):  # noqa: F811
    """취소와 예약이 겹쳐도 남은 좌석 수 = 전체 - 유효한 예약 수."""
    _, headers = member
    flight_id = make_flight()
    refs = [book(flight_id, f"{row}B", headers=headers).json()["booking_ref"] for row in range(20, 25)]

    calls = [lambda http, r=r: http.post(f"/api/v1/bookings/{r}/cancel", headers=headers) for r in refs]
    calls += [lambda http, s=f"{row}C": book(flight_id, s, http=http) for row in range(20, 25)]
    codes = at_once(*calls)

    assert sorted(codes) == [200] * 5 + [201] * 5
    assert economy_left(db, flight_id) == 115
