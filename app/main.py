from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError, ProgrammingError

from app.routers import units

app = FastAPI(title="WC3 Soundboard", version="0.1.0")

app.include_router(units.router)


@app.exception_handler(ProgrammingError)
@app.exception_handler(OperationalError)
async def database_error_handler(_request: Request, exc: Exception) -> JSONResponse:
    msg = "Database unavailable or schema not initialized. Run migrations first."
    return JSONResponse(status_code=503, content={"detail": msg})


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
