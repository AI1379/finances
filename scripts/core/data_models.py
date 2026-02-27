from pydantic import BaseModel, Field
from enum import Enum
import uuid


class TransactionType(str, Enum):
    INCOME = "income"
    EXPENSE = "expense"
    TRANSFER = (
        "transfer"  # Money moved between accounts, not an actual income or expense
    )


class Currency(str, Enum):
    """Supported currencies"""

    CNY = "CNY"  # Chinese Yuan
    USD = "USD"  # US Dollar
    EUR = "EUR"  # Euro
    GBP = "GBP"  # British Pound
    JPY = "JPY"  # Japanese Yen
    HKD = "HKD"  # Hong Kong Dollar
    SGD = "SGD"  # Singapore Dollar
    AUD = "AUD"  # Australian Dollar
    CAD = "CAD"  # Canadian Dollar
    CHF = "CHF"  # Swiss Franc


class Transaction(BaseModel):
    timestamp: str = Field(..., description="The date and time in ISO 8601 format")
    description: str = Field(..., description="A brief description of the transaction")
    details: str | None = Field(
        None, description="Additional details about the transaction, if available"
    )
    counterparty: str = Field(
        default="Unknown",
        description="The counterparty involved in the transaction, if available",
    )
    amount: float = Field(..., description="The amount of the transaction")
    currency: Currency = Field(
        default=Currency.CNY,
        description="The currency of the transaction amount",
    )
    trans_type: TransactionType = Field(..., description="The type of transaction")
    category: str = Field(
        default="Uncategorized",
        description="The category of the transaction, if applicable",
    )
    account: str = Field(
        default="Bank",
        description="The account associated with the transaction, if applicable",
    )
    transaction_id: str = Field(
        default_factory=lambda: str(uuid.uuid4()),
        description="A unique identifier for the transaction",
    )
