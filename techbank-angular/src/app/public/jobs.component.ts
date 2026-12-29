import {
  Component,
  DestroyRef,
  OnInit,
  inject,
  signal,
  computed
} from '@angular/core';

import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';

import {
  takeUntilDestroyed
} from '@angular/core/rxjs-interop';

import {
  PublicVacanciesService,
  PublicVacancy
} from './public-vacancies.service';

@Component({
  selector: 'app-jobs',
  standalone: true,
  imports: [
    CommonModule,
    FormsModule,
    RouterLink
  ],
  template: `
    <main class="p8-jobs-page">

      <!-- HERO SECTION -->
      <section class="p8-jobs-hero">

        <div class="p8-container p8-jobs-hero-grid">

          <div class="p8-jobs-hero-copy">

            <span class="p8-jobs-eyebrow">
              INTERNATIONAL CAREER OPPORTUNITIES
            </span>

            <h1>
              Find work that moves
              you <span>forward.</span>
            </h1>

            <p>
              Explore career opportunities through
              TechBank Global's recruitment platform.
              Discover roles that match your
              skills, experience, and professional goals.
            </p>

            <div class="p8-jobs-hero-actions">

              <a
                href="#available-jobs"
                class="p8-jobs-btn p8-jobs-btn-primary"
              >
                Explore Available Jobs →
              </a>

              <a
                routerLink="/register"
                class="p8-jobs-btn p8-jobs-btn-outline"
              >
                Create Candidate Account
              </a>

            </div>

            <div class="p8-jobs-hero-note">
              Pakistan talent.
              Global possibilities.
            </div>

          </div>

          <div class="p8-jobs-hero-visual">

            <div class="p8-jobs-logo-card">

              <img
                src="assets/images/TechBankGlobal.png"
                alt="TechBank Global company logo"
                class="p8-jobs-logo"
              >

              <span>
                PAKISTAN TALENT TO THE WORLD
              </span>

              <p>
                Connecting professionals
                with global career opportunities.
              </p>

            </div>

          </div>

        </div>

      </section>

      <!-- JOB SEARCH SECTION -->
      <section
        id="available-jobs"
        class="p8-jobs-section"
      >

        <div class="p8-container">

          <div class="p8-jobs-section-heading">

            <span class="p8-jobs-eyebrow">
              EXPLORE OPPORTUNITIES
            </span>

            <h2>
              Find your next career opportunity
            </h2>

            <p>
              Search available vacancies by
              keyword, location, or employment type.
            </p>

          </div>

          <!-- FILTER PANEL -->
          <div class="p8-jobs-filter-panel">

            <div class="p8-jobs-filter-heading">

              <div>
                <h3>Search Jobs</h3>

                <p>
                  Refine opportunities based
                  on your preferences.
                </p>
              </div>

              <button
                type="button"
                class="p8-jobs-clear-btn"
                (click)="clear()"
              >
                Clear Filters
              </button>

            </div>

            <div class="p8-jobs-filters">

              <!-- KEYWORDS -->
              <div class="p8-jobs-filter-field">

                <label for="p8-job-keyword">
                  Keywords
                </label>

                <input
                  id="p8-job-keyword"
                  type="search"
                  [ngModel]="query()"
                  (ngModelChange)="query.set($event)"
                  placeholder="Title, company, skill..."
                >

              </div>

              <!-- LOCATION -->
              <div class="p8-jobs-filter-field">

                <label for="p8-job-location">
                  Location
                </label>

                <input
                  id="p8-job-location"
                  type="search"
                  [ngModel]="location()"
                  (ngModelChange)="location.set($event)"
                  placeholder="City or remote..."
                >

              </div>

              <!-- EMPLOYMENT TYPE -->
              <div class="p8-jobs-filter-field">

                <label for="p8-job-type">
                  Employment Type
                </label>

                <select
                  id="p8-job-type"
                  [ngModel]="type()"
                  (ngModelChange)="type.set($event)"
                >

                  <option value="">
                    All Employment Types
                  </option>

                  <option
                    *ngFor="let employmentType of types()"
                    [value]="employmentType"
                  >
                    {{ employmentType }}
                  </option>

                </select>

              </div>

            </div>

          </div>

          <!-- RESULTS HEADER -->
          <div class="p8-jobs-results-header">

            <div>

              <h3>Available Positions</h3>

              <p
                class="p8-jobs-status"
                aria-live="polite"
              >

                <span *ngIf="loading()">
                  Loading vacancies...
                </span>

                <span *ngIf="!loading() && !error()">
                  {{ filtered().length }}
                  role(s) found
                </span>

              </p>

            </div>

          </div>

          <!-- LOADING -->
          <div
            *ngIf="loading()"
            class="p8-jobs-state"
            role="status"
          >

            <div class="p8-jobs-spinner"></div>

            <h3>Loading Opportunities</h3>

            <p>
              Please wait while we retrieve
              available vacancies.
            </p>

          </div>

          <!-- ERROR -->
          <div
            *ngIf="error()"
            class="p8-jobs-state"
            role="alert"
          >

            <div class="p8-jobs-state-icon p8-jobs-error-icon">
              !
            </div>

            <h3>Unable to Load Vacancies</h3>

            <p>
              We couldn't retrieve available jobs.
              Please check the recruitment service
              and try again.
            </p>

            <button
              type="button"
              class="p8-jobs-btn p8-jobs-btn-primary"
              (click)="load()"
            >
              Retry Loading
            </button>

          </div>

          <!-- JOB GRID -->
          <div
            class="p8-jobs-grid"
            *ngIf="!loading() && !error() && filtered().length"
          >

            <article
              class="p8-jobs-card"
              *ngFor="
                let job of filtered();
                trackBy: trackJob
              "
            >

              <div class="p8-jobs-card-top">

                <span class="p8-jobs-card-chip">
                  {{
                    job.employmentType ||
                    'Open Position'
                  }}
                </span>

                <span
                  class="p8-jobs-card-workplace"
                  *ngIf="job.workplace"
                >
                  {{ job.workplace }}
                </span>

              </div>

              <h3>
                <a [routerLink]="['/jobs', job.id]">
                  {{ job.title }}
                </a>
              </h3>

              <p class="p8-jobs-card-company">
                {{ job.company }}
              </p>

              <div class="p8-jobs-card-location">
                {{ job.location }}
              </div>

              <p class="p8-jobs-card-description">
                {{
                  (job.description || '') | slice:0:160
                }}
                {{
                  (job.description || '').length > 160
                    ? '…'
                    : ''
                }}
              </p>

              <div class="p8-jobs-card-footer">

                <a
                  [routerLink]="['/jobs', job.id]"
                  class="p8-jobs-card-link"
                >
                  View Job Details →
                </a>

              </div>

            </article>

          </div>

          <!-- EMPTY STATE -->
          <div
            class="p8-jobs-state"
            *ngIf="
              !loading() &&
              !error() &&
              filtered().length === 0
            "
          >

            <div class="p8-jobs-state-icon">
              ⌕
            </div>

            <h3>No Matching Vacancies</h3>

            <p>
              No vacancies match your current filters.
              Try another keyword, location,
              or employment type.
            </p>

            <button
              type="button"
              class="p8-jobs-btn p8-jobs-btn-primary"
              (click)="clear()"
            >
              Clear Filters
            </button>

          </div>

        </div>

      </section>

      <!-- CAREER SUPPORT SECTION -->
      <section class="p8-jobs-support-section">

        <div class="p8-container p8-jobs-support-grid">

          <div>

            <span class="p8-jobs-eyebrow">
              CAREER DEVELOPMENT
            </span>

            <h2>
              Prepare for your next opportunity
            </h2>

            <p>
              Explore career preparation tools
              designed to support resume development,
              job matching, and interview readiness.
            </p>

            <ul class="p8-jobs-checklist">

              <li>Resume improvement support</li>
              <li>Job matching assistance</li>
              <li>Interview preparation</li>
              <li>Career development guidance</li>

            </ul>

            <a
              routerLink="/ai-career"
              class="p8-jobs-btn p8-jobs-btn-primary"
            >
              Explore AI Career Tools →
            </a>

          </div>

          <div class="p8-jobs-support-card">

            <img
              src="assets/images/TechBankGlobal.png"
              alt="TechBank Global logo"
            >

            <span>
              PAKISTAN TALENT TO THE WORLD
            </span>

            <h3>
              Your skills.<br>
              Global opportunities.
            </h3>

            <p>
              Supporting Pakistani professionals
              as they explore international
              career opportunities.
            </p>

            <a routerLink="/register">
              Create Candidate Account →
            </a>

          </div>

        </div>

      </section>

      <!-- FINAL CTA -->
      <section class="p8-jobs-final-cta">

        <div class="p8-container">

          <span>
            YOUR NEXT OPPORTUNITY STARTS HERE
          </span>

          <h2>
            Pakistan talent.<br>
            Global possibilities.
          </h2>

          <p>
            Explore international roles,
            develop your professional profile,
            and take the next step
            toward your career goals.
          </p>

          <div class="p8-jobs-final-actions">

            <a
              routerLink="/register"
              class="p8-jobs-btn p8-jobs-btn-light"
            >
              Create an Account →
            </a>

            <a
              routerLink="/contact"
              class="p8-jobs-btn p8-jobs-btn-ghost"
            >
              Contact Us
            </a>

          </div>

        </div>

      </section>

    </main>
  `,
  styleUrls: ['./jobs.component.css']
})
export class JobsComponent implements OnInit {

