from pathlib import Path

import pytest

from resumematch_ai.document_reader import read_document, read_text


def test_read_text(tmp_path: Path):
    file_path = tmp_path / "job.md"
    file_path.write_text("# Engineer\nPython", encoding="utf-8")

    assert read_text(file_path) == "# Engineer\nPython"
    assert read_document(file_path) == "# Engineer\nPython"


def test_unsupported_document_type(tmp_path: Path):
    file_path = tmp_path / "resume.rtf"
    file_path.write_text("resume", encoding="utf-8")

    with pytest.raises(ValueError, match="Unsupported file type"):
        read_document(file_path)
