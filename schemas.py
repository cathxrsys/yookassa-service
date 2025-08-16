from pydantic import BaseModel, EmailStr, Field
from typing import List, Literal


class ReceiptItem(BaseModel):
    description: str
    quantity: float = Field(gt=0)
    amount: float = Field(gt=0)
    vat_code: Literal[1, 2, 3, 4, 5, 6]  # 1 = НДС 20%, 4 = без НДС
    payment_mode: Literal["full_payment", "partial_payment", "advance", "credit", "credit_payment"]
    payment_subject: Literal["service", "commodity", "payment", "another"]

class PaymentCreateRequest(BaseModel):
    amount: float
    currency: str = "RUB"
    return_url: str
    email: EmailStr
    items: List[ReceiptItem]
    uid: int



class PaymentStatusResponse(BaseModel):
    id: str
    status: str
    amount: float