  private readonly service = inject(PublicVacanciesService);
  private readonly destroy = inject(DestroyRef);

  jobs = signal<PublicVacancy[]>([]);

  loading = signal(true);
  error = signal(false);

  query = signal('');
  location = signal('');
  type = signal('');

  types = computed(() =>
    [
      ...new Set(
        this.jobs()
          .map(job => job.employmentType)
          .filter(Boolean)
      )
    ].sort()
  );

  filtered = computed(() => {

    const keyword =
      this.query().trim().toLowerCase();

    const selectedLocation =
      this.location().trim().toLowerCase();

    const selectedType = this.type();

    return this.jobs().filter(job => {

      const searchableText = [
        job.title,
        job.company,
        job.description,
        ...(job.skills ?? [])
      ]
        .join(' ')
        .toLowerCase();

      const locationText = [
        job.location,
        job.workplace
      ]
        .join(' ')
        .toLowerCase();

      return (
        (!keyword || searchableText.includes(keyword)) &&
        (!selectedLocation || locationText.includes(selectedLocation)) &&
        (!selectedType || job.employmentType === selectedType)
      );

    });

  });

  ngOnInit(): void {
    this.load();
  }

  load(): void {

    this.loading.set(true);
    this.error.set(false);

    this.service.list()
      .pipe(takeUntilDestroyed(this.destroy))
      .subscribe({

        next: jobs => {
          this.jobs.set(jobs);
          this.loading.set(false);
        },

        error: () => {
          this.error.set(true);
          this.loading.set(false);
        }

      });

  }

  clear(): void {
    this.query.set('');
    this.location.set('');
    this.type.set('');
  }

  trackJob(
    _index: number,
    job: PublicVacancy
  ): string {
    return job.id;
  }
}