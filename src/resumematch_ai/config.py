import logging
import os

from dotenv import load_dotenv

# LLM configuration
DEFAULT_MODEL = "openai/gpt-oss-120b"
GROQ_TIMEOUT = 30.0
GROQ_MAX_RETRIES = 2

# Application limits
MAX_FILES = 5
MAX_FILE_SIZE = 5 * 1024 * 1024
MAX_JOB_LENGTH = 20_000
MAX_TEXT_LENGTH = 40_000
MAX_PDF_PAGES = 30
MAX_DOCX_EXPANDED_SIZE = 25 * 1024 * 1024

# Concurrency and deadlines
MAX_CONCURRENT_REQUESTS = 3
ANALYSIS_TIMEOUT = 90.0


def get_api_key() -> str:
    load_dotenv()

    api_key = os.getenv("GROQ_API_KEY", "").strip()

    if not api_key:
        raise RuntimeError(
            "GROQ_API_KEY is missing. Configure it in your environment or .env file."
        )

    return api_key


def get_model() -> str:
    return os.getenv("GROQ_MODEL", "").strip() or DEFAULT_MODEL


def configure_logging() -> None:
    level = os.getenv("LOG_LEVEL", "INFO").upper()

    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )

    # Avoid unnecessary HTTP client logs.
    logging.getLogger("httpx").setLevel(logging.WARNING)
