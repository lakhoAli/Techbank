import {
  Component,
  DestroyRef,
  OnInit,
  inject,
  signal
} from '@angular/core';

import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';

import {
  ActivatedRoute,
  RouterLink
} from '@angular/router';

import {
  takeUntilDestroyed
} from '@angular/core/rxjs-interop';

import {
  JobApplicationService,
  ApplicationFailure
} from './job-application.service';

import {
  PublicVacanciesService,
  PublicVacancy
} from './public-vacancies.service';

@Component({
  selector: 'app-job-apply',
  standalone: true,
  imports: [
    CommonModule,
    FormsModule,
    RouterLink
  ],
  template: `
    <main class="p8-apply-page">

      <!-- HERO -->
      <section class="p8-apply-hero">

        <div class="p8-container p8-apply-hero-grid">

          <div class="p8-apply-hero-copy">

            <span class="p8-apply-eyebrow">
              INTERNATIONAL CAREER OPPORTUNITIES
            </span>

            <h1>
              Take the next step
              in your <span>career.</span>
            </h1>

            <p>
              Apply for international opportunities
              through TechBank Global.
              Complete your application,
              upload your resume,
              and submit your details securely
              through the recruitment portal.
            </p>

            <a
              [routerLink]="['/jobs', jobId]"
              class="p8-apply-back-link"
            >
              ← Back to Job Details
            </a>

          </div>

          <div class="p8-apply-hero-visual">

            <div class="p8-apply-logo-card">

              <img
                src="assets/images/TechBankGlobal.png"
                alt="TechBank Global company logo"
                class="p8-apply-logo"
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

      <!-- APPLICATION CONTENT -->
      <section class="p8-apply-section">

        <div class="p8-container">

          <div class="p8-apply-section-heading">

            <span class="p8-apply-eyebrow">
              JOB APPLICATION
            </span>

            <h2>
              Apply for this opportunity
            </h2>

            <p>
              Review the vacancy and complete
              the required application details.
            </p>

          </div>

          <!-- SESSION CHECK -->
          <div
            *ngIf="checking()"
            class="p8-apply-state-card"
            role="status"
          >

            <div class="p8-apply-spinner"></div>

            <h2>Checking Your Session</h2>

            <p>
              Please wait while we verify
              your candidate account.
            </p>

          </div>

          <!-- SESSION ERROR -->
          <div
            *ngIf="sessionError()"
            class="p8-apply-state-card"
            role="alert"
          >

            <div class="p8-apply-state-icon p8-apply-error-icon">
              !
            </div>

            <h2>Session Verification Failed</h2>

            <p>
              We couldn't verify your session.
              Please try again.
            </p>

            <button
              type="button"
              class="p8-apply-btn p8-apply-btn-primary"
              (click)="verify()"
            >
              Retry Verification
            </button>

          </div>

          <!-- NOT SIGNED IN -->
          <div
            *ngIf="
              !checking() &&
              !sessionError() &&
              !signedIn()
            "
            class="p8-apply-state-card"
          >

            <div class="p8-apply-state-icon">
              ♙
            </div>

            <h2>Sign In to Apply</h2>

            <p>
              Sign in with your candidate account
              to continue your application.
            </p>

            <div class="p8-apply-state-actions">

              <a
                [routerLink]="['/login']"
                [queryParams]="{ returnUrl: returnUrl }"
                class="p8-apply-btn p8-apply-btn-primary"
              >
                Sign In →
              </a>

              <a
                routerLink="/register"
                [queryParams]="{ returnUrl: returnUrl }"
                class="p8-apply-btn p8-apply-btn-outline"
              >
                Create Account
              </a>

            </div>

            <p class="p8-apply-small-note">
              After signing in, return to this page
              to finish your application.
            </p>

          </div>

          <!-- SIGNED IN CONTENT -->
          <ng-container
            *ngIf="
              !checking() &&
              !sessionError() &&
              signedIn()
            "
          >

            <!-- JOB SUMMARY -->
            <div
              class="p8-apply-job-summary"
              *ngIf="job()"
            >

              <div>

                <span class="p8-apply-summary-label">
                  APPLYING FOR
                </span>

                <h2>
                  {{ job()?.title }}
                </h2>

                <p>
                  {{ job()?.company }}
                  <span aria-hidden="true">·</span>
                  {{ job()?.location }}
                </p>

              </div>

              <div class="p8-apply-summary-badge">
                Job Application
              </div>

            </div>

            <!-- JOB LOAD ERROR -->
            <div
              *ngIf="loadError()"
              class="p8-apply-state-card"
              role="alert"
            >

              <div class="p8-apply-state-icon p8-apply-error-icon">
                !
              </div>

              <h2>Unable to Load Vacancy</h2>

              <p>
                We couldn't verify this vacancy.
                Please retry.
              </p>

              <button
                type="button"
                class="p8-apply-btn p8-apply-btn-primary"
                (click)="loadJob()"
              >
                Retry Loading
              </button>

            </div>

            <!-- APPLICATION FORM -->
            <div
              class="p8-apply-main-grid"
              *ngIf="
                !submitted() &&
                !duplicate() &&
                !loadError() &&
                job()
              "
            >

              <!-- LEFT GUIDANCE -->
              <aside class="p8-apply-guidance">

                <span class="p8-apply-eyebrow">
                  BEFORE YOU APPLY
                </span>

                <h2>
                  Prepare your application
                </h2>

                <p>
                  Make sure your resume reflects
                  your relevant professional
                  experience and technical skills.
                </p>

                <div class="p8-apply-guidance-item">

                  <div class="p8-apply-guidance-number">
                    01
                  </div>

                  <div>
                    <h3>Upload Your Resume</h3>

                    <p>
                      Submit a current resume
                      in PDF, DOCX, or TXT format.
                    </p>
                  </div>

                </div>

                <div class="p8-apply-guidance-item">

                  <div class="p8-apply-guidance-number">
                    02
                  </div>

                  <div>
                    <h3>Add a Cover Letter</h3>

                    <p>
                      Optionally explain why
                      your experience aligns
                      with the position.
                    </p>
                  </div>

                </div>

                <div class="p8-apply-guidance-item">

                  <div class="p8-apply-guidance-number">
                    03
                  </div>

                  <div>
                    <h3>Submit Your Application</h3>

                    <p>
                      Review your information
                      before submitting
                      through the recruitment API.
                    </p>
                  </div>

                </div>

                <div class="p8-apply-trust-note">

                  <strong>
                    Application guidance
                  </strong>

                  <p>
                    Your application is submitted
                    to the configured recruitment API.
                    A confirmation is displayed only
                    when the API acknowledges it.
                  </p>

                </div>

              </aside>

              <!-- RIGHT FORM -->
              <form
                class="p8-apply-form"
                (ngSubmit)="submit()"
                #form="ngForm"
              >

                <div class="p8-apply-form-header">

                  <div class="p8-apply-form-icon">
                    ✉
                  </div>

                  <div>
                    <h2>Submit Your Application</h2>

                    <p>
                      Complete the information below.
                    </p>
                  </div>

                </div>

                <!-- RESUME -->
                <div class="p8-apply-field">

                  <label for="resume">
                    Upload Resume <span>*</span>
                  </label>

                  <div class="p8-apply-upload-box">

                    <div class="p8-apply-upload-icon">
                      ↑
                    </div>

                    <strong>
                      Choose your resume
                    </strong>

                    <p>
                      PDF, DOCX or TXT
                      <br>
                      Maximum file size: 5 MB
                    </p>

                    <input
                      id="resume"
                      type="file"
                      accept=".pdf,.docx,.txt"
                      (change)="onFile($event)"
                      required
                    >

                  </div>

                  <p
                    class="p8-apply-selected-file"
                    *ngIf="resume()"
                  >
                    ✓ Selected: {{ resume()?.name }}
                  </p>

                </div>

                <!-- COVER LETTER -->
                <div class="p8-apply-field">

                  <label for="cover">
                    Cover Letter
                    <small>(Optional)</small>
                  </label>

                  <textarea
                    id="cover"
                    name="cover"
                    [(ngModel)]="coverLetter"
                    maxlength="2000"
                    rows="6"
                    placeholder="Briefly describe your relevant experience, skills, and interest in this opportunity..."
                  ></textarea>

                  <div class="p8-apply-character-count">
                    {{ coverLetter.length }} / 2000
                  </div>

                </div>

                <!-- ERROR MESSAGE -->
                <div
                  class="p8-apply-alert"
                  role="alert"
                  *ngIf="message()"
                >
                  {{ message() }}
                </div>

                <!-- SUBMIT -->
                <button
                  type="submit"
                  class="p8-apply-submit"
                  [disabled]="sending() || !resume()"
                >
                  {{
                    sending()
                      ? 'Submitting Application…'
                      : 'Submit Application →'
                  }}
                </button>

                <p class="p8-apply-form-note">
                  Please verify your information
                  before submitting.
                </p>

              </form>

            </div>

            <!-- SUCCESS -->
            <div
              class="p8-apply-state-card"
              *ngIf="submitted()"
              role="status"
            >

              <div class="p8-apply-state-icon p8-apply-success-icon">
                ✓
              </div>

              <h2>Application Received</h2>

              <p>
                Your application was acknowledged
                by the recruitment API.
              </p>

              <div
                class="p8-apply-reference"
                *ngIf="reference()"
              >
                Application Reference
                <strong>{{ reference() }}</strong>
              </div>

              <a
                routerLink="/candidate"
                class="p8-apply-btn p8-apply-btn-primary"
              >
                Go to Candidate Portal →
              </a>

            </div>

            <!-- DUPLICATE -->
            <div
              class="p8-apply-state-card"
              *ngIf="duplicate()"
              role="status"
            >

              <div class="p8-apply-state-icon">
                !
              </div>

              <h2>Application Already Exists</h2>

              <p>
                You appear to have already
                applied for this vacancy.
                No new application was submitted.
              </p>

              <a
                routerLink="/candidate"
                class="p8-apply-btn p8-apply-btn-primary"
              >
                Review Your Applications →
              </a>

            </div>

          </ng-container>

        </div>

      </section>

      <!-- FINAL CTA -->
      <section class="p8-apply-final-cta">

        <div class="p8-container">

          <span>
            PAKISTAN TALENT TO THE WORLD
          </span>

          <h2>
            Your next opportunity<br>
            could be global.
          </h2>

          <p>
            Explore international career opportunities
            and take the next step
            in your professional journey.
          </p>

          <a
            routerLink="/jobs"
            class="p8-apply-btn p8-apply-btn-light"
          >
            Explore More Jobs →
          </a>

        </div>

      </section>

    </main>
  `,
  styleUrls: ['./job-apply.component.css']
})
export class JobApplyComponent implements OnInit {

