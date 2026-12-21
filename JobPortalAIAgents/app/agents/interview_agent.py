"""Interview Preparation Agent.

Generates technical, system design, behavioral and architecture/leadership
questions with suggested answers grounded in the candidate's real experience.
"""

from __future__ import annotations

import json
import logging
from typing import Any, List

from app.agents.base import BaseAgent, profile_to_dict
from app.config import Settings
from app.models import CandidateProfile, InterviewPrep, InterviewQuestion, JobPosting
from app.services.safety import UNTRUSTED_DATA_NOTICE, wrap_untrusted

logger = logging.getLogger(__name__)


class InterviewPrepAgent(BaseAgent):
    """Prepares interview questions and suggested answers for a specific job."""

    async def prepare(self, job: JobPosting, profile: CandidateProfile) -> InterviewPrep:
        system_prompt = (
            "You are a senior technical interview coach for Java/Spring Boot/AWS architecture "
            "and leadership roles. Generate interview preparation for the specific job. "
            "Suggested answers must be grounded in the candidate's REAL experience from the "
            "profile - never invent experience. Respond ONLY with a JSON object with exactly "
            "these keys: "
            '"technical_questions", "system_design_questions", "behavioral_questions", '
            '"architecture_leadership_questions" - each an array of objects with keys '
            '"question" (string) and "suggested_answer" (string). Provide 5-8 items per '
            "category. " + UNTRUSTED_DATA_NOTICE
        )
        user_prompt = json.dumps(
            {
                "candidate_profile": profile_to_dict(profile),
                "job": {
                    "title": job.title,
                    "company": job.company,
                    # Untrusted content is explicitly delimited for the LLM.
                    "description": wrap_untrusted(job.description),
                },
            },
            indent=2,
        )
        data = await self._llm_json(system_prompt, user_prompt, max_tokens=4500)
        if data:
            try:
                return InterviewPrep(
                    technical_questions=self._questions(data.get("technical_questions")),
                    system_design_questions=self._questions(data.get("system_design_questions")),
                    behavioral_questions=self._questions(data.get("behavioral_questions")),
                    architecture_leadership_questions=self._questions(
                        data.get("architecture_leadership_questions")
                    ),
                    analysis_mode="llm",
                )
            except Exception as exc:
                logger.warning("Could not normalize LLM interview prep: %s", exc)
        return self.heuristic_prep()

    @staticmethod
    def _questions(raw: Any) -> List[InterviewQuestion]:
        items: List[InterviewQuestion] = []
        for entry in raw or []:
            if isinstance(entry, dict) and entry.get("question"):
                items.append(
                    InterviewQuestion(
                        question=str(entry["question"]),
                        suggested_answer=str(entry.get("suggested_answer") or ""),
                    )
                )
            elif isinstance(entry, str):
                items.append(InterviewQuestion(question=entry))
        return items

    def heuristic_prep(self) -> InterviewPrep:
        """Curated question bank grounded in the candidate's real experience."""
        return InterviewPrep(
            technical_questions=TECHNICAL_QUESTIONS,
            system_design_questions=SYSTEM_DESIGN_QUESTIONS,
            behavioral_questions=BEHAVIORAL_QUESTIONS,
            architecture_leadership_questions=ARCHITECTURE_QUESTIONS,
            analysis_mode="heuristic",
        )


