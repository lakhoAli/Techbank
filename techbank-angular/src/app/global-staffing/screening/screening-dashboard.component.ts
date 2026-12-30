
import { Component, OnInit, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { HttpErrorResponse } from '@angular/common/http';
import { finalize, Observable } from 'rxjs';

import { ScreeningService } from '../services/screening.service';
import {
  ScreeningCase,
  AuditEvent,
  TECH_CRITERIA,
  ENGLISH_CRITERIA
} from '../models/screening.models';

type AssessmentKind = 'technical' | 'english';

type DecisionType =
  | 'VERIFIED'
  | 'REJECTED'
  | 'REASSESSMENT_REQUIRED'
  | 'SUSPENDED';

@Component({
  selector: 'app-screening-dashboard',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './screening-dashboard.component.html',
  styleUrls: ['./screening-dashboard.component.css']
})
export class ScreeningDashboardComponent implements OnInit {

  private readonly api = inject(ScreeningService);

  private historyRequestId = 0;
  private caseRequestId = 0;

  cases: ScreeningCase[] = [];
  selected: ScreeningCase | null = null;
  events: AuditEvent[] = [];

  loading = false;
  loadingHistory = false;
  busy = false;

  error = '';
  notice = '';

  candidateId = '';
  consent = false;

  kind: AssessmentKind = 'technical';
  assessorId = '';
  scheduleAt = '';

  interviewIds: Record<AssessmentKind, string> = {
    technical: '',
    english: ''
  };

  feedback = '';
  scores: Record<string, number> = {};

  readinessPassed = false;
  readinessNotes = '';

  decisionType: DecisionType = 'VERIFIED';
  decisionReason = '';

  readonly tech = TECH_CRITERIA;
  readonly english = ENGLISH_CRITERIA;

  ngOnInit(): void {
    this.setKind('technical');
    this.refresh();
  }

  get criteria(): Readonly<Record<string, number>> {
    return this.kind === 'technical' ? this.tech : this.english;
  }

  get total(): number {
    return Object.keys(this.criteria).reduce((sum, key) => {
      const value = Number(this.scores[key]);
      return sum + (Number.isFinite(value) ? value : 0);
    }, 0);
  }

  get isValidScores(): boolean {
    const entries = Object.entries(this.criteria);

    return entries.length > 0 &&
      entries.every(([key, maximum]) => {
        const rawValue: unknown = this.scores[key];

        if (rawValue === null || rawValue === undefined || rawValue === '') {
          return false;
        }

        const score = Number(rawValue);

        return Number.isInteger(score) &&
          score >= 0 &&
          score <= maximum;
      }) &&
      this.total <= 100;
  }

  get canSubmitAssessment(): boolean {
    return !!this.selected &&
      !!this.interviewIds[this.kind].trim() &&
      !!this.feedback.trim() &&
      this.isValidScores;
  }

  get canSubmitDecision(): boolean {
    return !!this.selected && !!this.decisionReason.trim();
  }

  setKind(kind: AssessmentKind): void {
    if (this.kind === kind && Object.keys(this.scores).length) {
      return;
    }

    this.kind = kind;

    this.scores = Object.fromEntries(
      Object.keys(this.criteria).map(key => [key, 0])
    );

    this.feedback = '';
  }

  private fail(err: unknown): void {
    const e = err instanceof HttpErrorResponse ? err : null;

    if (!e) {
      this.error = 'An unexpected error occurred. Please retry.';
      return;
    }

    if (e.status === 401) {
      this.error = 'Your session has expired. Please sign in again.';
    } else if (e.status === 403) {
      this.error = 'Your account does not have permission for this operation.';
    } else if (e.status === 404) {
      this.error = 'The requested screening record was not found.';
    } else if (e.status === 409) {
      this.error = typeof e.error?.detail === 'string'
        ? e.error.detail
        : 'This operation conflicts with the current screening status.';
    } else if (e.status === 503) {
      this.error = 'Screening authentication or database integration is not configured.';
    } else if (typeof e.error?.detail === 'string') {
      this.error = e.error.detail;
    } else {
      this.error = 'Request failed. Check the API connection and your permissions.';
    }
  }

  private run<T>(
    request: Observable<T>,
    success: (value: T) => void
  ): void {
    if (this.busy) {
      return;
    }

    this.error = '';
    this.notice = '';
    this.busy = true;

    request.pipe(
      finalize(() => this.busy = false)
    ).subscribe({
      next: success,
      error: err => this.fail(err)
    });
  }

  refresh(): void {
    const requestId = ++this.caseRequestId;

    this.error = '';
    this.loading = true;

    this.api.cases().pipe(
      finalize(() => {
        if (requestId === this.caseRequestId) {
          this.loading = false;
        }
      })
    ).subscribe({
      next: result => {
        if (requestId !== this.caseRequestId) {
          return;
        }

        this.cases = result;

        if (this.selected) {
          const latest = result.find(item => item.id === this.selected?.id);

          if (latest) {
            this.selected = latest;
          } else {
            this.selected = null;
            this.events = [];
            this.historyRequestId++;
          }
        }
      },
      error: err => {
        if (requestId === this.caseRequestId) {
          this.fail(err);
        }
      }
    });
  }

  select(item: ScreeningCase): void {
    this.selected = item;
    this.events = [];
    this.loadHistory(item.id);
  }

  private loadHistory(caseId: string): void {
    const requestId = ++this.historyRequestId;

    this.loadingHistory = true;

    this.api.history(caseId).pipe(
      finalize(() => {
        if (requestId === this.historyRequestId) {
          this.loadingHistory = false;
        }
      })
    ).subscribe({
      next: result => {
        if (
          requestId === this.historyRequestId &&
          this.selected?.id === caseId
        ) {
          this.events = result;
        }
      },
      error: err => {
        if (
          requestId === this.historyRequestId &&
          this.selected?.id === caseId
        ) {
          this.events = [];
          this.fail(err);
        }
      }
    });
  }

  private updated(item: ScreeningCase, message = 'Saved successfully.'): void {
    this.selected = item;
    this.notice = message;

    this.refresh();
    this.loadHistory(item.id);
  }

  create(): void {
    const id = this.candidateId.trim();

    if (!id) {
      this.error = 'Enter a valid candidate ID.';
      return;
    }

    this.run(
      this.api.create(id, this.consent),
      result => {
        this.candidateId = '';
        this.consent = false;
        this.updated(result, 'Screening case created successfully.');
      }
    );
  }

  schedule(): void {
    if (!this.selected) {
      this.error = 'Select a screening case first.';
      return;
    }

    const assessor = this.assessorId.trim();

    if (!assessor || !this.scheduleAt) {
      this.error = 'Assessor and interview date are required.';
      return;
    }

    const date = new Date(this.scheduleAt);

    if (!Number.isFinite(date.getTime())) {
      this.error = 'Enter a valid interview date.';
      return;
    }

    if (date.getTime() <= Date.now()) {
      this.error = 'Interview date must be in the future.';
      return;
    }

    this.run(
      this.api.schedule(
        this.selected.id,
        this.kind,
        assessor,
        date.toISOString()
      ),
      result => {
        this.interviewIds[result.kind] = result.id;
        this.notice = `Interview scheduled successfully. ID: ${result.id}`;
        this.scheduleAt = '';
        this.reloadSelected();
      }
    );
  }

  submitAssessment(): void {
    if (!this.selected) {
      this.error = 'Select a screening case first.';
      return;
    }

    if (!this.canSubmitAssessment) {
      this.error = 'Complete all assessment scores and feedback before submitting.';
      return;
    }

    this.run(
      this.api.assess(
        this.selected.id,
        this.kind,
        this.interviewIds[this.kind].trim(),
        { ...this.scores },
        this.feedback.trim()
      ),
      result => {
        this.notice =
          `Assessment recorded: ${result.total}/100 (${result.passed ? 'pass' : 'below threshold'}).`;

        this.reloadSelected();
      }
    );
  }

  submitReadiness(): void {
    if (!this.selected) {
      this.error = 'Select a screening case first.';
      return;
    }

    if (!this.readinessNotes.trim()) {
      this.error = 'Readiness review notes are required.';
      return;
    }

    this.run(
      this.api.readiness(
        this.selected.id,
        this.readinessPassed,
        this.readinessNotes.trim()
      ),
      () => {
        this.notice = 'Readiness review saved successfully.';
        this.reloadSelected();
      }
    );
  }

  submitDecision(): void {
    if (!this.canSubmitDecision) {
      this.error = 'Select a screening case and enter a decision reason.';
      return;
    }

    this.run(
      this.api.decision(
        this.selected!.id,
        this.decisionType,
        this.decisionReason.trim()
      ),
      result => {
        this.decisionReason = '';
        this.updated(result, `Screening decision saved: ${result.status}.`);
      }
    );
  }

  updateConsent(value: boolean): void {
    if (!this.selected) {
      return;
    }

    this.run(
      this.api.consent(this.selected.id, value),
      result => {
        this.updated(
          result,
          value
            ? 'Employer sharing enabled.'
            : 'Employer sharing consent revoked.'
        );
      }
    );
  }

  reloadSelected(): void {
    if (!this.selected) {
      return;
    }

    const id = this.selected.id;

    this.api.case(id).subscribe({
      next: result => {
        if (this.selected?.id !== id) {
          return;
        }

        this.selected = result;
        this.refresh();
        this.loadHistory(id);
      },
      error: err => this.fail(err)
    });
  }

  trackCase(_: number, item: ScreeningCase): string {
    return item.id;
  }

  trackEvent(_: number, event: AuditEvent): string {
    return event.id;
  }
}
