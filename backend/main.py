import base64
import logging
import os
from datetime import date, datetime, timedelta
from functools import lru_cache
from typing import Optional, List, Dict, Any

import clickhouse_connect
import jwt
import requests
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import serialization
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

CLICKHOUSE_HOST = os.getenv("CLICKHOUSE_HOST", "clickhouse")
CLICKHOUSE_PORT = int(os.getenv("CLICKHOUSE_PORT", 8123))
CLICKHOUSE_USER = os.getenv("CLICKHOUSE_USER", "default")
CLICKHOUSE_PASSWORD = os.getenv("CLICKHOUSE_PASSWORD", "")
CLICKHOUSE_DATABASE = os.getenv("CLICKHOUSE_DATABASE", "default")

KEYCLOAK_URL = os.getenv("KEYCLOAK_URL", "http://keycloak:8080")
KEYCLOAK_REALM = os.getenv("KEYCLOAK_REALM", "reports-realm")
JWKS_URL = f"{KEYCLOAK_URL.rstrip('/')}/realms/{KEYCLOAK_REALM}/protocol/openid-connect/certs"

ALLOWED_ORIGINS = [
    "http://localhost:3000",
    "http://localhost:8081",
    "http://localhost:8080",
]

app = FastAPI(title="Report Service", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
)

security = HTTPBearer(auto_error=False)


class DailyStats(BaseModel):
    date: date
    total_events: int
    avg_signal_strength: float
    avg_battery_level: int
    grip_events: int
    release_events: int
    rotate_events: int
    flex_events: int
    extend_events: int

class ProsthesisInfo(BaseModel):
    prosthesis_id: str
    model: str

class UserReport(BaseModel):
    user_id: str
    username: str
    full_name: str
    email: str
    prostheses: List[ProsthesisInfo]
    daily_stats: List[DailyStats]
    summary: Dict[str, Any]
    generated_at: datetime
    period: Dict[str, Optional[date]]

@lru_cache(maxsize=1)
def get_jwks():
    try:
        response = requests.get(JWKS_URL, timeout=10)
        if response.status_code != 200:
            return None
        return response.json().get('keys', [])
    except Exception:
        return None

def convert_jwk_to_pem(jwk):
    try:
        n = int.from_bytes(base64.urlsafe_b64decode(jwk['n'] + '=='), 'big')
        e = int.from_bytes(base64.urlsafe_b64decode(jwk['e'] + '=='), 'big')

        from cryptography.hazmat.primitives.asymmetric import rsa
        public_numbers = rsa.RSAPublicNumbers(e, n)
        public_key = public_numbers.public_key(backend=default_backend())

        return public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        )
    except Exception:
        return None

def verify_token_manual(token):
    try:
        header = jwt.get_unverified_header(token)
        kid = header.get('kid')
        if not kid:
            return None

        jwks_keys = get_jwks()
        if not jwks_keys:
            return None

        matching_key = None
        for key in jwks_keys:
            if key.get('kid') == kid:
                matching_key = key
                break

        if not matching_key:
            return None

        pem_key = convert_jwk_to_pem(matching_key)
        if not pem_key:
            return None

        try:
            payload = jwt.decode(
                token,
                pem_key,
                algorithms=["RS256"],
                audience="reports-api",
                options={"verify_exp": True}
            )
            return payload
        except jwt.InvalidTokenError:
            return None
    except Exception:
        return None

def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = verify_token_manual(credentials.credentials)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload['user_id'] = payload.get('preferred_username')
    if not payload['user_id']:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token missing username",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return payload

def get_clickhouse_client():
    try:
        return clickhouse_connect.get_client(
            host=CLICKHOUSE_HOST,
            port=CLICKHOUSE_PORT,
            username=CLICKHOUSE_USER,
            password=CLICKHOUSE_PASSWORD,
            database=CLICKHOUSE_DATABASE,
            connect_timeout=30
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="ClickHouse connection error"
        )

@app.get("/health")
async def health():
    return {"status": "healthy", "service": "report-service"}

