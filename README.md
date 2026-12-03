# ResumeMatch AI

An explainable AI-powered resume analysis and skill gap assessment application built with Python, FastAPI and Groq.

## Features

- PDF and DOCX document processing
- Schema-constrained LLM information extraction
- Source-grounded job requirements and resume evidence
- Context-aware skill classification
- Exact, alias and directional skill relationship matching
- Alternative requirement handling
- Deterministic skill alignment scoring
- Scope-aware experience assessment
- Personalized skill-gap recommendations
- Asynchronous batch processing
- REST API with Swagger documentation
- Single-page web interface
- Command-line interface
- LLM latency and token usage logging
- Automated unit and integration tests

## Tech Stack

Python 3.12, FastAPI, Groq, Pydantic, asyncio, Pypdf, python-docx, HTML, CSS, JavaScript, pytest, Ruff and uv.

## Architecture

```text
Web UI / CLI
      |
Analysis Service
      |
Document Validation
      |
Structured LLM Extraction
      |
Source Evidence Validation
      |
Hybrid Skill Matching
      |
Deterministic Scoring
      |
Experience Assessment
      |
Recommendations
      |
Analysis Report
```

## Getting Started

Clone the repository:

```bash
git clone https://github.com/harshxengr/ResumeMatch-AI.git
cd ResumeMatch-AI
```

Install dependencies:

```bash
uv sync
```

Configure environment variables:

```bash
cp .env.example .env
```

Add your Groq API key to the `.env` file.

## Run the Web Application

```bash
uv run uvicorn resumematch_ai.api:app --reload
```

- Web interface: http://localhost:8000
- API documentation: http://localhost:8000/docs
- Health check: http://localhost:8000/health

## Run the CLI

Generate fictional sample resumes:

```bash
uv run python examples/generate_samples.py
```

Analyze the sample documents:

```bash
uv run resumematch-ai \
    --job-description examples/job-description.txt \
    --resume-folder examples/resumes
```

## Scoring Methodology

The LLM extracts structured job requirements and resume skills with supporting evidence. Python calculates the final skill alignment score.

- Required skills: 80%
- Preferred skills: 20%

If only one category is specified, it receives the full weight. Experience requirements are evaluated separately.

## Testing

```bash
uv run pytest -v
uv run ruff check .
uv run ruff format --check .
```

Automated tests use mocked LLM responses and do not require external inference calls.

## Privacy and Limitations

- Use synthetic or redacted resumes.
- Extracted document text is sent to Groq for inference.
- Scanned and encrypted PDFs are not supported.
- Skill matching combines exact matching, normalized aliases,
  contextual classification and curated skill relationships.
- Related skills are reported separately and do not increase
  the skill alignment score.
- Contextual evidence validation may produce false positives
  or false negatives.
- Experience assessment uses explicitly stated durations
  with comparable professional scopes.
- Overlapping experience durations are not aggregated.
- LLM extraction may vary across repeated requests.
- Scores represent documented skill alignment,
  not hiring suitability.
- Evidence verification does not independently establish
  professional proficiency.
- The application is intended as a development
  and portfolio demonstration.

## Live Demo

[Launch ResumeMatch AI](https://resumematch-ai-kt0v.onrender.com)

[Interactive API Documentation](https://resumematch-ai-kt0v.onrender.com/docs)

The public demo includes a saved AI analysis of fictional
resumes. Live inference requires a private access token.

The application is hosted on Render's free tier and may
experience cold starts after inactivity.

## Deployment

The application is containerized using Docker and deployed
as a single Render web service.

- Python 3.12 runtime
- Reproducible dependencies using uv.lock
- Non-root container user
- Environment-based secret management
- FastAPI health endpoint
- Protected live inference
- GitHub-based automatic deployments