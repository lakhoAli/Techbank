
import { CommonModule } from '@angular/common';
import { Component, inject } from '@angular/core';
import { Router, RouterLink, RouterLinkActive } from '@angular/router';
import { forkJoin, of } from 'rxjs';
import { catchError, finalize } from 'rxjs/operators';

import { AuthService } from '../core/auth.service';
import { RecruitmentService } from '../core/recruitment.service';

interface DashboardRecord {
  id?: number;
  name?: string;
  full_name?: string;
  candidate_name?: string;
  vacancy_title?: string;
  title?: string;
  stage?: string;
  status?: string;
  email?: string;
  created_at?: string;
  updated_at?: string;
  [key: string]: unknown;
}

interface DashboardData {
  candidates: DashboardRecord[];
  clients: DashboardRecord[];
  vacancies: DashboardRecord[];
  pipeline: DashboardRecord[];
}

@Component({
  selector: 'app-recruiter-dashboard',
  standalone: true,
  imports: [
    CommonModule,
    RouterLink,
    RouterLinkActive
  ],
  template: `
    <div class="recruiter-shell">

      <!-- Sidebar -->
      <aside class="side">

        <div class="brand">
          <span>TechBank</span>
          <small>Recruitment Portal</small>
        </div>

        <div class="section-label">WORKSPACE</div>

        <nav>
          <a
            routerLink="/recruiter"
            routerLinkActive="active"
            [routerLinkActiveOptions]="{ exact: true }">
            Dashboard
          </a>

          <a routerLink="/recruiter/candidates"
             routerLinkActive="active">
            Candidates
          </a>

          <a routerLink="/recruiter/clients"
             routerLinkActive="active">
            Clients
          </a>

          <a routerLink="/recruiter/vacancies"
             routerLinkActive="active">
            Vacancies
          </a>

          <a routerLink="/recruiter/pipeline"
             routerLinkActive="active">
            Recruitment Pipeline
          </a>

          <div class="section-label">MANAGEMENT</div>

          <a routerLink="/recruiter/crm">CRM</a>
          <a routerLink="/recruiter/staffing">Staffing</a>
          <a routerLink="/recruiter/onboarding">Onboarding</a>
          <a routerLink="/recruiter/timesheets">Timesheets</a>
          <a routerLink="/recruiter/billing">Billing</a>
          <a routerLink="/recruiter/analytics">Analytics</a>
          <a routerLink="/recruiter/global-staffing">
            Global Staffing
          </a>
          <a routerLink="/recruiter/technical-screening">
            Technical Screening
          </a>
          <a routerLink="/recruiter/english-assessment">
            English Assessment
          </a>
        </nav>

        <button class="signout" type="button" (click)="logout()">
          Sign out
        </button>

      </aside>

      <!-- Main content -->
      <main class="content">

        <header class="heading">
          <div>
            <h1>Recruiter Dashboard</h1>
            <p>Overview of your recruitment activities.</p>
          </div>

          <button
            class="refresh"
            type="button"
            (click)="loadDashboard()"
            [disabled]="loading">
            {{ loading ? 'Refreshing...' : 'Refresh' }}
          </button>
        </header>

        <!-- Messages -->
        <div class="notice" *ngIf="successMessage">
          {{ successMessage }}
        </div>

        <div class="notice error" *ngIf="errorMessage">
          {{ errorMessage }}
        </div>

        <!-- Loading -->
        <div class="notice" *ngIf="loading">
          Loading dashboard data...
        </div>

        <!-- Statistics -->
        <section class="stats">

          <article class="stat">
            <span>Total Candidates</span>
            <h2>{{ data.candidates.length }}</h2>
          </article>

          <article class="stat">
            <span>Total Clients</span>
            <h2>{{ data.clients.length }}</h2>
          </article>

          <article class="stat">
            <span>Total Vacancies</span>
            <h2>{{ data.vacancies.length }}</h2>
          </article>

          <article class="stat">
            <span>Pipeline Records</span>
            <h2>{{ data.pipeline.length }}</h2>
          </article>

        </section>

        <!-- Dashboard panels -->
        <section class="grid">

          <!-- Pipeline overview -->
          <article class="panel">

            <div class="panelhead">
              <h2>Recruitment Pipeline</h2>
              <a routerLink="/recruiter/pipeline">View pipeline</a>
            </div>

            <div
              class="stage"
              *ngFor="let stage of stages">

              <div class="stagehead">
                <span>{{ stage }}</span>
                <strong>{{ getStageCount(stage) }}</strong>
              </div>

              <div class="track">
                <div
                  class="fill"
                  [style.width.%]="getStagePercentage(stage)">
                </div>
              </div>

            </div>

            <p class="footnote" *ngIf="data.pipeline.length === 0">
              No pipeline records are available yet.
            </p>

          </article>

          <!-- Quick insights -->
          <article class="panel">

            <div class="panelhead">
              <h2>Quick Insights</h2>
            </div>

            <div class="insight">
              <div>
                <strong>{{ data.candidates.length }}</strong>
                <span>Registered candidates</span>
              </div>
              <span class="badge">Candidates</span>
            </div>

            <div class="insight">
              <div>
                <strong>{{ data.vacancies.length }}</strong>
                <span>Available vacancy records</span>
              </div>
              <span class="badge">Vacancies</span>
            </div>

            <div class="insight">
              <div>
                <strong>{{ getStageCount('Interview') }}</strong>
                <span>Candidates in interview stage</span>
              </div>
              <span class="badge">Interviews</span>
            </div>

            <div class="insight">
              <div>
                <strong>{{ getStageCount('Hired') }}</strong>
                <span>Hired candidates</span>
              </div>
              <span class="badge">Hired</span>
            </div>

          </article>

        </section>

        <!-- Recent pipeline activity -->
        <section class="panel detail">

          <div class="panelhead">
            <h2>Recent Pipeline Records</h2>
            <a routerLink="/recruiter/pipeline">View all</a>
          </div>

          <div *ngIf="data.pipeline.length === 0" class="footnote">
            No pipeline activity is available.
          </div>

          <div
            class="insight"
            *ngFor="let item of recentPipeline">

            <div>
              <strong>
                {{ item.candidate_name || item.name || 'Candidate' }}
              </strong>

              <span>
                {{ item.vacancy_title || item.title || 'No vacancy specified' }}
              </span>
            </div>

            <span class="badge">
              {{ item.stage || item.status || 'Pending' }}
            </span>

          </div>

        </section>

        <footer class="footnote">
          TechBank Global Recruitment Management
        </footer>

      </main>

    </div>
  `
})
export class DashboardComponent {

