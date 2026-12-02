from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from docx import Document
from pypdf import PdfReader

from .config import (
    MAX_DOCX_EXPANDED_SIZE,
    MAX_FILE_SIZE,
    MAX_PDF_PAGES,
    MAX_TEXT_LENGTH,
)

SUPPORTED_FORMATS = {".pdf", ".docx"}


def read_pdf(stream: BytesIO) -> str:
    reader = PdfReader(stream)

    if reader.is_encrypted:
        raise ValueError("Encrypted PDFs are not supported.")

    if len(reader.pages) > MAX_PDF_PAGES:
        raise ValueError(f"PDF must not exceed {MAX_PDF_PAGES} pages.")

    return "\n".join(page.extract_text() or "" for page in reader.pages)


def read_docx(stream: BytesIO) -> str:
    with ZipFile(stream) as archive:
        entries = archive.infolist()

        if len(entries) > 1000:
            raise ValueError("DOCX contains too many entries.")

        expanded_size = sum(entry.file_size for entry in entries)

        if expanded_size > MAX_DOCX_EXPANDED_SIZE:
            raise ValueError("DOCX content is too large.")

        if "word/document.xml" not in archive.namelist():
            raise ValueError("Invalid DOCX document.")

    stream.seek(0)

    document = Document(stream)

    text_parts = [
        paragraph.text.strip()
        for paragraph in document.paragraphs
        if paragraph.text.strip()
    ]

    for table in document.tables:
        for row in table.rows:
            text_parts.extend(
                cell.text.strip() for cell in row.cells if cell.text.strip()
            )

    return "\n".join(text_parts)


def read_text(file_path: Path) -> str:
    return file_path.read_text(encoding="utf-8")


def read_uploaded_document(
    filename: str,
    content: bytes,
) -> str:
    suffix = Path(filename).suffix.lower()

    if suffix not in SUPPORTED_FORMATS:
        raise ValueError("Only PDF and DOCX files are supported.")

    if not content:
        raise ValueError("The document is empty.")

    if len(content) > MAX_FILE_SIZE:
        raise ValueError("File size must not exceed 5 MB.")

    stream = BytesIO(content)

    try:
        if suffix == ".pdf":
            if not content.startswith(b"%PDF-"):
                raise ValueError("Invalid PDF document.")

            text = read_pdf(stream)

        else:
            text = read_docx(stream)

    except ValueError:
        raise

    except Exception as exc:
        raise ValueError("Unable to read the document.") from exc

    text = text.strip()

    if not text:
        raise ValueError("No readable text found. Scanned PDFs are not supported.")

    if len(text) > MAX_TEXT_LENGTH:
        raise ValueError("Document contains too much text.")

    return text


def read_document(file_path: Path) -> str:
    suffix = file_path.suffix.lower()

    if suffix in {".txt", ".md"}:
        return read_text(file_path)

    if suffix not in SUPPORTED_FORMATS:
        raise ValueError(f"Unsupported file type: {suffix}")

    with file_path.open("rb") as stream:
        content = stream.read(MAX_FILE_SIZE + 1)

    return read_uploaded_document(
        file_path.name,
        content,
    )


def supported_resume_files(folder: Path) -> list[Path]:
    if not folder.exists():
        raise FileNotFoundError(f"Resume folder does not exist: {folder}")

    if not folder.is_dir():
        raise NotADirectoryError(f"Resume path is not a directory: {folder}")

    return sorted(
        (
            path
            for path in folder.iterdir()
            if path.is_file() and path.suffix.lower() in SUPPORTED_FORMATS
        ),
        key=lambda path: path.name.lower(),
    )
