"""Tests for ocr_extractor module."""

import os
import tempfile
from unittest.mock import MagicMock, patch

from src.ocr_extractor import extract_text_from_image, process_images


def _make_mock_read_result(lines: list[str], status: str = "succeeded"):
    """Build a mock Read API result containing the given lines."""
    mock_line = lambda text: MagicMock(text=text)
    mock_page = MagicMock(lines=[mock_line(t) for t in lines])
    result = MagicMock()
    result.status.lower.return_value = status
    result.analyze_result.read_results = [mock_page]
    return result


def test_extract_text_returns_joined_lines(tmp_path):
    """Extracted text should be lines joined by newlines."""
    # Create a dummy image file
    image_file = tmp_path / "sample.png"
    image_file.write_bytes(b"\x89PNG fake")

    client = MagicMock()
    # read_in_stream returns a response with Operation-Location header
    read_resp = MagicMock()
    read_resp.headers = {"Operation-Location": "https://api/vision/read/op/abc123"}
    client.read_in_stream.return_value = read_resp
    # get_read_result returns immediately with succeeded status
    client.get_read_result.return_value = _make_mock_read_result(
        ["Hello World", "Line two"]
    )

    text = extract_text_from_image(client, str(image_file))
    assert text == "Hello World\nLine two"


def test_process_images_writes_txt_files(tmp_path):
    """Each image should produce a matching .txt file in the output dir."""
    input_dir = tmp_path / "images"
    input_dir.mkdir()
    (input_dir / "a.jpg").write_bytes(b"\xff\xd8 fake")
    (input_dir / "b.png").write_bytes(b"\x89 fake")
    (input_dir / "notes.pdf").write_bytes(b"ignored")  # not an image

    output_dir = tmp_path / "text"

    client = MagicMock()
    read_resp = MagicMock()
    read_resp.headers = {"Operation-Location": "https://api/vision/read/op/id1"}
    client.read_in_stream.return_value = read_resp
    client.get_read_result.return_value = _make_mock_read_result(["Sample text"])

    paths = process_images(str(input_dir), str(output_dir), client)

    assert len(paths) == 2
    assert os.path.exists(os.path.join(str(output_dir), "a.txt"))
    assert os.path.exists(os.path.join(str(output_dir), "b.txt"))
    assert not os.path.exists(os.path.join(str(output_dir), "notes.txt"))
