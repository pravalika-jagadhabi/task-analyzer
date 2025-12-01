# Smart Task Analyzer

## Overview
Smart Task Analyzer is a mini-application (Django backend + vanilla JS frontend) that scores and prioritizes tasks based on Urgency, Importance, Effort, and Dependencies. It includes API endpoints for analyzing a batch of tasks and for returning top suggestions for today.

## Run locally (VS Code)
1. Create and activate virtual environment:
   - `python -m venv venv`
   - Windows: `venv\Scripts\activate`
   - Mac/Linux: `source venv/bin/activate`

2. Install dependencies:
   - `pip install -r requirements.txt`

3. Apply migrations:
   - `python manage.py migrate`

4. Run server:
   - `python manage.py runserver`

5. Open UI:
   - Visit `http://127.0.0.1:8000/` in browser.

## API
- `POST /api/tasks/analyze/` — Accepts JSON array of tasks (or `{ "tasks": [...], "strategy": "smart" }`). Returns list of tasks with `score` and `explanation`.
- `GET /api/tasks/suggest/?tasks=<JSON>&strategy=smart` — Returns top 3 suggested tasks and reasons.

## Task object format
```json
{
  "id": 1,
  "title": "Fix login bug",
  "due_date": "2025-11-30",
  "estimated_hours": 3,
  "importance": 8,
  "dependencies": [2]
}
```

## Algorithm (Design decisions)
- **Urgency**: Calculated from days until due. Overdue tasks receive highest urgency boost.
- **Importance**: Normalized from 1–10 to 0–1.
- **Effort**: Lower estimated hours increase quick-win value (inverse-log).
- **Dependencies**: If a task blocks others, it gains priority.
- **Strategies**: Four strategies provided. `smart` balances urgency & importance; others shift weight toward a single objective.

## Edge cases & validation
- Missing `due_date` treated as far future (low urgency).
- Invalid fields produce warnings in response.
- Circular dependencies are detected and returned in `cycles` field.
- Negative estimated hours are normalized to positive.

## Tests
- Basic unit test provided in `tasks/tests.py` for scoring.

## Notes for recruiters/interviewers
- Clean, modular design: scoring algorithm is in `tasks/scoring.py`.
- Extendable: new strategies can be added in `calculate_scores`.
- Frontend is simple and clear — easily replaceable by React if desired.
