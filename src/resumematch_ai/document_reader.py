from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from docx import Document
from pypdf import PdfReader


def read_pdf(file_path: Path) -> str:
    reader = PdfReader(file_path)
    text_parts = (page.extract_text() or "" for page in reader.pages)
    return "\n".join(part.strip() for part in text_parts if part.strip())


def read_docx(file_path: Path | BytesIO) -> str:
    document = Document(file_path)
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


def read_document(file_path: Path) -> str:
    suffix = file_path.suffix.lower()
    readers = {
        ".pdf": read_pdf,
        ".docx": read_docx,
        ".txt": read_text,
        ".md": read_text,
    }
    reader = readers.get(suffix)
    if reader is None:
        supported = ", ".join(sorted(readers))
        raise ValueError(
            f"Unsupported file type '{suffix}' for {file_path.name}. "
            f"Supported types: {supported}"
        )
    return reader(file_path)


def supported_resume_files(folder: Path) -> list[Path]:
    if not folder.exists():
        raise FileNotFoundError(f"Resume folder does not exist: {folder}")
    if not folder.is_dir():
        raise NotADirectoryError(f"Resume path is not a directory: {folder}")

    supported_suffixes = {".pdf", ".docx"}
    return sorted(
        (
            path
            for path in folder.iterdir()
            if path.is_file() and path.suffix.lower() in supported_suffixes
        ),
        key=lambda path: path.name.lower(),
    )


MAX_FILE_SIZE = 5 * 1024 * 1024
MAX_TEXT_LENGTH = 40_000
MAX_PDF_PAGES = 30
MAX_DOCX_EXPANDED_SIZE = 25 * 1024 * 1024


def read_uploaded_document(
    filename: str,
    content: bytes,
) -> str:

    suffix = Path(filename).suffix.lower()

    if not content:
        raise ValueError("The uploaded file is empty.")

    if len(content) > MAX_FILE_SIZE:
        raise ValueError("File size must not exceed 5 MB.")

    if suffix not in {".pdf", ".docx"}:
        raise ValueError("Only PDF and DOCX files are supported.")

    try:
        if suffix == ".pdf":
            if not content.startswith(b"%PDF-"):
                raise ValueError("Invalid PDF file.")

            reader = PdfReader(BytesIO(content))

            if len(reader.pages) > MAX_PDF_PAGES:
                raise ValueError("PDF must not exceed 30 pages.")

            text = "\n".join(page.extract_text() or "" for page in reader.pages)

        else:
            with ZipFile(BytesIO(content)) as archive:
                entries = archive.infolist()

                if len(entries) > 1000:
                    raise ValueError("DOCX contains too many entries.")

                expanded_size = sum(entry.file_size for entry in entries)

                if expanded_size > MAX_DOCX_EXPANDED_SIZE:
                    raise ValueError("DOCX content is too large.")

                if "word/document.xml" not in archive.namelist():
                    raise ValueError("Invalid DOCX file.")

            text = read_docx(BytesIO(content))

    except ValueError:
        raise

    except Exception as exc:
        raise ValueError("Unable to read the uploaded document.") from exc

    text = text.strip()

    if not text:
        raise ValueError("No readable text found. Scanned PDFs are not supported.")

    if len(text) > MAX_TEXT_LENGTH:
        raise ValueError("Document contains too much text.")

    return text
