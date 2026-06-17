# Mental Arithmetic Simulator

A Ukrainian-language PWA for practicing mental arithmetic. Generates 100 unique problems per round covering addition, subtraction, multiplication, and division (results in the 0–100 range). Tracks per-user results in AWS DynamoDB.

## Features

- 100 unique arithmetic problems per round, generated client-side
- Operations: `+`, `-`, `×`, `÷` with results constrained to 0–100
- Per-user result history (score, duration, wrong answers)
- Session resume — progress is saved after each problem so a round can continue after a page reload
- Admin dashboard with per-user history, wrong-answer breakdown, and daily round counts

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Vanilla JS, HTML5, CSS3 — no framework, no build step |
| Backend | AWS Lambda (Python 3.x), single Function URL |
| Database | AWS DynamoDB |

## Project Structure

```
index.html          # Main game (login → start → game → results)
admin.html          # Read-only admin dashboard
lambdas/
  lambda_function.py  # Entry point — routes by `operation` field
  login.py            # LOGIN handler
  end_round.py        # END_ROUND handler
  end_turn.py         # END_TURN handler (saves mid-round progress)
  admin.py            # ADMIN handler (LIST_USERS, USER_DETAILS, GET_ROUNDS)
```

## DynamoDB Tables

**`math_users`** — PK: `user_name`
| Attribute | Type | Description |
|---|---|---|
| `user_name` | String | Primary key |
| `user_id` | String | UUID assigned on first login |

**`math_results`** — PK: `user_id`, SK: `round_date`
| Attribute | Type | Description |
|---|---|---|
| `user_id` | String | |
| `round_date` | Number | Unix timestamp of round start |
| `user_name` | String | |
| `duration` | Number | Seconds |
| `total_answers` | Number | |
| `correct_answers` | Number | |
| `wrong_answers` | Number | |
| `wrong_answers_list` | String | JSON array of missed problems |

**`math_session`** — PK: `user_id`

Stores in-progress round state (same fields as `math_results`, minus `total_answers`). Cleared on round completion.

## API

All requests are `POST` to the Lambda Function URL with `Content-Type: application/json`. The `operation` field in the body determines routing.

### LOGIN
```json
{ "operation": "LOGIN", "content": "<user_name>" }
```
Upserts the user in `math_users`. Returns `user_id` and any in-progress session from `math_session`.

### END_TURN
```json
{
  "operation": "END_TURN",
  "content": {
    "user_id": "...",
    "round_date": 1234567890,
    "correct_answers": 42,
    "wrong_answers": 3,
    "wrong_answers_list": [...],
    "duration": 120
  }
}
```
Saves current mid-round progress to `math_session` for resume support.

### END_ROUND
```json
{
  "operation": "END_ROUND",
  "content": {
    "user_id": "...",
    "user_name": "...",
    "start_time": "2024-01-01T12:00:00Z",
    "duration": 300,
    "total_answers": 100,
    "correct_answers": 95,
    "wrong_answers": 5,
    "wrong_answers_list": [...]
  }
}
```
Writes the completed round to `math_results` and clears `math_session`.

### ADMIN
```json
{ "operation": "ADMIN", "content": { "operation": "<sub-op>", "content": {...} } }
```

| Sub-operation | Description |
|---|---|
| `LIST_USERS` | Returns all users from `math_users` |
| `USER_DETAILS` | Sessions for a user in the last 7 days + any in-progress session |
| `GET_ROUNDS` | Count of completed rounds today (timezone-aware) |

## Local Development

### Frontend

No build step required — open `index.html` directly in a browser, or serve it:

```powershell
python -m http.server 8080
```

### Backend

```powershell
# Activate virtual environment
.\.venv\Scripts\Activate.ps1

# Install dependencies
pip install boto3

# Run locally (requires AWS credentials)
python lambdas/lambda_function.py
```

AWS credentials must be configured (`aws configure` or environment variables) to connect to DynamoDB.

### Deploy

The Lambda function is deployed manually. Upload `lambdas/` to AWS Lambda and set the handler to `lambda_function.lambda_handler`.
