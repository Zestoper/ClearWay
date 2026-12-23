"""좌석 규칙 — 결제 금액은 화면이 보낸 값을 믿지 않고 서버가 여기 규칙으로 계산한다.

화면의 좌석 배치도(frontend BookingFlow.tsx의 getSeatType · SEAT_SURCHARGE)와 같은 규칙이다. 바꿀 때는 함께 바꾼다.
"""
import re

ROWS = {"economy": 30, "business": 8}
PREFERRED = 15_000
EMERGENCY = 10_000


def seat_surcharge(fare_class: str, seat_number: str) -> int:
    """좌석 추가 요금(원). 없는 좌석이면 ValueError."""
    match = re.fullmatch(r"([1-9]\d?)([A-F])", seat_number)
    if not match or int(match[1]) > ROWS[fare_class]:
        raise ValueError(f"없는 좌석: {seat_number}")
    row, window = int(match[1]), match[2] in "AF"

    if fare_class == "business":
        return PREFERRED if row <= 3 and window else 0
    if row in (15, 16):
        return EMERGENCY
    if row <= 5 or (row <= 10 and window):
        return PREFERRED
    return 0
