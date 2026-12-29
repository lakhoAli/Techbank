
import { Injectable, inject } from '@angular/core';

import {
  HttpClient,
  HttpParams
} from '@angular/common/http';

import { Observable } from 'rxjs';

// -----------------------------------------
// Models
// -----------------------------------------

export interface Candidate {
  id: number;
  name: string;
  email: string;
  phone: string;
  location: string;
  current_title: string;
  years_experience: number | null;
  skills: string[];
  status: string;
  notes: string;
}

export interface Client {
  id: number;
  name: string;
  industry: string;
  location: string;
  contact_name: string;
  contact_email: string;
  status: string;
}

export interface Vacancy {
  id: number;
  client_id: number;
  client_name: string;
  title: string;
  description: string;
  location: string;
  country: string;
  work_type: string;
  required_skills: string[];
  nice_skills: string[];
  status: string;
}

export interface PipelineEntry {
  id: number;
  candidate_id: number;
  vacancy_id: number;
  candidate_name: string;
  vacancy_title: string;
  client_name: string;
  stage: string;
  match_score: number | null;
  interview_date: string | null;
  notes: string;
}

export interface CandidateEvaluation {
  match_score: number;
  matched_skills: string[];
  missing_skills: string[];
  recommendation: string;
  verdict: string;
  resume_score: number;
  matching_jobs: number;
  interview_readiness: number;
}

// -----------------------------------------
// Resource types
// -----------------------------------------

export type RecruitmentResource =
  | 'candidates'
  | 'clients'
  | 'vacancies'
  | 'pipeline';

// -----------------------------------------
// Service
// -----------------------------------------

@Injectable({
  providedIn: 'root'
})
export class RecruitmentService {

  private readonly http = inject(HttpClient);

  private readonly base = '/api/recruitment';

  // ---------------------------------------
  // Generic GET
  // ---------------------------------------

  list<T>(
    kind: RecruitmentResource,
    query = ''
  ): Observable<T[]> {

    let params = new HttpParams();

    const search = query.trim();

    if (search) {
      params = params.set('search', search);
    }

    return this.http.get<T[]>(
      `${this.base}/${kind}`,
      {
        params: search ? params : undefined
      }
    );
  }

  // ---------------------------------------
  // Generic CREATE
  // ---------------------------------------

  create<T>(
    kind: RecruitmentResource,
    body: unknown
  ): Observable<T> {

    return this.http.post<T>(
      `${this.base}/${kind}`,
      body
    );
  }

  // ---------------------------------------
  // Generic UPDATE
  // ---------------------------------------

  update<T>(
    kind: RecruitmentResource,
    id: number,
    body: unknown
  ): Observable<T> {

    this.validateId(id);

    return this.http.patch<T>(
      `${this.base}/${kind}/${id}`,
      body
    );
  }

  // ---------------------------------------
  // Generic DELETE
  // ---------------------------------------

  remove(
    kind: RecruitmentResource,
    id: number
  ): Observable<void> {

    this.validateId(id);

    return this.http.delete<void>(
      `${this.base}/${kind}/${id}`
    );
  }

  // ---------------------------------------
  // Candidate operations
  // ---------------------------------------

  listCandidates(query = ''): Observable<Candidate[]> {
    return this.list<Candidate>('candidates', query);
  }

  createCandidate(body: Partial<Candidate>): Observable<Candidate> {
    return this.create<Candidate>('candidates', body);
  }

  updateCandidate(
    id: number,
    body: Partial<Candidate>
  ): Observable<Candidate> {
    return this.update<Candidate>('candidates', id, body);
  }

  deleteCandidate(id: number): Observable<void> {
    return this.remove('candidates', id);
  }

  // ---------------------------------------
  // Client operations
  // ---------------------------------------

  listClients(query = ''): Observable<Client[]> {
    return this.list<Client>('clients', query);
  }

  createClient(body: Partial<Client>): Observable<Client> {
    return this.create<Client>('clients', body);
  }

  updateClient(
    id: number,
    body: Partial<Client>
  ): Observable<Client> {
    return this.update<Client>('clients', id, body);
  }

  deleteClient(id: number): Observable<void> {
    return this.remove('clients', id);
  }

  // ---------------------------------------
  // Vacancy operations
  // ---------------------------------------

  listVacancies(query = ''): Observable<Vacancy[]> {
    return this.list<Vacancy>('vacancies', query);
  }

  createVacancy(body: Partial<Vacancy>): Observable<Vacancy> {
    return this.create<Vacancy>('vacancies', body);
  }

  updateVacancy(
    id: number,
    body: Partial<Vacancy>
  ): Observable<Vacancy> {
    return this.update<Vacancy>('vacancies', id, body);
  }

  deleteVacancy(id: number): Observable<void> {
    return this.remove('vacancies', id);
  }

  // ---------------------------------------
  // Pipeline operations
  // ---------------------------------------

  listPipeline(query = ''): Observable<PipelineEntry[]> {
    return this.list<PipelineEntry>('pipeline', query);
  }

  createPipelineEntry(
    body: Partial<PipelineEntry>
  ): Observable<PipelineEntry> {
    return this.create<PipelineEntry>('pipeline', body);
  }

  updatePipelineEntry(
    id: number,
    body: Partial<PipelineEntry>
  ): Observable<PipelineEntry> {
    return this.update<PipelineEntry>('pipeline', id, body);
  }

  deletePipelineEntry(id: number): Observable<void> {
    return this.remove('pipeline', id);
  }

  // ---------------------------------------
  // Candidate evaluation
  // ---------------------------------------

  evaluate(
    candidateId: number,
    vacancyId: number
  ): Observable<CandidateEvaluation> {

    this.validateId(candidateId);
    this.validateId(vacancyId);

    return this.http.post<CandidateEvaluation>(
      `${this.base}/candidates/${candidateId}/evaluate/${vacancyId}`,
      {}
    );
  }

  // ---------------------------------------
  // Resume upload
  // ---------------------------------------

  uploadResume(
    candidateId: number,
    file: File
  ): Observable<unknown> {

    this.validateId(candidateId);

    if (!file) {
      throw new Error('Please select a resume file.');
    }

    const body = new FormData();

    body.append('file', file, file.name);

    return this.http.post<unknown>(
      `${this.base}/candidates/${candidateId}/resume`,
      body
    );
  }

  // ---------------------------------------
  // Common validation
  // ---------------------------------------

  private validateId(id: number): void {

    if (!Number.isInteger(id) || id <= 0) {
      throw new Error('Invalid recruitment resource ID.');
    }
  }
}
