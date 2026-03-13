"""Tests for pii_marker module."""

import os

from src.pii_marker import mark_pii, save_marked_text


def test_mark_pii_redact_mode():
    """Redact mode should replace PII spans with [REDACTED:CATEGORY]."""
    text = "Call John at 555-1234"
    entities = [
        {"text": "John", "category": "Person", "offset": 5, "length": 4},
        {"text": "555-1234", "category": "PhoneNumber", "offset": 13, "length": 8},
    ]

    result = mark_pii(text, entities, mode="redact")

    assert "[REDACTED:Person]" in result
    assert "[REDACTED:PhoneNumber]" in result
    assert "John" not in result
    assert "555-1234" not in result


def test_mark_pii_highlight_mode():
    """Highlight mode should wrap PII spans with <<CATEGORY: text>>."""
    text = "Email me at doe@test.com"
    entities = [
        {"text": "doe@test.com", "category": "Email", "offset": 12, "length": 12},
    ]

    result = mark_pii(text, entities, mode="highlight")

    assert "<<Email: doe@test.com>>" in result


def test_mark_pii_empty_entities():
    """With no entities the text should be returned unchanged."""
    text = "Nothing sensitive here."
    assert mark_pii(text, []) == text


def test_mark_pii_preserves_offsets_with_multiple_entities():
    """Multiple entities should be replaced correctly regardless of order."""
    text = "AA BB CC"
    entities = [
        {"text": "AA", "category": "A", "offset": 0, "length": 2},
        {"text": "CC", "category": "C", "offset": 6, "length": 2},
    ]

    result = mark_pii(text, entities, mode="redact")

    assert result == "[REDACTED:A] BB [REDACTED:C]"


def test_save_marked_text_creates_file(tmp_path):
    """save_marked_text should create the output file and directories."""
    output_path = os.path.join(str(tmp_path), "sub", "result.txt")
    save_marked_text("redacted content", output_path)

    assert os.path.exists(output_path)
    with open(output_path, encoding="utf-8") as f:
        assert f.read() == "redacted content"
