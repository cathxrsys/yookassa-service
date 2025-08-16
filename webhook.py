from fastapi import APIRouter, Request, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
import logging
import json

from .models import Payment as DBPayment
from .dependenciens import get_db  # импорт асинхронной сессии из main.py

router = APIRouter()

@router.post("/payment/webhook")
async def payment_webhook(request: Request, db: AsyncSession = Depends(get_db)):
    body = await request.json()
    event = body.get("event")
    payment_object = body.get("object", {})

    payment_id = payment_object.get("id")
    status = payment_object.get("status")

    logging.info(f"Webhook received: event={event}, id={payment_id}, status={status}")

    if not payment_id:
        logging.warning("Нет payment_id в webhook!")
        return {"ok": False}

    # Поиск платежа
    result = await db.execute(select(DBPayment).where(DBPayment.id == payment_id))
    db_payment = result.scalar_one_or_none()

    if not db_payment:
        logging.warning(f"⚠️ Платёж {payment_id} не найден в БД — возможно, создан вне системы.")
        return {"ok": False}

    if db_payment.status == "succeeded":
        logging.info(f"⏩ Платёж {payment_id} уже был подтверждён ранее.")
        return {"ok": True}

    db_payment.status = status
    db_payment.receipt_json = json.dumps(payment_object, ensure_ascii=False)

    await db.commit()

    if status == "succeeded":
        logging.info(f"✅ Платёж {payment_id} прошёл успешно! Статус обновлён.")
    elif status == "canceled":
        logging.warning(f"❌ Платёж {payment_id} отменён. Статус обновлён.")

    return {"ok": True}
