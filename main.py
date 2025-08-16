from fastapi import FastAPI, Depends, Query
from contextlib import asynccontextmanager
from typing import AsyncGenerator
from .database import Base, engine, SessionLocal
from .schemas import PaymentCreateRequest, PaymentStatusResponse
from .payment import create_payment, check_payment_status
from sqlalchemy.future import select
from sqlalchemy.ext.asyncio import AsyncSession
from .webhook import router as webhook_router
from .dependenciens import get_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield


app = FastAPI(lifespan=lifespan)
app.include_router(webhook_router)


@app.post("/create_payment")
async def create_payment_endpoint(request: PaymentCreateRequest, db: AsyncSession = Depends(get_db)):
    return await create_payment(request, db)


@app.get("/check_payment", response_model=PaymentStatusResponse)
async def check_payment_endpoint(payment_id: str = Query(...), uid: int = Query(...), db: AsyncSession = Depends(get_db)):
    return await check_payment_status(payment_id, uid, db)