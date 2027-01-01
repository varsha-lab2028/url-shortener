from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import RedirectResponse, FileResponse
from pydantic import BaseModel

from app import db, service 

from pathlib import Path
from fastapi.staticfiles import StaticFiles

@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init_db()
    yield


app = FastAPI(
    title="URL Shortener API",
    lifespan=lifespan
)

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

app.mount(
    "/static",
    StaticFiles(directory=FRONTEND_DIR),
    name="static"
)

#homepage endpoint
@app.get("/", include_in_schema=False)
def home():
    return FileResponse(
        FRONTEND_DIR / "index.html"
    )

# Pydantic models 
class ShortenRequest(BaseModel):
    url: str

class ShortenResponse(BaseModel):
    code: str
    short_url: str
    created: bool

class StatsResponse(BaseModel):
    code: str
    original_url: str
    clicks: int
    created_at: str

#implementing POST /shorten
@app.post(
    "/shorten",
    response_model=ShortenResponse,
    status_code=201,
    responses={
        200: {"model": ShortenResponse},
        503: {"description": "Code generation failed"}
    }
)

def shorten_url(
    payload: ShortenRequest,
    request: Request,
    response: Response
):
    try:
        code, created = service.shorten(payload.url)

    except ValueError as e:
        raise HTTPException(
            status_code=422,
            detail=str(e)
        )

    except service.CodeGenerationError as e:
        raise HTTPException(
            status_code=503,
            detail=str(e)
        )

    if not created:
        response.status_code = 200

    short_url = str(
        request.url_for("redirect_url", code=code)
    )

    return {
        "code": code,
        "short_url": short_url,
        "created": created
    }

# implementing GET /stats/{code}
@app.get(
    "/stats/{code}",
    response_model=StatsResponse
)
def get_stats(code: str):

    record = db.get_by_code(code)

    if record is None:
        raise HTTPException(
            status_code=404,
            detail="Short code not found"
        )

    return dict(record)

# implementing GET /{code}
@app.get(
    "/{code}",
    name="redirect_url",
    response_class=RedirectResponse,
    status_code=302
)
def redirect_url(code: str):

    record = db.get_by_code(code)

    if record is None:
        raise HTTPException(
            status_code=404,
            detail="Short code not found"
        )

    db.increment_clicks(code)

    return RedirectResponse(
        url=record["original_url"],
        status_code=302,
        headers={"Cache-Control": "no-store"}
    )