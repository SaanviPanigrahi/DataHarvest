
from typing import Any
from urllib.parse import urlparse


def validate_data(
    data: dict,
    rules: dict[str, dict[str, Any]],
) -> dict:
    """
    Validate extracted data using configurable field rules.

    Supported rules:
    - required: True or False
    - type: str, int, float, list, dict, bool, url
    - min_length: minimum length for strings or lists
    - min_value: minimum numeric value
    """

    errors = []
    validated_fields = 0

    for field_name, field_rules in rules.items():

        value = data.get(field_name)

        # Check required fields
        if field_rules.get("required", False):
            if value is None or value == "":
                errors.append({
                    "field": field_name,
                    "error": "Required field is missing or empty.",
                })
                continue

        # Skip optional fields that are absent
        if field_name not in data or value is None:
            continue

        expected_type = field_rules.get("type")

        # Validate data type
        if expected_type:
            valid_types = {
                "str": lambda v: isinstance(v, str),
                "int": lambda v: isinstance(v, int) and not isinstance(v, bool),
                "float": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
                "list": lambda v: isinstance(v, list),
                "dict": lambda v: isinstance(v, dict),
                "bool": lambda v: isinstance(v, bool),
                "url": lambda v: isinstance(v, str) and is_valid_url(v),
            }

            if expected_type not in valid_types:
                errors.append({
                    "field": field_name,
                    "error": f"Unsupported validation type: {expected_type}.",
                })
                continue

            if not valid_types[expected_type](value):
                errors.append({
                    "field": field_name,
                    "error": f"Expected type '{expected_type}'.",
                })
                continue

        # Validate minimum length
        min_length = field_rules.get("min_length")

        if min_length is not None:
            if not hasattr(value, "__len__") or len(value) < min_length:
                errors.append({
                    "field": field_name,
                    "error": f"Minimum length is {min_length}.",
                })
                continue

        # Validate minimum numeric value
        min_value = field_rules.get("min_value")

        if min_value is not None:
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or value < min_value
            ):
                errors.append({
                    "field": field_name,
                    "error": f"Minimum value is {min_value}.",
                })
                continue

        validated_fields += 1

    return {
        "is_valid": len(errors) == 0,
        "total_fields_checked": len(rules),
        "validated_fields": validated_fields,
        "error_count": len(errors),
        "errors": errors,
    }


def is_valid_url(value: str) -> bool:
    """Check whether a value is an absolute HTTP or HTTPS URL."""

    try:
        parsed = urlparse(value)

        return (
            parsed.scheme in ("http", "https")
            and bool(parsed.hostname)
            and parsed.username is None
            and parsed.password is None
        )
    except ValueError:
        return False
