
import {
  Component,
  DestroyRef,
  OnInit,
  OnDestroy,
  computed,
  inject,
  signal
} from '@angular/core';

import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';

import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { finalize } from 'rxjs';

import {
  PublicVacanciesService,
  PublicVacancy,
  JobsListingState
} from './public-vacancies.service';

@Component({
  selector: 'app-jobs',
  standalone: true,
  imports: [
    CommonModule,
    FormsModule,
    RouterLink
  ],
  templateUrl: './jobs.component.html',
  styleUrls: ['./jobs.component.css']
})
export class JobsComponent implements OnInit, OnDestroy {

  private readonly service = inject(PublicVacanciesService);
  private readonly destroyRef = inject(DestroyRef);

  // =========================================================
  // JOB DATA
  // =========================================================

  readonly jobs = signal<PublicVacancy[]>([]);

  // =========================================================
  // SEARCH STATE
  // =========================================================

  readonly loading = signal(false);
  readonly error = signal<string | null>(null);
  readonly searchSubmitted = signal(false);

  readonly query = signal('');
  readonly location = signal('');
  readonly type = signal('');

  readonly types = [
    'FULL_TIME',
    'PART_TIME',
    'CONTRACT',
    'INTERNSHIP',
    'TEMPORARY'
  ];

  // =========================================================
  // PAGINATION
  // =========================================================

  readonly page = signal(1);
  readonly pageSize = signal(9);

  // =========================================================
  // FILTERED JOBS
  // =========================================================

  readonly filtered = computed(() => {

    const selectedType = this.type()
      .trim()
      .toUpperCase()
      .replace(/[\s-]+/g, '_');

    return this.jobs().filter(job => {

      if (!selectedType) {
        return true;
      }

      const jobType = (job.employmentType || '')
        .trim()
        .toUpperCase()
        .replace(/[\s-]+/g, '_');

      return jobType === selectedType;
    });
  });

  // =========================================================
  // PAGINATION CALCULATIONS
  // =========================================================

  readonly totalPages = computed(() =>
    Math.max(
      1,
      Math.ceil(this.filtered().length / this.pageSize())
    )
  );

  readonly pageNumbers = computed(() =>
    Array.from(
      { length: this.totalPages() },
      (_, index) => index + 1
    )
  );

  readonly pageItems = computed(() => {

    const currentPage = Math.min(
      this.page(),
      this.totalPages()
    );

    const start = (currentPage - 1) * this.pageSize();

    return this.filtered().slice(
      start,
      start + this.pageSize()
    );
  });

  readonly resultStart = computed(() => {

    const total = this.filtered().length;

    if (total === 0) {
      return 0;
    }

    const currentPage = Math.min(
      this.page(),
      this.totalPages()
    );

    return (currentPage - 1) * this.pageSize() + 1;
  });

  readonly resultEnd = computed(() => {

    const currentPage = Math.min(
      this.page(),
      this.totalPages()
    );

    return Math.min(
      currentPage * this.pageSize(),
      this.filtered().length
    );
  });

  // =========================================================
  // INITIALIZATION AND RESTORATION
  // =========================================================

  ngOnInit(): void {

    const savedState = this.service.getListingState();

    if (savedState) {
      this.restoreListingState(savedState);
      return;
    }

    console.log('[JOBS PAGE] Initialized.');
    console.log('[JOBS PAGE] Waiting for user to search.');
  }

  private restoreListingState(state: JobsListingState): void {

    this.jobs.set(state.jobs);
    this.query.set(state.query);
    this.location.set(state.location);
    this.type.set(state.type);
    this.page.set(state.page);
    this.pageSize.set(state.pageSize);
    this.searchSubmitted.set(state.searchSubmitted);
    this.error.set(null);
    this.loading.set(false);

    console.log('[JOBS PAGE] Previous listing restored.');
    console.log('[JOBS PAGE] Restored jobs:', state.jobs.length);
    console.log('[JOBS PAGE] Restored page:', state.page);

    // Restore scroll after Angular renders the listing.
    if (typeof window !== 'undefined') {
      setTimeout(() => {
        window.scrollTo({
          top: state.scrollY,
          behavior: 'instant'
        });
      }, 100);
    }
  }

  // =========================================================
  // SAVE LISTING BEFORE LEAVING THE PAGE
  // =========================================================

  ngOnDestroy(): void {
    this.saveListingState();
  }

