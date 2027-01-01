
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
  templateUrl: './dashboard.component.html',
  styleUrls: ['./dashboard.component.css']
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