@app.get("/reports", response_model=UserReport)
async def get_report(
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        user_payload: dict = Depends(verify_token)
):
    try:
        username = user_payload.get('preferred_username') or user_payload.get('user_id')
        if not username:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token: missing username"
            )

        if not end_date:
            end_date = date.today() - timedelta(days=1)
        if not start_date:
            start_date = end_date - timedelta(days=30)

        if start_date >= date.today():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot request data for today"
            )

        client = get_clickhouse_client()

        check_query = "SELECT COUNT(*) FROM report_mart WHERE user_id = %(username)s LIMIT 1"
        check_result = client.query(check_query, parameters={'username': username})
        if not check_result.result_rows or check_result.result_rows[0][0] == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No data found for user {username}"
            )

        user_info_query = "SELECT user_id, full_name, email FROM report_mart WHERE user_id = %(username)s LIMIT 1"
        user_info = client.query(user_info_query, parameters={'username': username})
        user_info_row = user_info.result_rows[0]

        prostheses_query = "SELECT prosthesis_id, prosthesis_model FROM report_mart WHERE user_id = %(username)s"
        prostheses = client.query(prostheses_query, parameters={'username': username})

        stats_query = """
        SELECT date, total_events, avg_signal_strength, avg_battery_level,
               grip_events, release_events, rotate_events, flex_events, extend_events
        FROM report_mart
        WHERE user_id = %(username)s AND date BETWEEN %(start_date)s AND %(end_date)s
        ORDER BY date DESC
        """
        daily_stats = client.query(stats_query, parameters={
            'username': username,
            'start_date': start_date,
            'end_date': end_date
        })

        if not daily_stats.result_rows:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No data for period {start_date} to {end_date}"
            )

        summary_query = """
        SELECT SUM(total_events), AVG(avg_signal_strength), AVG(avg_battery_level),
               SUM(grip_events), SUM(release_events), SUM(rotate_events),
               SUM(flex_events), SUM(extend_events), COUNT(DISTINCT date)
        FROM report_mart
        WHERE user_id = %(username)s AND date BETWEEN %(start_date)s AND %(end_date)s
        """
        summary_result = client.query(summary_query, parameters={
            'username': username,
            'start_date': start_date,
            'end_date': end_date
        })
        summary_row = summary_result.result_rows[0]

        return UserReport(
            user_id=user_payload.get('sub', ''),
            username=username,
            full_name=user_info_row[1],
            email=user_info_row[2],
            prostheses=[
                ProsthesisInfo(prosthesis_id=p[0], model=p[1])
                for p in prostheses.result_rows
            ],
            daily_stats=[
                DailyStats(
                    date=stat[0],
                    total_events=stat[1],
                    avg_signal_strength=round(stat[2], 2),
                    avg_battery_level=round(stat[3]),
                    grip_events=stat[4],
                    release_events=stat[5],
                    rotate_events=stat[6],
                    flex_events=stat[7],
                    extend_events=stat[8]
                )
                for stat in daily_stats.result_rows
            ],
            summary={
                "total_events": summary_row[0] or 0,
                "avg_signal_strength": round(summary_row[1], 2) if summary_row[1] else 0,
                "avg_battery_level": round(summary_row[2], 1) if summary_row[2] else 0,
                "grip_events": summary_row[3] or 0,
                "release_events": summary_row[4] or 0,
                "rotate_events": summary_row[5] or 0,
                "flex_events": summary_row[6] or 0,
                "extend_events": summary_row[7] or 0,
                "days_active": summary_row[8] or 0,
                "avg_events_per_day": round((summary_row[0] or 0) / (summary_row[8] or 1), 1) if summary_row[8] else 0
            },
            generated_at=datetime.now(),
            period={"start_date": start_date, "end_date": end_date}
        )

    except HTTPException:
        raise
    except Exception as e:
        print(f"ERROR: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )

@app.options("/reports")
async def options_reports():
    return {"message": "OK"}
