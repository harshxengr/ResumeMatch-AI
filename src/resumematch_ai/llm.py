import json

from groq import Groq

from .models import JobDescription, MatchResult, Resume


MODEL = "openai/gpt-oss-120b"


def get_json_response(client: Groq, prompt: str) -> dict:
    response = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"},
    )
    content = response.choices[0].message.content
    if not content:
        raise ValueError("The AI returned an empty response.")
    return json.loads(content)


def get_job_description(client: Groq, text: str) -> JobDescription:
    prompt = f"""Extract the important information from this job description.
Return JSON matching this schema:
{json.dumps(JobDescription.model_json_schema())}

Do not invent information. Use null or empty lists when information is missing.

Job description:
{text}"""
    data = get_json_response(client, prompt)
    return JobDescription.model_validate(data)


def get_resume(client: Groq, text: str) -> Resume:
    prompt = f"""Extract information from this resume.
Include skills mentioned anywhere in the resume, and include internships as experience.
Do not invent information. Use null or empty lists when information is missing.
Return JSON matching this schema:
{json.dumps(Resume.model_json_schema())}

Resume:
{text}"""
    data = get_json_response(client, prompt)
    return Resume.model_validate(data)


def get_match(client: Groq, job: JobDescription, resume: Resume) -> MatchResult:
    prompt = f"""Compare this resume with the job description.
Return JSON matching this schema:
{json.dumps(MatchResult.model_json_schema())}

Job description:
{job.model_dump_json()}

Resume:
{resume.model_dump_json()}

Give a score from 0 to 100. Include matching skills, missing important skills,
whether the experience requirement is met, and a short final verdict."""
    data = get_json_response(client, prompt)
    return MatchResult.model_validate(data)
