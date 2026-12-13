
from pydantic import BaseModel, Field, HttpUrl, field_validator
from typing import Dict


class SourceCreate(BaseModel):
    """Schema used when registering a new website source."""

    name: str = Field(
        ...,
        min_length=2,
        max_length=100,
        description="Name of the website source"
    )

    base_url: HttpUrl = Field(
        ...,
        description="Base URL of the website"
    )

    description: str = Field(
        default="",
        max_length=500,
        description="Description of the website source"
    )

    extraction_rules: Dict[str, str] = Field(
        ...,
        min_length=1,
        description="Field names and CSS selectors"
    )

    @field_validator("name")
    @classmethod
    def validate_name(cls, value):
        value = value.strip()

        if not value:
            raise ValueError("Source name cannot be empty.")

        return value

    @field_validator("extraction_rules")
    @classmethod
    def validate_extraction_rules(cls, rules):
        cleaned_rules = {}

        for field_name, selector in rules.items():
            field_name = field_name.strip()
            selector = selector.strip()

            if not field_name:
                raise ValueError("Extraction field name cannot be empty.")

            if not selector:
                raise ValueError(
                    f"CSS selector for '{field_name}' cannot be empty."
                )

            cleaned_rules[field_name] = selector

        return cleaned_rules


class SourceResponse(BaseModel):
    """Schema used when returning website source information."""

    id: int
    name: str
    base_url: HttpUrl
    description: str
    extraction_rules: Dict[str, str]
    is_active: bool = True
