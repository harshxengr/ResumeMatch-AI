import os

from groq import AsyncGroq
from pydantic import BaseModel

from .models import JobDescription, Resume
from .prompts import (
    JOB_EXTRACTION_PROMPT,
    RESUME_EXTRACTION_PROMPT,
)

DEFAULT_MODEL = "openai/gpt-oss-120b"


async def structured_response[T: BaseModel](
    client: AsyncGroq,
    prompt: str,
    text: str,
    schema: type[T],
) -> T:

    response = await client.chat.completions.create(
        model=os.getenv("GROQ_MODEL", DEFAULT_MODEL),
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

    if not response.choices:
        raise RuntimeError("No response received from the model.")

    choice = response.choices[0]
    content = choice.message.content

    if not content or choice.finish_reason != "stop":
        raise RuntimeError("Incomplete response from the model.")

    return schema.model_validate_json(content)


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
