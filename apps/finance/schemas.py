from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field, field_validator

MAX_AMOUNT_ABS = Decimal("10000000000")  # fits DecimalField(max_digits=12, decimal_places=2)


def _validate_finite_decimal(value: Decimal) -> Decimal:
    if not value.is_finite():
        raise ValueError("Amount must be a finite number.")
    if abs(value) >= MAX_AMOUNT_ABS:
        raise ValueError("Amount exceeds supported maximum.")
    return value.quantize(Decimal("0.01"))


class ExtractedItem(BaseModel):
    """A single line item extracted from a receipt image."""

    description: str = Field(..., min_length=1, description="Line item description")
    amount: Decimal = Field(..., description="Line item monetary amount")
    suggested_category: str = Field(
        default="Uncategorized",
        min_length=1,
        description="Suggested spending category name",
    )

    @field_validator("amount")
    @classmethod
    def check_amount(cls, value: Decimal) -> Decimal:
        return _validate_finite_decimal(value)


class ReceiptExtractionSchema(BaseModel):
    """Structured extraction output for a receipt image."""

    merchant_name: str = Field(..., min_length=1, description="Merchant or store name")
    transaction_date: date = Field(..., description="Transaction date in ISO format (YYYY-MM-DD)")
    total_amount: Decimal = Field(..., description="Total amount charged on the receipt")
    currency: str = Field(
        default="USD",
        min_length=3,
        max_length=3,
        description="3-letter ISO 4217 currency code",
    )
    items: list[ExtractedItem] = Field(
        default_factory=list,
        description="Extracted receipt line items",
    )

    @field_validator("total_amount")
    @classmethod
    def check_total_amount(cls, value: Decimal) -> Decimal:
        return _validate_finite_decimal(value)

    @field_validator("currency")
    @classmethod
    def check_currency(cls, value: str) -> str:
        cleaned = value.strip().upper()
        if len(cleaned) != 3 or not cleaned.isalpha():
            raise ValueError("Currency must be a 3-letter ISO 4217 code.")
        return cleaned


class TransactionCategoryAssignment(BaseModel):
    """Category assignment for a single imported transaction."""

    transaction_id: int = Field(..., description="ID of the Transaction record")
    category_name: str = Field(
        ...,
        min_length=1,
        description="Exact name of an existing user category or 'Uncategorized'",
    )


class BatchCategorizationSchema(BaseModel):
    """Structured output for batch transaction categorization."""

    assignments: list[TransactionCategoryAssignment] = Field(
        default_factory=list,
        description="Category assignments for the submitted transactions",
    )
