from app.processing.change_detector import generate_fingerprint
from app.processing.change_detector import detect_changes


def test_detect_added_fields():
    old_data = {"name": "Headphones"}
    new_data = {
        "name": "Headphones",
        "price": 999,
    }

    result = detect_changes(old_data, new_data)

    assert result["added"] == {"price": 999}
    assert result["has_changes"] is True


def test_detect_updated_fields():
    old_data = {"price": 999}
    new_data = {"price": 1199}

    result = detect_changes(old_data, new_data)

    assert result["updated"]["price"] == {
        "old": 999,
        "new": 1199,
    }


def test_detect_removed_fields():
    old_data = {
        "name": "Headphones",
        "price": 999,
    }
    new_data = {"name": "Headphones"}

    result = detect_changes(old_data, new_data)

    assert result["removed"] == {"price": 999}


def test_detect_unchanged_data():
    old_data = {"name": "Headphones", "price": 999}
    new_data = {"name": "Headphones", "price": 999}

    result = detect_changes(old_data, new_data)

    assert result["has_changes"] is False
    assert result["unchanged"] == new_data


def test_detect_multiple_changes():
    old_data = {
        "name": "Old Product",
        "price": 999,
        "stock": 10,
    }

    new_data = {
        "name": "New Product",
        "price": 1199,
        "category": "Electronics",
    }

    result = detect_changes(old_data, new_data)

    assert result["added"] == {"category": "Electronics"}
    assert result["updated"]["name"]["old"] == "Old Product"
    assert result["updated"]["price"]["new"] == 1199
    assert result["removed"] == {"stock": 10}

def test_generate_fingerprint():
    data = {
        "name": "Wireless Headphones",
        "price": 999,
    }

    fingerprint = generate_fingerprint(data)

    assert isinstance(fingerprint, str)
    assert len(fingerprint) == 64


def test_identical_data_generates_same_fingerprint():
    first_data = {
        "name": "Wireless Headphones",
        "price": 999,
    }

    second_data = {
        "name": "Wireless Headphones",
        "price": 999,
    }

    assert generate_fingerprint(first_data) == generate_fingerprint(
        second_data
    )


def test_dictionary_order_does_not_change_fingerprint():
    first_data = {
        "name": "Wireless Headphones",
        "price": 999,
    }

    second_data = {
        "price": 999,
        "name": "Wireless Headphones",
    }

    assert generate_fingerprint(first_data) == generate_fingerprint(
        second_data
    )


def test_changed_data_generates_different_fingerprint():
    old_data = {"name": "Wireless Headphones", "price": 999}
    new_data = {"name": "Wireless Headphones", "price": 1199}

    assert generate_fingerprint(old_data) != generate_fingerprint(new_data)