  private readonly route = inject(ActivatedRoute);
  private readonly api = inject(JobApplicationService);
  private readonly vacancies = inject(PublicVacanciesService);
  private readonly destroy = inject(DestroyRef);

  jobId = this.route.snapshot.paramMap.get('id') ?? '';

  returnUrl =
    '/jobs/' + encodeURIComponent(this.jobId) + '/apply';

  checking = signal(true);
  sessionError = signal(false);
  signedIn = signal(false);

  job = signal<PublicVacancy | null>(null);
  loadError = signal(false);

  resume = signal<File | null>(null);
  coverLetter = '';

  sending = signal(false);
  message = signal('');

  submitted = signal(false);
  duplicate = signal(false);
  reference = signal('');

  ngOnInit(): void {
    this.verify();
    this.loadJob();
  }

  verify(): void {

    this.checking.set(true);
    this.sessionError.set(false);

    this.api.checkSession()
      .pipe(takeUntilDestroyed(this.destroy))
      .subscribe({
        next: ok => {
          this.signedIn.set(ok);
          this.checking.set(false);
        },
        error: () => {
          this.sessionError.set(true);
          this.checking.set(false);
        }
      });
  }

  loadJob(): void {

    this.loadError.set(false);

    this.vacancies.list()
      .pipe(takeUntilDestroyed(this.destroy))
      .subscribe({
        next: jobs => {

          const job =
            jobs.find(j => j.id === this.jobId) ?? null;

          this.job.set(job);

          if (!job) {
            this.loadError.set(true);
          }
        },
        error: () => {
          this.loadError.set(true);
        }
      });
  }

