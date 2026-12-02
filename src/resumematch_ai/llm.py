import logging
from time import perf_counter

from groq import AsyncGroq
from pydantic import BaseModel

from .config import get_model
from .models import JobDescription, Resume
from .prompts import (
    JOB_EXTRACTION_PROMPT,
    RESUME_EXTRACTION_PROMPT,
)

logger = logging.getLogger(__name__)


async def structured_response[T: BaseModel](
    client: AsyncGroq,
    prompt: str,
    text: str,
    schema: type[T],
) -> T:
    model = get_model()
    started_at = perf_counter()

    try:
        response = await client.chat.completions.create(
            model=model,
            messages=[
                {
                    "role": "system",
                    "content": prompt,
                },
                {
                    "role": "user",
                    "content": text,
                },
            ],
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": schema.__name__,
                    "strict": True,
                    "schema": schema.model_json_schema(),
                },
            },
        )

        usage = getattr(response, "usage", None)

        logger.info(
            "event=llm_response model=%s schema=%s "
            "latency_ms=%.2f input_tokens=%s "
            "output_tokens=%s total_tokens=%s",
            model,
            schema.__name__,
            (perf_counter() - started_at) * 1000,
            getattr(usage, "prompt_tokens", None),
            getattr(usage, "completion_tokens", None),
            getattr(usage, "total_tokens", None),
        )

        if not response.choices:
            raise RuntimeError("No response received from the model.")

        choice = response.choices[0]
        content = choice.message.content

        if not content or choice.finish_reason != "stop":
            raise RuntimeError("Incomplete response from the model.")

        result = schema.model_validate_json(content)

    except Exception as exc:
        logger.warning(
            "event=llm_failure model=%s schema=%s error_type=%s latency_ms=%.2f",
            model,
            schema.__name__,
            type(exc).__name__,
            (perf_counter() - started_at) * 1000,
        )

        raise

    return result


async def get_job_description(
    client: AsyncGroq,
    text: str,
) -> JobDescription:
    return await structured_response(
        client=client,
        prompt=JOB_EXTRACTION_PROMPT,
        text=text,
        schema=JobDescription,
    )


async def get_resume(
    client: AsyncGroq,
    text: str,
) -> Resume:
    return await structured_response(
        client=client,
        prompt=RESUME_EXTRACTION_PROMPT,
        text=text,
        schema=Resume,
    )
