from pathlib import Path

from pypdf import PdfReader
from docx import Document


def read_pdf(file_path: Path) -> str:
    reader = PdfReader(file_path)
    text_parts = (page.extract_text() or "" for page in reader.pages)
    return "\n".join(part.strip() for part in text_parts if part.strip())


def read_docx(file_path: Path) -> str:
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
