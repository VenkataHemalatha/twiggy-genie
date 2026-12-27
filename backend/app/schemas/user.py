"""User preference and allergen schemas."""

from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from scripts.validate_dataset import normalize_allergens

Diet = Literal["veg", "jain", "eggetarian", "nonveg"]

City = Literal[
    "Bengaluru",
    "Mumbai",
    "Delhi",
    "Hyderabad",
    "Chennai",
    "Pune",
]


class PreferenceRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    diet: Diet
    city: City

    default_budget: Decimal = Field(
        gt=0,
        max_digits=10,
        decimal_places=2,
    )

    allergens: list[str] = Field(
        default_factory=list,
        max_length=20,
    )

    @field_validator("allergens")
    @classmethod
    def validate_allergens(cls, value: list[str]) -> list[str]:
        return normalize_allergens(value)


class PreferenceResponse(PreferenceRequest):
    user_id: UUID
    version: int


class AllergenResponse(BaseModel):
    id: int
    code: str
    display_name: str
