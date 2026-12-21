from pydantic_settings import BaseSettings
from typing import List

class Settings(BaseSettings):
    PROJECT_NAME: str = "CLEARWAY"
    DATABASE_URL: str = "postgresql://localhost:5432/clearway"  # 비밀번호는 .env에만 둔다
    SECRET_KEY: str = ""  # 반드시 .env / 배포 환경변수로 설정 (코드에 기본값을 두면 누구나 토큰을 위조할 수 있다)
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    ALLOWED_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:5173", "http://localhost:5174"]
    ALLOW_ALL_ORIGINS: bool = False
    FRONTEND_URL: str = "http://localhost:5173"
    # 소셜 로그인 (구글 · 카카오) — app/api/v1/endpoints/oauth.py
    BACKEND_URL: str = ""            # 이 서버 주소. 비우면 Render 주소 → http://localhost:8000 순으로 잡는다
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    KAKAO_REST_API_KEY: str = ""
    KAKAO_CLIENT_SECRET: str = ""    # 카카오 콘솔에서 Client Secret 을 '사용'으로 켰을 때만
    AI_PROVIDER: str = "groq"
    GROQ_API_KEY: str = ""
    CEREBRAS_API_KEY: str = ""
    GOOGLE_API_KEY: str = ""
    ANTHROPIC_API_KEY: str = ""
    SMTP_HOST: str = "smtp.naver.com"
    SMTP_PORT: int = 465
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_EMAIL: str = ""
    AERODATABOX_API_KEY: str = ""
    # 공공데이터포털 인증키 (한국공항공사·인천국제공항공사 운항 API 공용)
    DATA_GO_KR_SERVICE_KEY: str = ""
    # GitHub Actions가 수집 API를 호출할 때 쓰는 비밀 토큰
    FLIGHT_SYNC_TOKEN: str = ""
    # 실시세 운임 (SerpApi Google Flights) — 비어 있으면 산정가만 사용
    SERPAPI_KEY: str = ""
    SERPAPI_MONTHLY_BUDGET: int = 230   # 무료 250회 중 여유분을 남긴 월 예산
    FARE_CACHE_HOURS: int = 12          # 같은 노선·날짜 재조회 간격
    # 홈 최저가 그래프용 미리 조회가 남겨 둘 월 예산 (사용자 검색 몫)
    HOME_FARE_RESERVE: int = 60

    class Config:
        env_file = ".env"

settings = Settings()

if not settings.SECRET_KEY:
    # 환경변수가 빠져도 '알려진 키'로 돌지 않도록 임시 랜덤 키를 만든다.
    # (서버가 재시작되면 기존 로그인 토큰은 무효가 되므로 실제 운영에서는 꼭 SECRET_KEY를 설정할 것)
    import logging, secrets
    settings.SECRET_KEY = secrets.token_urlsafe(48)
    logging.getLogger(__name__).warning("SECRET_KEY가 설정되지 않아 임시 랜덤 키를 사용합니다. .env 또는 배포 환경변수에 SECRET_KEY를 설정하세요.")
