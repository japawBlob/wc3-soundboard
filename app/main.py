from fastapi import FastAPI

from app.routers import units

app = FastAPI(title="WC3 Soundboard", version="0.1.0")

app.include_router(units.router)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
