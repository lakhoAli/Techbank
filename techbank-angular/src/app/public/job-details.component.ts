import {
  Component,
  DestroyRef,
  OnInit,
  inject,
  signal
} from '@angular/core';

import { CommonModule } from '@angular/common';

import {
  ActivatedRoute,
  RouterLink
} from '@angular/router';

import {
  takeUntilDestroyed
} from '@angular/core/rxjs-interop';

import {
  PublicVacanciesService,
  PublicVacancy
} from './public-vacancies.service';

@Component({
  selector: 'app-job-details',
  standalone: true,
  imports: [
    CommonModule,
    RouterLink
  ],
  template: `
    <main class="p8-job-details-page">

      <!-- HERO -->
      <section class="p8-job-details-hero">

        <div class="p8-container p8-job-details-hero-grid">

          <div class="p8-job-details-hero-copy">

            <span class="p8-job-details-eyebrow">
              INTERNATIONAL CAREER OPPORTUNITIES
            </span>

            <h1>
              Your next opportunity
              starts <span>here.</span>
            </h1>

            <p>
              Explore international career opportunities
              and discover roles that match your
              professional skills and experience.
            </p>

            <a
              routerLink="/jobs"
              class="p8-job-details-back-link"
            >
              ← Back to All Jobs
            </a>

          </div>

          <div class="p8-job-details-hero-visual">

            <div class="p8-job-details-logo-card">

              <img
                src="assets/images/TechBankGlobal.png"
                alt="TechBank Global company logo"
                class="p8-job-details-logo"
              >

              <span>
                PAKISTAN TALENT TO THE WORLD
              </span>

              <p>
                Connecting professionals
                with global opportunities.
              </p>

            </div>

          </div>

        </div>

      </section>

      <!-- JOB DETAILS CONTENT -->
      <section class="p8-job-details-section">

        <div class="p8-container">

          <!-- LOADING -->
          <div
            *ngIf="loading()"
            class="p8-job-details-state"
            role="status"
            aria-live="polite"
          >

            <div class="p8-job-details-spinner"></div>

            <h2>Loading Job Details</h2>

            <p>
              Please wait while we retrieve
              the vacancy information.
            </p>

          </div>

          <!-- ERROR -->
          <div
            *ngIf="error()"
            class="p8-job-details-state"
            role="alert"
          >

            <div class="p8-job-details-state-icon p8-job-details-error-icon">
              !
            </div>

            <h2>Unable to Load Job</h2>

            <p>
              We couldn't retrieve the vacancy details.
              Please try again.
            </p>

            <button
              type="button"
              class="p8-job-details-btn p8-job-details-btn-primary"
              (click)="load()"
            >
              Retry Loading
            </button>

          </div>

          <!-- NOT FOUND -->
          <div
            *ngIf="!loading() && !error() && !job()"
            class="p8-job-details-state"
          >

            <div class="p8-job-details-state-icon">
              ?
            </div>

            <h2>Job Not Found</h2>

            <p>
              This vacancy may have been removed
              or is no longer available.
            </p>

            <a
              routerLink="/jobs"
              class="p8-job-details-btn p8-job-details-btn-primary"
            >
              Browse Available Jobs →
            </a>

          </div>

          <!-- JOB CONTENT -->
          <ng-container *ngIf="!loading() && !error() && job() as j">

            <!-- JOB SUMMARY -->
            <div class="p8-job-details-summary">

              <div class="p8-job-details-summary-main">

                <span class="p8-job-details-eyebrow">
                  CAREER OPPORTUNITY
                </span>

                <h2>{{ j.title }}</h2>

                <p class="p8-job-details-company">
                  {{ j.company }}
                  <span aria-hidden="true">·</span>
                  {{ j.location }}
                </p>

                <div class="p8-job-details-tags">

                  <span *ngIf="j.employmentType">
                    {{ j.employmentType }}
                  </span>

                  <span *ngIf="j.workplace">
                    {{ j.workplace }}
                  </span>

                  <span *ngIf="j.salary">
                    {{ j.salary }}
                  </span>

                </div>

              </div>

              <div class="p8-job-details-summary-action">

                <a
                  [routerLink]="['/jobs', j.id, 'apply']"
                  class="p8-job-details-btn p8-job-details-btn-primary"
                >
                  Apply for This Job →
                </a>

              </div>

            </div>

            <!-- MAIN CONTENT -->
            <div class="p8-job-details-main-grid">

              <!-- LEFT DETAILS -->
              <div class="p8-job-details-content">

                <!-- DESCRIPTION -->
                <article class="p8-job-details-card">

                  <h2>About This Role</h2>

                  <p class="p8-job-details-description">
                    {{
                      j.description ||
                      'Contact the recruitment team for more details about this role.'
                    }}
                  </p>

                </article>

                <!-- REQUIREMENTS -->
                <article
                  class="p8-job-details-card"
                  *ngIf="j.requirements?.length"
                >

                  <h2>Job Requirements</h2>

                  <ul class="p8-job-details-requirements">

                    <li *ngFor="let requirement of j.requirements">
                      {{ requirement }}
                    </li>

                  </ul>

                </article>

                <!-- SKILLS -->
                <article
                  class="p8-job-details-card"
                  *ngIf="j.skills?.length"
                >

                  <h2>Required Skills</h2>

                  <div class="p8-job-details-skills">

                    <span *ngFor="let skill of j.skills">
                      {{ skill }}
                    </span>

                  </div>

                </article>

              </div>

              <!-- RIGHT APPLICATION PANEL -->
              <aside class="p8-job-details-sidebar">

                <div class="p8-job-details-apply-card">

                  <div class="p8-job-details-apply-icon">
                    ↗
                  </div>

                  <h2>
                    Interested in this role?
                  </h2>

                  <p>
                    Take the next step in your career.
                    Upload your resume and apply
                    through your candidate account.
                  </p>

                  <a
                    [routerLink]="['/jobs', j.id, 'apply']"
                    class="p8-job-details-btn p8-job-details-btn-primary"
                  >
                    Continue to Apply →
                  </a>

                  <small>
                    You may be asked to sign in
                    before submitting your application.
                  </small>

                </div>

                <!-- SUPPORT CARD -->
                <div class="p8-job-details-support-card">

                  <img
                    src="assets/images/TechBankGlobal.png"
                    alt="TechBank Global logo"
                  >

                  <h3>
                    Need more information?
                  </h3>

                  <p>
                    Contact TechBank Global
                    for general recruitment inquiries.
                  </p>

                  <a routerLink="/contact">
                    Contact Us →
                  </a>

                </div>

              </aside>

            </div>

          </ng-container>

        </div>

      </section>

      <!-- FINAL CTA -->
      <section class="p8-job-details-final-cta">

        <div class="p8-container">

          <span>
            EXPLORE MORE OPPORTUNITIES
          </span>

          <h2>
            Your career has<br>
            global possibilities.
          </h2>

          <p>
            Discover additional opportunities
            and continue building
            your professional future.
          </p>

          <a
            routerLink="/jobs"
            class="p8-job-details-btn p8-job-details-btn-light"
          >
            Browse All Jobs →
          </a>

        </div>

      </section>

    </main>
  `,
  styleUrls: ['./job-details.component.css']
})
export class JobDetailsComponent implements OnInit {

  private readonly service = inject(PublicVacanciesService);
  private readonly route = inject(ActivatedRoute);
  private readonly destroy = inject(DestroyRef);

  job = signal<PublicVacancy | null>(null);
  loading = signal(true);
  error = signal(false);

  ngOnInit(): void {

    this.route.paramMap
      .pipe(takeUntilDestroyed(this.destroy))
      .subscribe(() => {
        this.load();
      });

  }

  load(): void {

    this.loading.set(true);
    this.error.set(false);
    this.job.set(null);

    const id = this.route.snapshot.paramMap.get('id');

    this.service.list()
      .pipe(takeUntilDestroyed(this.destroy))
      .subscribe({

        next: jobs => {

          const selectedJob =
            jobs.find(j => j.id === id) ?? null;

          this.job.set(selectedJob);
          this.loading.set(false);
        },

        error: () => {
          this.error.set(true);
          this.loading.set(false);
        }

      });

  }
}