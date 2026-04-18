from fastapi import FastAPI

app = FastAPI(title="WC3 Soundboard", version="0.1.0")


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
