
import {
  Component,
  EventEmitter,
  Input,
  Output,
  inject
} from '@angular/core';
import { CommonModule } from '@angular/common';
import { HttpClient } from '@angular/common/http';

@Component({
  selector: 'app-career-insights',
  standalone: true,
  imports: [CommonModule],
  template: `
    <section class="insights-container">

      <div class="page-heading">
        <span class="eyebrow">AI CAREER ASSISTANT</span>
        <h1>Career Insights</h1>
        <p>Discover your strengths and find opportunities that match your experience.</p>
      </div>

      <section class="insights-card">
        <h2>AI Career Analysis</h2>
        <p>
          Get personalized recommendations based on your professional profile.
        </p>

        <button
          type="button"
          class="primary-button"
          [disabled]="busy"
          (click)="analyzeCareer()">
          {{ busy ? 'Analyzing...' : 'Generate Career Insights' }}
        </button>
      </section>

      <section class="insights-card">
        <h2>Job Matching</h2>
        <p>Analyze how well a job matches your professional profile.</p>

        <input
          type="text"
          placeholder="Enter job ID"
          #jobInput
        />

        <button
          type="button"
          class="primary-button"
          [disabled]="busy || !jobInput.value.trim()"
          (click)="matchJob(jobInput.value)">
          Match Job
        </button>
      </section>

      <div class="error-message" *ngIf="error">
        {{ error }}
      </div>

      <section class="result-card" *ngIf="result">
        <h2>Analysis Results</h2>
        <pre>{{ result | json }}</pre>
      </section>

      <button
        type="button"
        class="secondary-button"
        (click)="selectJobs.emit()">
        Explore Jobs
      </button>

    </section>
  `,

  styles: [`
    .insights-container {
      padding: 24px;
    }

    .page-heading {
      margin-bottom: 25px;
    }

    .eyebrow {
      color: #6366f1;
      font-size: 12px;
      font-weight: bold;
      letter-spacing: 1px;
    }

    h1 {
      color: #1e293b;
      margin: 10px 0;
    }

    .page-heading p,
    .insights-card p {
      color: #64748b;
    }

    .insights-card,
    .result-card {
      background: white;
      border: 1px solid #e2e8f0;
      border-radius: 12px;
      padding: 24px;
      margin-bottom: 20px;
    }

    .insights-card h2,
    .result-card h2 {
      color: #334155;
    }

    input {
      display: block;
      width: 100%;
      max-width: 400px;
      padding: 12px;
      margin: 15px 0;
      border: 1px solid #cbd5e1;
      border-radius: 8px;
      box-sizing: border-box;
    }

    button {
      padding: 11px 18px;
      border: none;
      border-radius: 8px;
      cursor: pointer;
      margin-top: 10px;
    }

    button:disabled {
      opacity: 0.6;
      cursor: not-allowed;
    }

    .primary-button {
      background: #2563eb;
      color: white;
    }

    .secondary-button {
      background: #e2e8f0;
      color: #1e293b;
    }

    .error-message {
      color: #dc2626;
      margin: 15px 0;
    }

    .result-card pre {
      white-space: pre-wrap;
      overflow-wrap: anywhere;
    }
  `]
})
export class CareerInsightsComponent {

  private http = inject(HttpClient);

  @Input() jobId: string | null = null;

  @Output() selectJobs = new EventEmitter<void>();

  busy = false;
  error = '';
  result: unknown = null;

  private readonly apiUrl = '/api';

  analyzeCareer(): void {
    this.busy = true;
    this.error = '';
    this.result = null;

    this.http.post(
      `${this.apiUrl}/career/insights`,
      {}
    ).subscribe({
      next: response => {
        this.result = response;
        this.busy = false;
      },
      error: err => {
        this.error =
          err.error?.detail || 'Unable to generate career insights.';
        this.busy = false;
      }
    });
  }

  matchJob(jobId: string): void {
    if (!jobId.trim()) {
      return;
    }

    this.busy = true;
    this.error = '';
    this.result = null;

    this.http.post(
      `${this.apiUrl}/jobs/${encodeURIComponent(jobId)}/match`,
      {}
    ).subscribe({
      next: response => {
        this.result = response;
        this.busy = false;
      },
      error: err => {
        this.error =
          err.error?.detail || 'Unable to match this job.';
        this.busy = false;
      }
    });
  }
}
