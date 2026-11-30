
from typing import Literal, Optional

from pydantic import BaseModel, Field


class CustomerCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    phone: Optional[str] = Field(default=None, max_length=30)


class PrepareTransaction(BaseModel):
    customer_id: int
    kind: Literal["credit_sale", "repayment"]
    amount_rupees: int = Field(gt=0, le=10_000_000)
    paid_now_rupees: int = Field(default=0, ge=0, le=10_000_000)
    payment_method: Optional[Literal["cash", "upi", "other"]] = None
    note: Optional[str] = Field(default=None, max_length=250)


class ConfirmTransaction(BaseModel):
    confirmation_token: str
    idempotency_key: str = Field(min_length=8, max_length=100)