  private readonly api = inject(RecruitmentService);
  private readonly auth = inject(AuthService);
  private readonly router = inject(Router);

  loading = false;
  errorMessage = '';
  successMessage = '';

  data: DashboardData = {
    candidates: [],
    clients: [],
    vacancies: [],
    pipeline: []
  };

  readonly stages = [
    'Sourced',
    'Applied',
    'Screening',
    'Shortlisted',
    'Interview',
    'Offer',
    'Hired'
  ];

  constructor() {
    this.loadDashboard();
  }

  get recentPipeline(): DashboardRecord[] {
    return [...this.data.pipeline].slice(-5).reverse();
  }

  loadDashboard(): void {
    this.loading = true;
    this.errorMessage = '';
    this.successMessage = '';

    forkJoin({
      candidates: this.api.list<DashboardRecord>('candidates').pipe(
        catchError(() => {
          this.errorMessage = 'Unable to load candidates.';
          return of([]);
        })
      ),

      clients: this.api.list<DashboardRecord>('clients').pipe(
        catchError(() => {
          this.errorMessage = 'Unable to load clients.';
          return of([]);
        })
      ),

      vacancies: this.api.list<DashboardRecord>('vacancies').pipe(
        catchError(() => {
          this.errorMessage = 'Unable to load vacancies.';
          return of([]);
        })
      ),

      pipeline: this.api.list<DashboardRecord>('pipeline').pipe(
        catchError(() => {
          this.errorMessage = 'Unable to load pipeline records.';
          return of([]);
        })
      )
    })
    .pipe(
      finalize(() => {
        this.loading = false;
      })
    )
    .subscribe({
      next: result => {
        this.data = result;
      },
      error: () => {
        this.errorMessage = 'Unable to load dashboard data.';
      }
    });
  }

  getStageCount(stage: string): number {
    return this.data.pipeline.filter(item =>
      (item.stage || '').toLowerCase() === stage.toLowerCase()
    ).length;
  }

  getStagePercentage(stage: string): number {
    if (this.data.pipeline.length === 0) {
      return 0;
    }

    return (this.getStageCount(stage) / this.data.pipeline.length) * 100;
  }

  logout(): void {
    this.auth.logout();
    this.router.navigate(['/login']);
  }
}
