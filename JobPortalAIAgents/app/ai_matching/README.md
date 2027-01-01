# TechBank Global - AI Matching Module

## Purpose

Centralized package for candidate-job matching, recruiter-facing
candidate-vacancy evaluation, semantic ranking, and job ingestion.

The module delegates to existing implementations and preserves
their individual scoring logic.

## Architecture

### 1. Agents

- `agents/match_agent.py`
  Candidate-facing job matching.
  Uses skill coverage, target roles, seniority, feedback,
  and optional LLM/semantic analysis.

- `agents/job_search_agent.py`
  Job discovery and candidate-facing job search.

### 2. Services

- `services/matching_orchestrator.py`
  Coordinates existing matching implementations.
  Does not combine or recalculate scores.

- `services/candidate_job_matcher.py`
  Recruiter-facing candidate-to-vacancy evaluation.

### 3. Intelligence

- `intelligence/semantic_engine.py`
  Database candidate semantic ranking.
  Supports lexical fallback and optional local embeddings.

### 4. Ingestion

- `ingestion/ingestion_service.py`
  Existing job ingestion workflow.

- `ingestion/job_normalizer.py`
  Reserved for a future normalization implementation.

### 5. API

- `api/intelligence_router.py`
  Existing intelligence endpoints.
  Not registered in the main application.

- `api/matching_router.py`
  Reserved for future matching endpoints.

- `api/screening_router.py`
  Reserved for future AI screening endpoints.

## Existing integration boundaries

Job-board providers remain in:

- `app/services/job_boards/`
- `app/adapters/`

They must not be duplicated under this package.

Human-led screening and verified talent marketplace workflows
remain under:

- `app/global_staffing_extension/`

These workflows are separate from AI screening.

## Scoring boundaries

Three matching workflows remain independent:

1. Candidate-facing job match score.
2. Recruiter-facing candidate-vacancy score.
3. Database semantic ranking score.

Their scoring formulas and outputs must not be silently combined.

Compatibility scores are not technical assessment scores,
English assessment scores, or verified-candidate status.

## Security and activation

The intelligence router is not automatically registered.

Do not activate matching or screening routers without reviewing
authentication, authorization, candidate ownership, and API contracts.

Human hiring decisions remain human-led.

## Development policy

- Preserve legacy compatibility wrappers while consumers migrate.
- Avoid duplicate scoring implementations.
- Keep unused extension points inactive.
- Preserve backups before modifying existing implementations.
- Verify changes statically when Python runtime verification
  is unavailable.
