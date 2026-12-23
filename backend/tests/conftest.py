"""테스트 공통 준비.

좌석 잠금(SELECT ... FOR UPDATE)은 SQLite에서 동작하지 않으므로 진짜 PostgreSQL로 테스트한다.
기본 주소는 이 컴퓨터의 clearway_test DB이고 TEST_DATABASE_URL로 바꿀 수 있다.
테이블을 지웠다 만들기 때문에 이름이 _test로 끝나는 DB가 아니면 실행하지 않는다.
"""
import os

TEST_DB = os.environ.get("TEST_DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/clearway_test")
if not TEST_DB.split("?")[0].endswith("_test"):
    raise RuntimeError("테스트 DB 이름은 _test로 끝나야 해요 (실제 DB 보호)")

# .env보다 환경변수가 먼저라서 app을 불러오기 전에 바꿔 두면 실제 DB에 연결되지 않는다
os.environ["DATABASE_URL"] = TEST_DB
os.environ.setdefault("SECRET_KEY", "test")

import pytest
from sqlalchemy.exc import OperationalError

import app.models  # noqa: F401  (모든 테이블 등록)
from app.db.base import Base
from app.db.database import SessionLocal, engine


@pytest.fixture(scope="session", autouse=True)
def _database():
    try:
        engine.connect().close()
    except OperationalError:
        if os.environ.get("CI"):
            raise
        pytest.skip("테스트용 PostgreSQL이 없어서 건너뜀")
    yield
    Base.metadata.drop_all(engine)


@pytest.fixture(autouse=True)
def _clean_tables(_database):
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield


@pytest.fixture
def db():
    session = SessionLocal()
    yield session
    session.close()
