import json

from groq import Groq

from .models import JobDescription, MatchResult, Resume


MODEL = "openai/gpt-oss-120b"


def get_json_response(
    client: Groq, system_prompt: str, user_prompt: str
) -> dict:
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        response_format={"type": "json_object"},
    )
    content = response.choices[0].message.content
    if not content:
        raise ValueError("The AI returned an empty response.")
    return json.loads(content)


def get_job_description(client: Groq, text: str) -> JobDescription:
    system_prompt = f"""Extract job information as JSON matching this schema:
{json.dumps(JobDescription.model_json_schema())}

Do not invent information. Use null or empty lists when information is missing."""
    data = get_json_response(
        client,
        system_prompt,
        f"Extract the job information from this text:\n\n{text}",
    )
    return JobDescription.model_validate(data)


def get_resume(client: Groq, text: str) -> Resume:
    system_prompt = f"""Extract resume information as JSON matching this schema:
{json.dumps(Resume.model_json_schema())}

Include skills mentioned anywhere in the resume and include internships as
experience. Do not invent information. Use null or empty lists when information
is missing."""
    data = get_json_response(
        client,
        system_prompt,
        f"Extract information from this resume:\n\n{text}",
    )
    return Resume.model_validate(data)


def get_match(client: Groq, job: JobDescription, resume: Resume) -> MatchResult:
    system_prompt = f"""Compare the resume to the job description fairly.
Return JSON matching this schema:
{json.dumps(MatchResult.model_json_schema())}

Give a score from 0 to 100. Include matching skills, missing important skills,
whether the experience requirement is met, and a short final verdict. Do not
invent information."""
    user_prompt = f"""Job description:
{job.model_dump_json()}

Resume:
{resume.model_dump_json()}"""
    data = get_json_response(client, system_prompt, user_prompt)
    return MatchResult.model_validate(data)


def match_resume_chain(
    client: Groq, job: JobDescription, resume_text: str
) -> tuple[Resume, MatchResult]:
    resume = get_resume(client, resume_text)
    match = get_match(client, job, resume)
    return resume, match
