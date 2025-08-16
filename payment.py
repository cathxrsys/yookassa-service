import httpx
import uuid
from .config import YOOKASSA_SHOP_ID, YOOKASSA_SHOP_SECRET_KEY, YOOKASSA_API_URL
from .models import Payment
from sqlalchemy.future import select
from sqlalchemy.ext.asyncio import AsyncSession
from .schemas import PaymentCreateRequest, PaymentStatusResponse
from fastapi import HTTPException
import json
import hashlib


async def check_payment_status(payment_id: str, uid: int, db: AsyncSession) -> PaymentStatusResponse:
    result = await db.execute(select(Payment).where(Payment.id == payment_id, Payment.uid == uid))
    db_payment = result.scalar_one_or_none()

    if not db_payment:
        raise HTTPException(status_code=404, detail="Платёж не найден")

    response = PaymentStatusResponse(id=db_payment.id, status=db_payment.status, amount=db_payment.amount)

    if db_payment.status == "succeeded":
        await db.delete(db_payment)
        await db.commit()

    return response


async def create_payment(request: PaymentCreateRequest, db: AsyncSession):
    payment_id = str(uuid.uuid4())

    # idempotence_key = hashlib.sha512(f"{request.uid}".encode()).hexdigest()[:49]
    idempotence_key = payment_id
    headers = {
        "Idempotence-Key": idempotence_key,
        "Content-Type": "application/json",
    }

    auth = (YOOKASSA_SHOP_ID, YOOKASSA_SHOP_SECRET_KEY)

    payload = {
        "amount": {
            "value": f"{request.amount:.2f}",
            "currency": request.currency,
        },
        "confirmation": {
            "type": "redirect",
            "return_url": request.return_url,
        },
        "capture": True,
        "description": f"Оплата заказа #{payment_id}",
        "receipt": {
            "customer": {
                "email": request.email
            },
            "items": [
                {
                    "description": item.description,
                    "quantity": int(item.quantity),
                    "amount": {
                        "value": f"{item.amount:.2f}",
                        "currency": request.currency
                    },
                    "vat_code": item.vat_code,
                    "payment_mode": item.payment_mode,
                    "payment_subject": item.payment_subject
                }
                for item in request.items
            ]
        }
    }

    print(json.dumps(payload, indent=2, ensure_ascii=False))

    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{YOOKASSA_API_URL}/payments",
            headers=headers,
            auth=auth,
            json=payload,
            timeout=10.0
        )

    if response.status_code != 200:
        raise HTTPException(status_code=500, detail=f"Ошибка Yookassa: {response.text}")

    data = response.json()

    # сохраняем в базу
    db_payment = Payment(
        id=data["id"],
        amount=float(data["amount"]["value"]),
        currency=data["amount"]["currency"],
        status=data["status"],
        receipt_json=json.dumps(payload["receipt"], ensure_ascii=False),
        uid=request.uid,
    )

    db.add(db_payment)
    await db.commit()

    return {
        "payment_id": data["id"],
        "status": data["status"],
        "confirmation_url": data["confirmation"]["confirmation_url"],
    }
