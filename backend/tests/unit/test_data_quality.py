
from app.processing.data_quality import validate_data


def test_valid_data():
    data = {
        "title": "Laptop",
        "price": 45000,
        "product_url": "https://example.com/product",
    }

    rules = {
        "title": {"required": True, "type": "str"},
        "price": {"required": True, "type": "int", "min_value": 1},
        "product_url": {"required": True, "type": "url"},
    }

    result = validate_data(data, rules)

    assert result["is_valid"] is True
    assert result["error_count"] == 0


def test_missing_required_field():
    data = {
        "price": 45000,
    }

    rules = {
        "title": {"required": True, "type": "str"},
    }

    result = validate_data(data, rules)

    assert result["is_valid"] is False
    assert result["error_count"] == 1
    assert result["errors"][0]["field"] == "title"


def test_invalid_data_type():
    data = {
        "price": "expensive",
    }

    rules = {
        "price": {"required": True, "type": "int"},
    }

    result = validate_data(data, rules)

    assert result["is_valid"] is False
    assert result["error_count"] == 1


def test_invalid_url():
    data = {
        "product_url": "not-a-valid-url",
    }

    rules = {
        "product_url": {"required": True, "type": "url"},
    }

    result = validate_data(data, rules)

    assert result["is_valid"] is False
    assert result["error_count"] == 1


def test_minimum_value():
    data = {
        "price": 0,
    }

    rules = {
        "price": {"required": True, "type": "int", "min_value": 1},
    }

    result = validate_data(data, rules)

    assert result["is_valid"] is False
    assert result["error_count"] == 1


def test_minimum_length():
    data = {
        "title": "PC",
    }

    rules = {
        "title": {"required": True, "type": "str", "min_length": 5},
    }

    result = validate_data(data, rules)

    assert result["is_valid"] is False
    assert result["error_count"] == 1


def test_original_data_is_not_modified():
    data = {
        "title": "",
        "price": "invalid",
    }

    original_data = data.copy()

    rules = {
        "title": {"required": True, "type": "str"},
        "price": {"required": True, "type": "int"},
    }

    validate_data(data, rules)

    assert data == original_data
