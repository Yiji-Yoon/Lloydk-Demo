# backend/main.py (42)

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
import os
import httpx

from onboarding.main import app as onboarding_app

# ✅ 로컬/서버 모두 대응 가능하게 env로 빼두는 걸 추천
BACKEND41_BASE = os.getenv("BACKEND41_BASE", "http://192.168.123.41:8000")

root_app = FastAPI(title="Unified Backend")

# ✅ onboarding 아래로
root_app.mount("/onboarding", onboarding_app)

# 🔒 CORS는 42에서만
origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://192.168.123.42:5173",
]
root_app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ✅ /api/* 요청은 41로 프록시
@root_app.api_route("/api/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"])
async def proxy_to_41(path: str, request: Request):
    url = f"{BACKEND41_BASE}/api/{path}"

    headers = dict(request.headers)
    headers.pop("host", None)

    body = await request.body()

    async with httpx.AsyncClient(timeout=60) as client:
        resp = await client.request(
            method=request.method,
            url=url,
            params=dict(request.query_params),
            content=body,
            headers=headers,
        )

    excluded = {
        "content-encoding", "transfer-encoding", "connection", "keep-alive",
        "proxy-authenticate", "proxy-authorization", "te", "trailers", "upgrade"
    }

    return Response(
        content=resp.content,
        status_code=resp.status_code,
        headers={k: v for k, v in resp.headers.items() if k.lower() not in excluded},
        media_type=resp.headers.get("content-type"),
    )

@root_app.get("/")
def read_root():
    return {"message": "여기는 통합 백엔드 서버입니다!"}