# ---------------------------------------------------------------------- #
# Curated fallback question bank (answers reference real resume experience)
# ---------------------------------------------------------------------- #
TECHNICAL_QUESTIONS = [
    InterviewQuestion(
        question="How would you diagnose and fix a memory leak in a production Spring Boot service?",
        suggested_answer=(
            "Start with Spring Boot Actuator metrics and Grafana dashboards to confirm the leak "
            "pattern (old-gen growth after GC). Take a heap dump with jmap and analyze the "
            "dominator tree with Eclipse MAT to find retention paths. Common culprits: unbounded "
            "in-memory caches, ThreadLocal misuse and listener leaks. At Technology Control "
            "Company I introduced centralized Actuator/Prometheus/Grafana monitoring, cutting "
            "issue investigation time by ~35%."
        ),
    ),
    InterviewQuestion(
        question="Explain Kafka delivery semantics. How did you guarantee reliable event processing?",
        suggested_answer=(
            "Kafka gives at-most-once, at-least-once and exactly-once (transactions/idempotent "
            "producers) semantics. On the AML platform we used at-least-once delivery with "
            "idempotent consumers plus the Transactional Outbox pattern, so events are published "
            "atomically with the database transaction - no dual-write problem - and Saga "
            "orchestration coordinates cross-service workflows with compensation."
        ),
    ),
    InterviewQuestion(
        question="What are the trade-offs between synchronous REST and event-driven microservice communication?",
        suggested_answer=(
            "REST is simple, great for queries and immediate consistency needs, but couples "
            "availability of callers and callee. Events decouple producers and consumers, "
            "improving resilience and scalability, at the cost of eventual consistency, "
            "ordering/retry/DLQ complexity. I use REST for synchronous reads and Kafka with "
            "Saga/Outbox for transactional workflows - exactly the split I applied on the FIU "
            "AML platform."
        ),
    ),
    InterviewQuestion(
        question="How would you secure a Spring Boot microservices platform?",
        suggested_answer=(
            "Centralize authentication with OAuth2/JWT via an API gateway, use Spring Security "
            "for authorization, mTLS between services, secrets in a vault, strict input "
            "validation and audit logging. I implemented Spring Security with JWT and OAuth2 on "
            "the AML platform's 10+ microservices, including token rotation and least-privilege "
            "service accounts."
        ),
    ),
    InterviewQuestion(
        question="Walk me through your approach to database and query performance tuning.",
        suggested_answer=(
            "Measure first: slow-query logs, execution plans, then index/query redesign, "
            "caching and ORM tuning. On the AML platform I cut API response time from ~2.4s to "
            "under 900ms using Redis caching, SQL optimization and Hibernate tuning. Earlier, I "
            "reduced Oracle report generation from ~15 minutes to under 5 minutes through query "
            "rewrites and indexing."
        ),
    ),
    InterviewQuestion(
        question="Explain the Transactional Outbox pattern and why you used it.",
        suggested_answer=(
            "Instead of writing to the database and publishing to Kafka as two separate steps "
            "(which can fail between them), you write the event to an outbox table in the same "
            "local transaction; a relay publishes it to Kafka and consumers process it "
            "idempotently. This guarantees no lost or phantom events. I used it together with "
            "Saga orchestration for reliable event-driven processing on the AML platform."
        ),
    ),
    InterviewQuestion(
        question="Describe your CI/CD approach for microservices.",
        suggested_answer=(
            "Containerized builds with Docker, Jenkins pipelines running JUnit/Mockito test "
            "suites and static analysis, immutable artifacts promoted through environments, "
            "canary/blue-green deployments and monitoring gates before full rollout. I have "
            "contributed to CI/CD automation and production support in Agile cross-functional "
            "teams across my last three roles."
        ),
    ),
    InterviewQuestion(
        question="Tell me about your experience with RAG and LLM integration.",
        suggested_answer=(
            "I built an end-to-end enterprise RAG pipeline: document ingestion (PDF, DOCX, TXT, "
            "Excel), chunking, vector indexing, semantic retrieval and Groq LLM integration for "
            "secure, context-aware enterprise search - plus the AI chat, authentication, "
            "administration and audit modules around it, following Clean Architecture and SOLID "
            "principles."
        ),
    ),
]

SYSTEM_DESIGN_QUESTIONS = [
    InterviewQuestion(
        question="Design a crypto trading platform with reliable buy/sell workflows.",
        suggested_answer=(
            "Decompose into order, wallet, pricing (external feed like Fuze), KYC/profile (CPS) "
            "and rule/decision services. Use Kafka events with Saga orchestration for "
            "distributed buy/sell/refund workflows, idempotency keys to prevent double "
            "execution, Redis for price caching, and outbox-pattern publishing. This mirrors my "
            "current work on Wealth Crypto Gold Money at Systems Limited."
        ),
    ),
    InterviewQuestion(
        question="Design an event-driven transaction monitoring system for a bank.",
        suggested_answer=(
            "Ingest transactions via Kafka, run streaming detection rules and case-management "
            "microservices, persist to PostgreSQL with CQRS-style read models, and expose "
            "investigation workflows via REST. Ensure exactly-once processing with idempotent "
            "consumers, and full auditability. I delivered exactly this shape on the government "
            "FIU/AML platform with 10+ Spring Boot microservices."
        ),
    ),
    InterviewQuestion(
        question="Design a URL shortener at scale.",
        suggested_answer=(
            "Base62-encoded keys generated via a distributed counter or hash with collision "
            "retry; redirect service backed by Redis cache in front of a sharded SQL store; "
            "rate limiting at the edge; analytics via async event streaming. Read-heavy "
            "workload means cache-first design and eventual consistency for click metrics."
        ),
    ),
    InterviewQuestion(
        question="Design a multi-region, highly available system on AWS.",
        suggested_answer=(
            "Route53 latency-based routing, EKS clusters per region, RDS with cross-region read "
            "replicas and promotion runbooks, Kafka mirroring for event continuity, S3 "
            "cross-region replication, and clear RTO/RPO targets. Health checks and automated "
            "failover, with observability (Prometheus/Grafana) across regions - patterns I have "
            "applied in containerized AWS deployments."
        ),
    ),
    InterviewQuestion(
        question="Design an enterprise document search platform with semantic retrieval.",
        suggested_answer=(
            "Document ingestion pipeline with OCR/format handling, chunking strategy tuned for "
            "recall, embeddings stored in a vector database, hybrid keyword + semantic retrieval "
            "with re-ranking, and an LLM layer with strict access control and audit logging. I "
            "built this as an enterprise AI RAG platform with Groq LLM integration and vector "
            "search."
        ),
    ),
]

