
import { Injectable, inject } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable, map } from 'rxjs';

/* =========================================================
   PUBLIC JOB MODEL
========================================================= */

export interface PublicVacancy {
  id: string;
  title: string;
  company: string;
  location: string;
  employmentType: string;
  workplace: string;
  salary: string;
  description: string;
  requirements: string[];
  skills: string[];
  postedAt: string;
  origin: 'external' | 'internal';
  externalApplyUrl: string;
}

/* =========================================================
   LISTING STATE
========================================================= */

export interface JobsListingState {
  jobs: PublicVacancy[];
  query: string;
  location: string;
  type: string;
  page: number;
  pageSize: number;
  searchSubmitted: boolean;
  scrollY: number;
}

/* =========================================================
   NORMALIZATION HELPERS
========================================================= */

type ApiRecord = Record<string, unknown>;

function record(value: unknown): ApiRecord {
  return value !== null &&
    typeof value === 'object' &&
    !Array.isArray(value)
    ? value as ApiRecord
    : {};
}

function text(value: unknown): string {
  if (typeof value === 'string' || typeof value === 'number') {
    return String(value).trim();
  }

  return '';
}

function words(value: unknown): string[] {
  if (Array.isArray(value)) {
    return value
      .map(item => {
        if (item !== null && typeof item === 'object') {
          const obj = record(item);
          return text(obj['name'] ?? obj['label'] ?? obj['skill']);
        }

        return text(item);
      })
      .filter(Boolean);
  }

  if (typeof value === 'string') {
    return value
      .split(/[,\n]/)
      .map(item => item.trim())
      .filter(Boolean);
  }

  return [];
}

function formatSalary(
  salaryMin: unknown,
  salaryMax: unknown,
  currency: unknown = ''
): string {
  const parse = (value: unknown): number | null => {
    if (value === null || value === undefined || value === '') {
      return null;
    }

    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : null;
  };

  const min = parse(salaryMin);
  const max = parse(salaryMax);
  const code = text(currency).toUpperCase();

  const format = (value: number) =>
    new Intl.NumberFormat('en').format(value);

  const suffix = code ? ` ${code}` : '';

  if (min !== null && max !== null) {
    return min === max
      ? `${format(min)}${suffix}`
      : `${format(min)} – ${format(max)}${suffix}`;
  }

  if (min !== null) return `From ${format(min)}${suffix}`;
  if (max !== null) return `Up to ${format(max)}${suffix}`;

  return 'Not specified';
}

function normalizeDate(value: unknown): string {
  if (typeof value !== 'string' || !value.trim()) {
    return '';
  }

  const date = new Date(value);

  return Number.isNaN(date.getTime())
    ? value
    : date.toISOString();
}

/* =========================================================
   EXTERNAL JOB NORMALIZATION
========================================================= */

function normalizeExternalJob(raw: unknown): PublicVacancy | null {
  const r = record(raw);

  const id = text(r['id']);
  const title = text(r['title']);

  if (!id || !title) return null;

  const providerLocation = text(
    r['location'] ?? r['city'] ?? r['location_name']
  );

  const country = text(
    r['country'] ?? r['country_name'] ?? r['country_code']
  );

  const remote = r['is_remote'] === true;
  const workMode = text(r['work_mode'] ?? r['workplace']);
  const jobType = text(r['job_type']);

  const location = [
    providerLocation,
    country &&
    !providerLocation.toLowerCase().includes(country.toLowerCase())
      ? country
      : ''
  ].filter(Boolean).join(' · ') ||
    (remote ? 'Remote' : 'Location not specified');

  const skills = words(r['skills']);
  const experience = text(r['experience_level']);
  const minYears = text(r['min_experience_years']);
  const maxYears = text(r['max_experience_years']);

  const experienceRange = minYears || maxYears
    ? `${minYears || '0'}-${maxYears || '+'} years experience`
    : '';

  return {
    id,
    title,
    company: text(r['company_name'] ?? r['company']) ||
      'Company not specified',
    location,
    employmentType: jobType || 'Not specified',
    workplace: workMode || (remote ? 'REMOTE' : 'Not specified'),
    salary: formatSalary(
      r['min_salary'],
      r['max_salary'],
      r['salary_currency']
    ),
    description: text(r['description']),
    requirements: [experience, experienceRange].filter(Boolean),
    skills,
    postedAt: normalizeDate(r['posted_at'] ?? r['postedAt']),
    origin: 'external',
    externalApplyUrl: text(
      r['job_url'] ?? r['apply_url'] ?? r['url']
    )
  };
}

/* =========================================================
   INTERNAL VACANCY NORMALIZATION
========================================================= */

