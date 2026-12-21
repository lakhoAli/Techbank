import { Injectable, inject } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable, map } from 'rxjs';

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
}
function text(value: unknown): string { return typeof value === 'string' || typeof value === 'number' ? String(value) : ''; }
function record(value: unknown): Record<string, unknown> { return value !== null && typeof value === 'object' && !Array.isArray(value) ? value as Record<string, unknown> : {}; }
function first(r: Record<string, unknown>, ...keys: string[]): unknown { for (const k of keys) if (r[k] !== null && r[k] !== undefined) return r[k]; return ''; }
function words(v: unknown): string[] { return Array.isArray(v) ? v.map(x => typeof x === 'object' ? text(first(record(x),'name','label')) : text(x)).filter(Boolean) : typeof v === 'string' ? v.split(/[,\n]/).map(x => x.trim()).filter(Boolean) : []; }
export function normalizeVacancy(raw: unknown): PublicVacancy | null {
  const r=record(raw); const id=text(first(r,'id','vacancy_id','job_id','uuid')); const title=text(first(r,'title','job_title','position','name'));
  if (!id || !title) return null;
  const client=record(first(r,'client','employer'));
  return {id,title,company:text(first(r,'company','company_name','client_name')) || text(first(client,'name','company_name')) || 'Company not specified',
    location:text(first(r,'location','city','job_location')) || 'Location not specified',
    employmentType:text(first(r,'employment_type','job_type','type')),
    workplace:text(first(r,'workplace','work_mode','remote_type')),
    salary:text(first(r,'salary','salary_range','compensation')),
    description:text(first(r,'description','job_description','summary')),
    requirements:words(first(r,'requirements','qualifications')),
    skills:words(first(r,'skills','required_skills')),
    postedAt:text(first(r,'posted_at','created_at','published_at'))};
}
export function normalizeVacancyList(raw: unknown): PublicVacancy[] {
  const r=record(raw);
  const nested=record(first(r,'data','result'));
  const arr=Array.isArray(raw) ? raw : [r['vacancies'],r['jobs'],r['items'],r['results'],r['data'],nested['vacancies'],nested['jobs'],nested['items'],nested['results']].find(Array.isArray);
  return (Array.isArray(arr) ? arr : []).map(normalizeVacancy).filter((v):v is PublicVacancy => v !== null);
}
@Injectable({providedIn:'root'})
export class PublicVacanciesService {
  private http=inject(HttpClient);
  // Read-only public API. Search/filter client-side until FastAPI query schema is verified.
  list(): Observable<PublicVacancy[]> {return this.http.get<unknown>('/api/portal/vacancies').pipe(map(normalizeVacancyList));}
  // No unverified GET /api/portal/vacancies/:id route is assumed.
}
