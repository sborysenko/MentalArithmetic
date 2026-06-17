# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Mental Arithmetic Simulator — a Ukrainian-language PWA for practicing arithmetic (add/subtract/multiply/divide, range 0–100). 100 problems per round. Tracks results per user in AWS DynamoDB.

## Tech Stack

- **Frontend:** Vanilla JS, HTML5, CSS3 — no framework, no build step
- **Backend:** AWS Lambda (Python 3.x), routed via a single Lambda Function URL
- **Database:** AWS DynamoDB (`math_users`, `math_results` tables)

## Development Commands

### Frontend
No build step — open `index.html` directly in a browser or serve with any static file server:
```powershell
python -m http.server 8080
```

### Backend (Lambda functions)
```powershell
# Activate the virtual environment
.\.venv\Scripts\Activate.ps1

# Install dependencies
pip install boto3

# Run a lambda handler locally (requires AWS credentials configured)
python lambdas/lambda_function.py
```

AWS credentials must be configured (`aws configure` or environment variables) to test DynamoDB interactions locally.

### Deploy Lambda
Lambda functions are deployed manually to AWS. The single handler entry point is `lambdas/lambda_function.py`, which routes to `login.py`, `end_round.py`, and `admin.py` based on the `operation` field in the request body.

## Architecture

### Frontend (`index.html`, `admin.html`)
Both are self-contained single-file apps with inline JS and CSS. No external JS dependencies.

`index.html` manages three screens via CSS `display` toggling:
- **Login screen** → authenticates user, stores `user_id`/`user_name` in `localStorage` + cookies
- **Start screen** → shows completed rounds count, starts a new game
- **Game screen** → generates 100 unique arithmetic problems client-side, accepts answers
- **End screen** → shows score, time, list of wrong answers

Problem generation (around line 291): random operations constrained to keep results in 0–100; uniqueness enforced with a `Set`.

`admin.html` is a read-only dashboard showing per-user session history (last 7 days), wrong answers breakdown, and round counts by date.

### Backend (`lambdas/`)

`lambda_function.py` is the single Lambda entry point. It parses `operation` from the JSON body and delegates:

| `operation` | Handler | Description |
|---|---|---|
| `LOGIN` | `login.py` | Upsert user in `math_users`; returns `user_id` (UUID) |
| `END_ROUND` | `end_round.py` | Write session record to `math_results` with Unix timestamp |
| `ADMIN` + sub-op | `admin.py` | `LIST_USERS`, `USER_DETAILS`, `GET_ROUNDS` |

Lambda URL (hardcoded in HTML): `https://vdx3z4yxqg4icip24bo3rwdxzm0uyoci.lambda-url.us-east-1.on.aws/`

### DynamoDB Schema

**`math_users`** — PK: `user_name`
- `user_id` (UUID string)

**`math_results`** — PK: `user_id`, SK: `round_date` (Unix timestamp)
- `duration`, `correct_answers`, `wrong_answers`, `wrong_answers_list` (JSON string), `user_name`, `total_answers`

### Frontend ↔ Backend Contract

All API calls are `POST` with `Content-Type: application/json`. The `operation` field in the body determines routing. Responses are JSON. CORS is handled in the Lambda.
