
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
  templateUrl: './job-details.component.html',
  styleUrls: ['./job-details.component.css']
})
export class JobDetailsComponent implements OnInit {

  private readonly service = inject(PublicVacanciesService);
  private readonly route = inject(ActivatedRoute);
  private readonly destroy = inject(DestroyRef);

  readonly job = signal<PublicVacancy | null>(null);
  readonly loading = signal(true);
  readonly error = signal(false);

  private currentJobId: string | null = null;

  ngOnInit(): void {
    this.route.paramMap
      .pipe(takeUntilDestroyed(this.destroy))
      .subscribe(params => {
        const id = params.get('id');

        this.currentJobId = id;
        this.load(id);
      });
  }

  load(id: string | null = this.currentJobId): void {
  this.loading.set(true);
  this.error.set(false);
  this.job.set(null);

  if (!id) {
    this.loading.set(false);
    return;
  }

  console.log('[JOB DETAILS] Requested ID:', id);

  // First: retrieve the job from the shared service cache.
  const cachedJob = this.service.getCachedJob(id);

  console.log('[JOB DETAILS] Cached job:', cachedJob);

  if (cachedJob) {
    this.job.set(cachedJob);
    this.loading.set(false);

    console.log('[JOB DETAILS] Loaded from cache:', cachedJob.title);
    return;
  }

  // No cache entry: report not found rather than running
  // another search with different filters.
  console.warn('[JOB DETAILS] Job not found in cache:', id);

  this.job.set(null);
  this.loading.set(false);
}
}
