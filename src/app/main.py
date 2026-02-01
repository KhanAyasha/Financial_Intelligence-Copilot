from fastapi import FastAPI
from app.api.health import router as health_router
from app.api.quote import router as quote_router

app = FastAPI(title="Financial Intel Copilot (Day 1-2)", version="0.1.0")

app.include_router(health_router)
app.include_router(quote_router, prefix="/quote", tags=["quote"])
