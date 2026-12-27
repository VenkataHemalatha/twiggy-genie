"""Challenge evaluation token contract."""

from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.user import City, Diet
from scripts.validate_dataset import normalize_allergens


class EvaluationTokenRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    diet: Diet
    city: City

    allergens: list[str] = Field(
        default_factory=list,
        max_length=20,
    )

    budget: Decimal = Field(
        default=Decimal("500.00"),
        gt=0,
        max_digits=10,
        decimal_places=2,
    )

    @field_validator("allergens")
    @classmethod
    def validate_allergens(cls, value: list[str]) -> list[str]:
        return normalize_allergens(value)


class EvaluationTokenResponse(BaseModel):
    token: str
