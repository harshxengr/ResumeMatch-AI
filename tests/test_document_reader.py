from io import BytesIO
from pathlib import Path

import pytest
from docx import Document
from pypdf import PdfWriter

from resumematch_ai.config import MAX_FILE_SIZE
from resumematch_ai.document_reader import (
    read_document,
    read_text,
    read_uploaded_document,
)


def test_read_text(tmp_path: Path):
    file_path = tmp_path / "job.md"
    file_path.write_text(
        "# Engineer\nPython",
        encoding="utf-8",
    )

    assert read_text(file_path) == "# Engineer\nPython"
    assert read_document(file_path) == "# Engineer\nPython"


def test_unsupported_document_type(tmp_path: Path):
    file_path = tmp_path / "resume.rtf"

    with pytest.raises(
        ValueError,
        match="Unsupported file type",
    ):
        read_document(file_path)


def test_read_valid_docx():
    document = Document()
    document.add_paragraph("Python and FastAPI developer")

    stream = BytesIO()
    document.save(stream)

    result = read_uploaded_document(
        "resume.docx",
        stream.getvalue(),
    )

    assert "Python and FastAPI developer" in result


def test_empty_file():
    with pytest.raises(ValueError, match="empty"):
        read_uploaded_document("resume.pdf", b"")


def test_invalid_pdf():
    with pytest.raises(ValueError, match="Invalid PDF"):
        read_uploaded_document(
            "resume.pdf",
            b"invalid content",
        )


def test_invalid_docx():
    with pytest.raises(
        ValueError,
        match="Unable to read",
    ):
        read_uploaded_document(
            "resume.docx",
            b"invalid content",
        )


def test_oversized_file():
    content = b"x" * (MAX_FILE_SIZE + 1)

    with pytest.raises(
        ValueError,
        match="File size",
    ):
        read_uploaded_document(
            "resume.pdf",
            content,
        )


def test_unsupported_upload():
    with pytest.raises(
        ValueError,
        match="Only PDF and DOCX",
    ):
        read_uploaded_document(
            "resume.exe",
            b"sample content",
        )


def test_blank_pdf():
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)

    stream = BytesIO()
    writer.write(stream)

    with pytest.raises(
        ValueError,
        match="No readable text",
    ):
        read_uploaded_document(
            "resume.pdf",
            stream.getvalue(),
        )


def test_encrypted_pdf():
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    writer.encrypt("test-password")

    stream = BytesIO()
    writer.write(stream)

    with pytest.raises(
        ValueError,
        match="Encrypted PDFs",
    ):
        read_uploaded_document(
            "resume.pdf",
            stream.getvalue(),
        )
