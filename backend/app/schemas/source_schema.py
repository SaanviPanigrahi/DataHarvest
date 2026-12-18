
from typing import Dict, Optional

from pydantic import (
    BaseModel,
    Field,
    HttpUrl,
    field_validator,
    model_validator,
)


class SourceCreate(BaseModel):
    """Schema used when registering a new website source."""

    name: str = Field(
        ...,
        min_length=2,
        max_length=100,
        description="Name of the website source",
    )

    base_url: HttpUrl = Field(
        ...,
        description="Base URL of the website",
    )

    description: str = Field(
        default="",
        max_length=500,
        description="Description of the website source",
    )

    extraction_rules: Dict[str, str] = Field(
        ...,
        min_length=1,
        description="Field names and CSS selectors",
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
                raise ValueError(
                    "Extraction field name cannot be empty."
                )

            if not selector:
                raise ValueError(
                    f"CSS selector for '{field_name}' cannot be empty."
                )

            cleaned_rules[field_name] = selector

        return cleaned_rules


class SourceUpdate(BaseModel):
    """Schema used when updating an existing website source."""

    name: Optional[str] = Field(
        default=None,
        min_length=2,
        max_length=100,
    )

    base_url: Optional[HttpUrl] = None

    description: Optional[str] = Field(
        default=None,
        max_length=500,
    )

    extraction_rules: Optional[Dict[str, str]] = Field(
        default=None,
        min_length=1,
    )

    @field_validator("name")
    @classmethod
    def validate_name(cls, value):
        if value is None:
            return value

        value = value.strip()

        if not value:
            raise ValueError("Source name cannot be empty.")

        return value

    @field_validator("extraction_rules")
    @classmethod
    def validate_extraction_rules(cls, rules):
        if rules is None:
            return rules

        cleaned_rules = {}

        for field_name, selector in rules.items():
            field_name = field_name.strip()
            selector = selector.strip()

            if not field_name:
                raise ValueError(
                    "Extraction field name cannot be empty."
                )

            if not selector:
                raise ValueError(
                    f"CSS selector for '{field_name}' cannot be empty."
                )

            cleaned_rules[field_name] = selector

        return cleaned_rules

    @model_validator(mode="after")
    def validate_at_least_one_field(self):
        if not self.model_fields_set:
            raise ValueError(
                "At least one field must be provided for updating."
            )

        return self


class SourceResponse(BaseModel):
    """Schema used when returning website source information."""

    id: int
    name: str
    base_url: HttpUrl
    description: str
    extraction_rules: Dict[str, str]
    is_active: bool = True
