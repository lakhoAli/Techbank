# TechBank Global: 500-question mock interview bank

Includes PostgreSQL schema and idempotent seed script, UTF-8 CSV, and JSON.

## Install
```bash
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f techbank_mock_interview_seed.sql
```

## Verify
```sql
SELECT count(*) FROM interview_questions; -- 500
SELECT c.name, count(*) FROM interview_questions q JOIN interview_categories c ON c.id=q.category_id GROUP BY c.name ORDER BY c.name;
```

## Design
- 12 categories, 100 curated concepts, 5 distinct question styles per concept (definition, application, mistake, tradeoff, production review).
- Difficulty per concept: Beginner 1, Intermediate 2, Advanced 1, Expert 1.
- Answers are concise study guides, not exhaustive scoring rubrics. Review and expand them for high-stakes assessments.
- IDs 1–500 are stable; rerunning the script updates existing rows by ID.
- `model_answer` is educational reference content, not an automatic verification or hiring decision.
- For an existing schema, review table names and migrations before applying.