BEHAVIORAL_QUESTIONS = [
    InterviewQuestion(
        question="Tell me about a time you led a team through a challenging delivery.",
        suggested_answer=(
            "On the government AML platform we had to deliver 10+ microservices for "
            "transaction monitoring under regulatory deadlines. I led backend workstreams, "
            "coordinated with architects and business users, and we delivered with Kafka-based "
            "event processing and measurable performance wins (2.4s to <900ms API response)."
        ),
    ),
    InterviewQuestion(
        question="Describe a technical disagreement and how you resolved it.",
        suggested_answer=(
            "I promote decisions backed by data: small prototypes, benchmarks and written ADRs. "
            "When teams disagreed on synchronous vs event-driven integration, I benchmarked "
            "both against our latency and reliability targets and we adopted a hybrid - REST "
            "for reads, Kafka/Saga for transactional flows."
        ),
    ),
    InterviewQuestion(
        question="Tell me about a time you improved a process or system measurably.",
        suggested_answer=(
            "I introduced centralized monitoring with Spring Boot Actuator, Prometheus and "
            "Grafana on our AI platform, which reduced issue investigation time by ~35%. On the "
            "AML platform, performance tuning cut API response times from ~2.4s to under 900ms."
        ),
    ),
    InterviewQuestion(
        question="How do you mentor and develop engineers?",
        suggested_answer=(
            "Through structured code reviews, pairing on design documents, and gradual "
            "ownership transfer - letting engineers lead smaller services first. I also run "
            "knowledge-sharing sessions; mentoring is how I scale myself as a lead."
        ),
    ),
    InterviewQuestion(
        question="Describe a production incident you handled.",
        suggested_answer=(
            "A latency spike on critical investigation APIs: I used Grafana dashboards to "
            "isolate a slow query path amplified by an N+1 Hibernate pattern, applied caching "
            "and query fixes, and added a regression test plus an alert threshold so we would "
            "catch it before users did."
        ),
    ),
]

ARCHITECTURE_QUESTIONS = [
    InterviewQuestion(
        question="How do you decide when to split a monolith into microservices?",
        suggested_answer=(
            "Look for domain boundaries (DDD), independent scaling/deployment needs and team "
            "topology. Split when a bounded context has genuinely different change velocity or "
            "scaling profiles - not just for fashion. I have taken services out of monolithic "
            "enterprise systems (incentive platform, AML platform) using strangler-style "
            "incremental extraction."
        ),
    ),
    InterviewQuestion(
        question="How do you drive architecture governance across teams?",
        suggested_answer=(
            "Lightweight, written governance: ADRs, architecture review boards for significant "
            "changes, shared design principles (Clean Architecture, SOLID) and paved-road "
            "templates for new services. My TOGAF-informed background helps me align solution "
            "architecture with enterprise architecture."
        ),
    ),
    InterviewQuestion(
        question="How do you approach build-vs-buy decisions?",
        suggested_answer=(
            "Total cost of ownership vs strategic differentiation: buy commodities (auth, "
            "monitoring), build what differentiates the business. Factor integration cost, "
            "vendor lock-in and exit strategies. For example, we integrated Fuze for crypto "
            "prices rather than building a pricing engine - our value was in the workflows."
        ),
    ),
    InterviewQuestion(
        question="How do you balance hands-on coding with leadership responsibilities?",
        suggested_answer=(
            "I stay hands-on in architecture-critical code, reviews and spikes, while "
            "delegating feature delivery with clear checkpoints. This keeps my technical "
            "judgment sharp and builds team capability - the balance I have maintained from "
            "Senior Java Consultant through Principal Consultant roles."
        ),
    ),
    InterviewQuestion(
        question="How would you define a migration roadmap for a legacy platform?",
        suggested_answer=(
            "Domain analysis first, then strangler-fig extraction prioritized by business value "
            "and risk, with anti-corruption layers at the seams, parallel-run verification and "
            "rollback plans. I applied this moving enterprise incentive and AML workloads from "
            "legacy Java EE to Spring Boot microservices."
        ),
    ),
]