function normalizeInternalVacancy(raw: unknown): PublicVacancy | null {
  const r = record(raw);

  const id = text(r['id']);
  const title = text(r['title']);

  if (!id || !title) return null;

  const city = text(r['location']);
  const country = text(r['country']);

  const location = [city, country].filter(Boolean).join(', ') ||
    'Location not specified';

  const requiredSkills = words(r['required_skills']);
  const niceSkills = words(r['nice_skills']);

  const skills = [...new Set([...requiredSkills, ...niceSkills])];
  const workType = text(r['work_type']);

  return {
    id,
    title,
    company: text(r['client_name']) || 'TechBank Global',
    location,
    employmentType: workType || 'Not specified',
    workplace: workType || 'Not specified',
    salary: formatSalary(r['salary_min'], r['salary_max']),
    description: text(r['description']),
    requirements: requiredSkills,
    skills,
    postedAt: normalizeDate(r['created_at']),
    origin: 'internal',
    externalApplyUrl: ''
  };
}

/* =========================================================
   PUBLIC JOB SERVICE
========================================================= */

@Injectable({
  providedIn: 'root'
})
export class PublicVacanciesService {

  private readonly http = inject(HttpClient);

  private readonly externalEndpoint = '/api/jobs/search';
  private readonly internalEndpoint = '/api/portal/vacancies';

  /* =======================================================
     JOB CACHE
  ======================================================= */

  private readonly jobCache = new Map<string, PublicVacancy>();

  private cacheJobs(jobs: PublicVacancy[]): PublicVacancy[] {
    jobs.forEach(job => {
      this.jobCache.set(`${job.origin}:${job.id}`, job);
    });

    console.log('[JOB CACHE] Stored jobs:', jobs.length);
    console.log('[JOB CACHE] Total cached:', this.jobCache.size);

    return jobs;
  }

  getCachedJob(
    id: string,
    origin?: 'external' | 'internal'
  ): PublicVacancy | null {
    const result = origin
      ? this.jobCache.get(`${origin}:${id}`) ?? null
      : this.jobCache.get(`external:${id}`) ??
        this.jobCache.get(`internal:${id}`) ??
        null;

    console.log('[JOB CACHE] Requested ID:', id);
    console.log('[JOB CACHE] Lookup result:', result);

    return result;
  }

  /* =======================================================
     JOB LISTING STATE CACHE
  ======================================================= */

  private listingState: JobsListingState | null = null;

  saveListingState(state: JobsListingState): void {
    this.listingState = {
      ...state,
      jobs: [...state.jobs]
    };

    console.log('[JOBS STATE] Listing state saved:', {
      jobs: state.jobs.length,
      query: state.query,
      location: state.location,
      type: state.type,
      page: state.page,
      scrollY: state.scrollY
    });
  }

  getListingState(): JobsListingState | null {
    if (!this.listingState) {
      return null;
    }

    return {
      ...this.listingState,
      jobs: [...this.listingState.jobs]
    };
  }

  clearListingState(): void {
    this.listingState = null;
    console.log('[JOBS STATE] Listing state cleared.');
  }

  /* =======================================================
     EXTERNAL JOB SEARCH
  ======================================================= */

  list(filters: {
    keyword?: string;
    city?: string;
    jobType?: string;
    page?: number;
    pageSize?: number;
  } = {}): Observable<PublicVacancy[]> {

    let params = new HttpParams()
      .set('status', 'ACTIVE')
      .set('page', String(filters.page ?? 1))
      .set('page_size', String(filters.pageSize ?? 100));

    if (filters.keyword?.trim()) {
      params = params.set('keyword', filters.keyword.trim());
    }

    if (filters.city?.trim()) {
      params = params.set('city', filters.city.trim());
    }

    // Employment type filtering remains client-side.
    console.log('[JOBS SEARCH] Request:', params.toString());

    return this.http
      .get<unknown>(this.externalEndpoint, { params })
      .pipe(
        map((raw: unknown): PublicVacancy[] => {
          console.log('[JOBS SEARCH] Raw response:', raw);

          const root = record(raw);

          const items: unknown[] = Array.isArray(root['items'])
            ? root['items']
            : [];

          const jobs = items
            .map(normalizeExternalJob)
            .filter((job): job is PublicVacancy => job !== null);

          this.cacheJobs(jobs);

          console.log('[JOBS SEARCH] Results:', jobs.length);
          console.table(jobs);

          return jobs;
        })
      );
  }

  /* =======================================================
     INTERNAL TECHBANK VACANCIES
  ======================================================= */

  listInternal(): Observable<PublicVacancy[]> {
    return this.http
      .get<unknown>(this.internalEndpoint)
      .pipe(
        map((raw: unknown): PublicVacancy[] => {
          const items = Array.isArray(raw) ? raw : [];

          const jobs = items
            .map(normalizeInternalVacancy)
            .filter((job): job is PublicVacancy => job !== null);

          this.cacheJobs(jobs);

          console.log('[INTERNAL JOBS] Results:', jobs.length);

          return jobs;
        })
      );
  }
}
