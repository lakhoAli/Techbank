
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

import { takeUntilDestroyed } from '@angular/core/rxjs-interop';

import {
  JobApplicationService
} from './job-application.service';

import type {
  ApplicationFailure
} from './job-application.service';

import {
  PublicVacanciesService
} from './public-vacancies.service';

import type {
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
  templateUrl: './job-apply.component.html',
  styleUrls: ['./job-apply.component.css']
})
export class JobApplyComponent implements OnInit {

  private readonly route = inject(ActivatedRoute);
  private readonly api = inject(JobApplicationService);
  private readonly vacancies = inject(PublicVacanciesService);
  private readonly destroy = inject(DestroyRef);

  jobId = '';
  returnUrl = '/jobs';

  checking = signal(true);
  sessionError = signal(false);
  signedIn = signal(false);
  authNotice = signal('');

  job = signal<PublicVacancy | null>(null);
  jobLoading = signal(true);
  loadError = signal(false);

  resume = signal<File | null>(null);
  coverLetter = '';

  sending = signal(false);
  message = signal('');

  submitted = signal(false);
  duplicate = signal(false);
  reference = signal('');

  readonly maxResumeSize = 5 * 1024 * 1024;
  readonly maxCoverLetterLength = 2000;

  ngOnInit(): void {
    this.verify();

    // Listen to route changes so a reused component loads
    // the correct vacancy when the URL ID changes.
    this.route.paramMap
      .pipe(takeUntilDestroyed(this.destroy))
      .subscribe(params => {
        this.jobId = params.get('id') ?? '';

        this.returnUrl =
          `/jobs/${encodeURIComponent(this.jobId)}/apply`;

        this.loadJob();
      });
  }

  verify(): void {
    this.checking.set(true);
    this.sessionError.set(false);
    this.authNotice.set('');

    this.api.checkSession()
      .pipe(takeUntilDestroyed(this.destroy))
      .subscribe({
        next: ok => {
          this.signedIn.set(!!ok);
          this.checking.set(false);
        },
        error: () => {
          this.sessionError.set(true);
          this.checking.set(false);
        }
      });
  }

  loadJob(): void {
    this.jobLoading.set(true);
    this.loadError.set(false);
    this.job.set(null);

    if (!this.jobId) {
      this.jobLoading.set(false);
      this.loadError.set(true);
      return;
    }

    this.vacancies.listInternal()
      .pipe(takeUntilDestroyed(this.destroy))
      .subscribe({
        next: jobs => {
          const selectedJob =
            jobs.find(item => String(item.id) === this.jobId) ?? null;

          this.job.set(selectedJob);
          this.loadError.set(!selectedJob);
          this.jobLoading.set(false);
        },
        error: () => {
          this.job.set(null);
          this.loadError.set(true);
          this.jobLoading.set(false);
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
      file.name.split('.').pop()?.toLowerCase() ?? '';

    const allowedExtensions = ['pdf', 'docx', 'txt'];

    if (!allowedExtensions.includes(extension)) {
      this.rejectFile(input, 'Choose a PDF, DOCX or TXT resume.');
      return;
    }

    if (file.size === 0) {
      this.rejectFile(input, 'The selected file is empty.');
      return;
    }

    if (file.size > this.maxResumeSize) {
      this.rejectFile(input, 'The resume must not exceed 5 MB.');
      return;
    }

    this.resume.set(file);
  }

  private rejectFile(
    input: HTMLInputElement,
    errorMessage: string
  ): void {
    this.resume.set(null);
    input.value = '';
    this.message.set(errorMessage);
  }

  submit(): void {
    const file = this.resume();

    if (this.sending()) {
      return;
    }

    if (!this.signedIn()) {
      this.authNotice.set('Please sign in before submitting your application.');
      return;
    }

    if (!this.jobId || !this.job()) {
      this.message.set('The selected vacancy is not available.');
      return;
    }

    if (!file) {
      this.message.set('Please upload your resume before submitting.');
      return;
    }

    if (this.coverLetter.length > this.maxCoverLetterLength) {
      this.message.set('Your cover letter must not exceed 2,000 characters.');
      return;
    }

    this.sending.set(true);
    this.message.set('');
    this.authNotice.set('');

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
            return;
          }

          this.submitted.set(true);
          this.reference.set(response.reference ?? '');
        },

        error: (error: ApplicationFailure) => {
          this.sending.set(false);
          this.handleSubmitError(error);
        }
      });
  }

  private handleSubmitError(error: ApplicationFailure): void {
    switch (error) {
      case 'duplicate':
        this.duplicate.set(true);
        break;

      case 'unauthorized':
        this.signedIn.set(false);
        this.authNotice.set('Your session has expired. Please sign in again.');
        break;

      case 'validation':
        this.message.set(
          'The application was rejected by the API. Check the required fields and resume format.'
        );
        break;

      case 'unavailable':
        this.message.set(
          'The server could not confirm submission. Check your application history before trying again.'
        );
        break;

      default:
        this.message.set(
          'Unable to confirm your application. Check your application history before trying again.'
        );
    }
  }
}
