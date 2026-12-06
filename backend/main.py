import os
from contextlib import asynccontextmanager
from typing import List, Optional

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

load_dotenv()

from agent import format_sse, generate_guide_sync, stream_generate_guide
from database import get_guide, init_db, list_guides
from schemas import GenerateRequest, OAuthGuide
from seed_data import SEED_GUIDES


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db(SEED_GUIDES)
    yield


app = FastAPI(
    title="OAuth Readiness & Setup Navigator API",
    description=(
        "Curated developer guide directory and 2-stage Gemini live research agent "
        "for setting up custom production OAuth 2.0 apps."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

default_origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]

frontend_url = os.getenv("FRONTEND_URL", "").strip().rstrip("/")
if frontend_url and frontend_url not in default_origins:
    default_origins.append(frontend_url)

raw_origins = os.getenv("ALLOWED_ORIGINS", "").strip()
if raw_origins == "*":
    allow_origins = ["*"]
    allow_origin_regex = None
else:
    extra_origins = [
        origin.strip().rstrip("/")
        for origin in raw_origins.split(",")
        if origin.strip()
    ]
    allow_origins = list(dict.fromkeys(default_origins + extra_origins))
    allow_origin_regex = r"^https://.*\.vercel\.app$"

app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,
    allow_origin_regex=allow_origin_regex,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health_check():
    load_dotenv(override=True)
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    return {
        "status": "ok",
        "gemini_configured": bool(api_key and api_key != "your_key_here"),
        "gemini_model": os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
        "gemini_fallback_model": os.getenv(
            "GEMINI_FALLBACK_MODEL", "gemini-3.8-flash"
        ),
    }


@app.get("/api/guides", response_model=List[OAuthGuide])
def api_list_guides(
    difficulty: Optional[str] = Query(
        default=None,
        description="Filter by difficulty: All, Easy, Moderate, Hard, Gated",
    ),
    search: Optional[str] = Query(
        default=None,
        description="Case-insensitive search across app name, category, and guide content",
    ),
):
    return list_guides(difficulty=difficulty, search=search)


@app.get("/api/guides/{slug}", response_model=OAuthGuide)
def api_get_guide(slug: str):
    guide = get_guide(slug)
    if guide is None:
        raise HTTPException(
            status_code=404, detail=f"No OAuth guide found for slug '{slug}'."
        )
    return guide


@app.post("/api/generate/stream")
@app.post("/api/guides/generate")
async def api_generate_stream(payload: GenerateRequest):
    async def event_generator():
        async for event in stream_generate_guide(
            payload.query, force_refresh=payload.force_refresh
        ):
            yield format_sse(event)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@app.post("/api/generate", response_model=OAuthGuide)
async def api_generate(payload: GenerateRequest):
    try:
        return await generate_guide_sync(
            payload.query, force_refresh=payload.force_refresh
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=500, detail=f"Unexpected generation error: {exc}"
        ) from exc
