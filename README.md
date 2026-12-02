# ResumeMatch AI

A small command-line program that compares resumes with a job description using
the Groq API. It supports PDF and DOCX resumes.

## Start the project

1. Install [uv](https://docs.astral.sh/uv/) if it is not installed.
2. In the project folder, install dependencies:

   ```bash
   uv sync
   ```

3. Copy `.env.example` to `.env` and add your Groq API key:

   ```bash
   cp .env.example .env
   ```

4. Put your job description in a text file named `job-description.txt`.
5. Put PDF or DOCX resumes in a folder named `resumes`.
6. Run:

   ```bash
   uv run python main.py --job-description job-description.txt --resume-folder resumes
   ```

The program prints each candidate's match score and details, ranked from highest
score to lowest.

## How matching works

1. The AI turns the job description into structured job details.
2. For each resume, the AI extracts structured candidate details.
3. Those details and the job details are passed to the AI to create a match score.

The job description is processed once. The resume details from step 2 are passed
directly into step 3.

## Run tests

```bash
uv run --group dev pytest
```

## Code layout

- `models.py`: Data models for jobs, resumes, and match results
- `config.py`: Loads the Groq API key
- `document_reader.py`: Reads PDF, DOCX, and text files
- `llm.py`: Sends prompts to Groq and parses the responses
- `cli.py`: Runs the program