  private saveListingState(): void {

    const state: JobsListingState = {
      jobs: this.jobs(),
      query: this.query(),
      location: this.location(),
      type: this.type(),
      page: this.page(),
      pageSize: this.pageSize(),
      searchSubmitted: this.searchSubmitted(),
      scrollY: typeof window !== 'undefined'
        ? window.scrollY
        : 0
    };

    this.service.saveListingState(state);
  }

  // =========================================================
  // SEARCH JOBS
  // =========================================================

  load(): void {
    this.searchJobs();
  }

  searchJobs(): void {

    if (this.loading()) {
      return;
    }

    this.loading.set(true);
    this.error.set(null);
    this.searchSubmitted.set(true);
    this.page.set(1);
    this.jobs.set([]);

    const filters = {
      keyword: this.query().trim(),
      city: this.location().trim(),
      jobType: this.type(),
      page: 1,
      pageSize: 100
    };

    console.log('[JOBS PAGE] User initiated search:', filters);

    this.service.list(filters)
      .pipe(
        takeUntilDestroyed(this.destroyRef),
        finalize(() => {
          this.loading.set(false);
          console.log('[JOBS PAGE] Search completed.');
        })
      )
      .subscribe({

        next: (jobs: PublicVacancy[]) => {

          this.jobs.set(
            Array.isArray(jobs) ? jobs : []
          );

          console.log('[JOBS PAGE] Jobs received:', jobs.length);
          console.table(jobs);
          console.log('[JOBS PAGE] Visible jobs:', this.pageItems().length);
        },

        error: (err: unknown) => {

          console.error('[JOBS PAGE] Search failed:', err);

          this.error.set(
            this.getErrorMessage(err)
          );
        }

      });
  }

  // =========================================================
  // ERROR MESSAGE
  // =========================================================

  private getErrorMessage(err: unknown): string {

    const fallback =
      'Unable to search vacancies. Please try again.';

    if (err === null || typeof err !== 'object') {
      return fallback;
    }

    const error = err as {
      error?: {
        detail?: unknown;
        message?: unknown;
      };
      message?: unknown;
    };

    const detail = error.error?.detail;

    if (typeof detail === 'string' && detail.trim()) {
      return detail;
    }

    if (Array.isArray(detail)) {

      const messages = detail
        .map(item => {

          if (
            item !== null &&
            typeof item === 'object' &&
            'msg' in item
          ) {
            return String(item.msg);
          }

          return '';
        })
        .filter(Boolean);

      if (messages.length > 0) {
        return messages.join(', ');
      }
    }

    if (
      typeof error.error?.message === 'string' &&
      error.error.message.trim()
    ) {
      return error.error.message;
    }

    if (
      typeof error.message === 'string' &&
      error.message.trim()
    ) {
      return error.message;
    }

    return fallback;
  }

  // =========================================================
  // FILTER CHANGES
  // =========================================================

  onQueryChange(value: string): void {
    this.query.set(value);
    this.page.set(1);
  }

  onLocationChange(value: string): void {
    this.location.set(value);
    this.page.set(1);
  }

  onTypeChange(value: string): void {
    this.type.set(value);
    this.page.set(1);
  }

  // =========================================================
  // CLEAR FILTERS
  // =========================================================

  clear(): void {

    this.query.set('');
    this.location.set('');
    this.type.set('');

    this.jobs.set([]);
    this.error.set(null);
    this.searchSubmitted.set(false);

    this.page.set(1);

    // Do not restore an old search after the user clears it.
    this.service.clearListingState();

    console.log('[JOBS PAGE] Search cleared.');
  }

  // =========================================================
  // PAGINATION NAVIGATION
  // =========================================================

  goToPage(pageNumber: number): void {

    if (
      !Number.isInteger(pageNumber) ||
      pageNumber < 1 ||
      pageNumber > this.totalPages()
    ) {
      return;
    }

    this.page.set(pageNumber);
  }

  previousPage(): void {
    this.goToPage(this.page() - 1);
  }

  nextPage(): void {
    this.goToPage(this.page() + 1);
  }

  // =========================================================
  // PAGE SIZE
  // =========================================================

  onPageSizeChange(value: number | string): void {

    const size = Number(value);

    if (
      !Number.isInteger(size) ||
      size < 1 ||
      size > 100
    ) {
      return;
    }

    this.pageSize.set(size);
    this.page.set(1);
  }

  // =========================================================
  // TRACK BY
  // =========================================================

  trackJob(
    _index: number,
    job: PublicVacancy
  ): string {
    return job.id;
  }
}