  onFile(event: Event): void {

    this.message.set('');

    const input = event.target as HTMLInputElement;

    const file = input.files?.[0] ?? null;

    if (!file) {
      this.resume.set(null);
      return;
    }

    const extension =
      file.name.split('.').pop()?.toLowerCase();

    const allowedExtensions = [
      'pdf',
      'docx',
      'txt'
    ];

    if (
      !allowedExtensions.includes(extension ?? '') ||
      file.size === 0 ||
      file.size > 5 * 1024 * 1024
    ) {

      this.resume.set(null);
      input.value = '';

      this.message.set(
        'Choose a nonempty PDF, DOCX or TXT file of 5 MB or less.'
      );

      return;
    }

    this.resume.set(file);
  }

  submit(): void {

    const file = this.resume();

    if (
      !file ||
      this.sending() ||
      !this.job()
    ) {
      return;
    }

    this.sending.set(true);
    this.message.set('');

    this.api.submit(
      this.jobId,
      file,
      this.coverLetter
    )
      .pipe(takeUntilDestroyed(this.destroy))
      .subscribe({

        next: response => {

          this.sending.set(false);

          if (response.kind === 'duplicate') {
            this.duplicate.set(true);
          } else {
            this.submitted.set(true);
            this.reference.set(
              response.reference ?? ''
            );
          }
        },

        error: (error: ApplicationFailure) => {

          this.sending.set(false);

          switch (error) {

            case 'duplicate':
              this.duplicate.set(true);
              break;

            case 'unauthorized':
              this.signedIn.set(false);
              this.message.set(
                'Your session expired. Sign in again.'
              );
              break;

            case 'validation':
              this.message.set(
                'Application rejected by the API. Check required fields and file format.'
              );
              break;

            case 'unavailable':
              this.message.set(
                'The server could not confirm submission. Check your application history before retrying to avoid duplicates.'
              );
              break;

            default:
              this.message.set(
                'Unable to confirm application. Check your application history before retrying.'
              );
          }
        }
      });
  }
}