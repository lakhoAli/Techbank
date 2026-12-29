
import {
  Component,
  OnInit,
  inject
} from '@angular/core';

import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';

import { takeUntilDestroyed } from '@angular/core/rxjs-interop';

import {
  forkJoin,
  Observable,
  of
} from 'rxjs';

import {
  catchError,
  finalize
} from 'rxjs/operators';

import {
  AnalyticsService,
  Overview,
  Funnel,
  HireTime,
  Utilization,
  Revenue,
  ClientRevenue,
  RecruiterPerformance
} from './analytics.service';

@Component({
  standalone: true,
  imports: [CommonModule, FormsModule, RouterLink],
  templateUrl: './analytics.component.html',
  styleUrl: './analytics.component.css'
})
export class AnalyticsComponent implements OnInit {

  private api = inject(AnalyticsService);

  overview: Overview | null = null;
  funnel: Funnel | null = null;
  hire: HireTime | null = null;
  util: Utilization | null = null;
  revenue: Revenue | null = null;
  clients: ClientRevenue | null = null;
  recruiters: RecruiterPerformance | null = null;

  errors: string[] = [];

  loading = false;
  utilLoading = false;

  start = '';
  end = '';

  dateError = '';

  ngOnInit(): void {
    const today = new Date();

    const monthStart = new Date(
      today.getFullYear(),
      today.getMonth(),
      1
    );

    this.start = this.localDate(monthStart);
    this.end = this.localDate(today);

    this.refresh();
  }

  // --------------------------------
  // Date handling
  // --------------------------------

  private localDate(date: Date): string {
    return [
      date.getFullYear(),
      String(date.getMonth() + 1).padStart(2, '0'),
      String(date.getDate()).padStart(2, '0')
    ].join('-');
  }

  get today(): string {
    return this.localDate(new Date());
  }

  isDateRangeValid(): boolean {

    this.dateError = '';

    if (!this.start || !this.end) {
      this.dateError = 'Please select both start and end dates.';
      return false;
    }

    const datePattern = /^\d{4}-\d{2}-\d{2}$/;

    if (!datePattern.test(this.start) ||
        !datePattern.test(this.end)) {
      this.dateError = 'Please enter valid dates.';
      return false;
    }

    const startDate = new Date(this.start + 'T00:00:00');
    const endDate = new Date(this.end + 'T00:00:00');

    if (
      Number.isNaN(startDate.getTime()) ||
      Number.isNaN(endDate.getTime()) ||
      this.localDate(startDate) !== this.start ||
      this.localDate(endDate) !== this.end
    ) {
      this.dateError = 'Invalid calendar date.';
      return false;
    }

    if (this.start > this.end) {
      this.dateError = 'Start date cannot be after end date.';
      return false;
    }

    return true;
  }

  // --------------------------------
  // API error handling
  // --------------------------------

  private handleError<T>(
    message: string
  ): (error: unknown) => Observable<T | null> {

    return () => {
      this.errors.push(message);
      return of(null);
    };
  }

  // --------------------------------
  // Load all dashboard analytics
  // --------------------------------

  refresh(): void {

    if (this.loading) {
      return;
    }

    this.errors = [];
    this.loading = true;

    if (!this.isDateRangeValid()) {
      this.errors.push(this.dateError);
      this.loading = false;
      return;
    }

    forkJoin({

      overview: this.api.overview().pipe(
        catchError(this.handleError<Overview>(
          'Overview unavailable'
        ))
      ),

      funnel: this.api.funnel().pipe(
        catchError(this.handleError<Funnel>(
          'Recruitment funnel unavailable'
        ))
      ),

      hire: this.api.timeToHire().pipe(
        catchError(this.handleError<HireTime>(
          'Time-to-hire unavailable'
        ))
      ),

      recruiters: this.api.recruiterPerformance().pipe(
        catchError(this.handleError<RecruiterPerformance>(
          'Recruiter performance unavailable'
        ))
      ),

      revenue: this.api.revenue().pipe(
        catchError(this.handleError<Revenue>(
          'Revenue unavailable'
        ))
      ),

      clients: this.api.clientProfitability().pipe(
        catchError(this.handleError<ClientRevenue>(
          'Client revenue unavailable'
        ))
      ),

      utilization: this.api.utilization(
        this.start,
        this.end
      ).pipe(
        catchError(this.handleError<Utilization>(
          'Workforce hours unavailable'
        ))
      )

    })
    .pipe(
      takeUntilDestroyed(),
      finalize(() => {
        this.loading = false;
      })
    )
    .subscribe(response => {

      this.overview = response.overview;
      this.funnel = response.funnel;
      this.hire = response.hire;
      this.recruiters = response.recruiters;
      this.revenue = response.revenue;
      this.clients = response.clients;
      this.util = response.utilization;

    });
  }

  // --------------------------------
  // Reload utilization independently
  // --------------------------------

  loadUtilization(): void {

    if (this.utilLoading) {
      return;
    }

    if (!this.isDateRangeValid()) {
      this.errors.push(this.dateError);
      return;
    }

    this.errors = this.errors.filter(
      error => error !== 'Workforce hours unavailable'
    );

    this.utilLoading = true;

    this.api.utilization(this.start, this.end)
      .pipe(
        takeUntilDestroyed(),
        finalize(() => {
          this.utilLoading = false;
        })
      )
      .subscribe({
        next: response => {
          this.util = response;
        },
        error: () => {
          this.errors.push('Workforce hours unavailable');
        }
      });
  }

  // --------------------------------
  // Recruitment funnel calculations
  // --------------------------------

  get funnelMax(): number {

    const counts = (this.funnel?.stages || [])
      .map(stage => stage.count)
      .filter(
        count =>
          typeof count === 'number' &&
          Number.isFinite(count) &&
          count >= 0
      );

    return Math.max(1, ...counts);
  }

  funnelWidth(n: number | null | undefined): number {

    if (
      typeof n !== 'number' ||
      !Number.isFinite(n) ||
      n <= 0
    ) {
      return 0;
    }

    return Math.min(
      100,
      Math.max(0, (n / this.funnelMax) * 100)
    );
  }

  // --------------------------------
  // Workforce hours calculations
  // --------------------------------

  get maxHours(): number {

    const hours = (this.util?.assignments || [])
      .map(assignment => assignment.worked_hours)
      .filter(
        value =>
          typeof value === 'number' &&
          Number.isFinite(value) &&
          value >= 0
      );

    return Math.max(1, ...hours);
  }

  hoursWidth(n: number | null | undefined): number {

    if (
      typeof n !== 'number' ||
      !Number.isFinite(n) ||
      n <= 0
    ) {
      return 0;
    }

    return Math.min(
      100,
      Math.max(0, (n / this.maxHours) * 100)
    );
  }

  // --------------------------------
  // Display labels
  // --------------------------------

  label(key: string): string {

    return key
      .replace(/_/g, ' ')
      .replace(/\b\w/g, c => c.toUpperCase());

  }
}
