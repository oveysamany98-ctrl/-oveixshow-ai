import pytest
from parisa_tts import validate_persian_text

def test_normalizes_whitespace():
    assert validate_persian_text("  سلام\\n  پریسا  ") == "سلام پریسا"

def test_rejects_empty_text():
    with pytest.raises(ValueError):
        validate_persian_text("   ")

def test_rejects_non_persian_text():
    with pytest.raises(ValueError):
        validate_persian_text("Hello there")

def test_rejects_oversized_text():
    with pytest.raises(ValueError):
        validate_persian_text("ا" * 12001)
