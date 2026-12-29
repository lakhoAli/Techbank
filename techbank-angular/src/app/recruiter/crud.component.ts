
import { CommonModule } from '@angular/common';
import { Component, OnInit, inject } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, RouterLink } from '@angular/router';
import {
  RecruitmentService,
  CandidateEvaluation,
  Vacancy
} from '../core/recruitment.service';

type Field = {
  key: string;
  label: string;
  type?: string;
  required?: boolean;
};

type CrudKind = 'candidates' | 'clients' | 'vacancies';

@Component({
  standalone: true,
  imports: [CommonModule, FormsModule, RouterLink],
  templateUrl: './crud.component.html',
  styleUrl: './crud.component.css'
})
export class CrudComponent implements OnInit {
  private readonly route = inject(ActivatedRoute);
  private readonly api = inject(RecruitmentService);

  kind: CrudKind = 'candidates';

  items: Record<string, any>[] = [];
  vacancies: Vacancy[] = [];
  clients: Record<string, any>[] = [];

  fields: Field[] = [];
  form: Record<string, any> = {};

  editing: number | null = null;

  search = '';

  loading = false;
  saving = false;
  deletingId: number | null = null;
  evaluating = false;
  uploadId: number | null = null;

  error = '';
  message = '';

  evaluation: CandidateEvaluation | null = null;
  selectedCandidate: number | null = null;
  selectedVacancy: number | null = null;

  readonly maxResumeSize = 10 * 1024 * 1024;

  readonly configs: Record<CrudKind, Field[]> = {
    candidates: [
      { key: 'name', label: 'Full name', required: true },
      { key: 'email', label: 'Email', type: 'email' },
      { key: 'phone', label: 'Phone' },
      { key: 'location', label: 'Location' },
      { key: 'current_title', label: 'Current title' },
      { key: 'years_experience', label: 'Years experience', type: 'number' },
      { key: 'skills', label: 'Skills (comma separated)' },
      { key: 'notes', label: 'Notes', type: 'textarea' }
    ],

    clients: [
      { key: 'name', label: 'Company name', required: true },
      { key: 'industry', label: 'Industry' },
      { key: 'location', label: 'Location' },
      { key: 'website', label: 'Website', type: 'url' },
      { key: 'contact_name', label: 'Contact name' },
      { key: 'contact_email', label: 'Contact email', type: 'email' },
      { key: 'contact_phone', label: 'Contact phone' },
      { key: 'notes', label: 'Notes', type: 'textarea' }
    ],

    vacancies: [
      { key: 'client_id', label: 'Client', type: 'client', required: true },
      { key: 'title', label: 'Job title', required: true },
      { key: 'description', label: 'Description', type: 'textarea' },
      { key: 'location', label: 'Location' },
      { key: 'country', label: 'Country' },
      { key: 'work_type', label: 'Work type', type: 'work' },
      { key: 'salary_min', label: 'Minimum salary', type: 'number' },
      { key: 'salary_max', label: 'Maximum salary', type: 'number' },
      { key: 'required_skills', label: 'Required skills (comma separated)' },
      { key: 'nice_skills', label: 'Nice-to-have skills (comma separated)' }
    ]
  };

  ngOnInit(): void {
    const routeKind = this.route.snapshot.data['kind'];

    const supportedKinds: CrudKind[] = [
      'candidates',
      'clients',
      'vacancies'
    ];

    this.kind = supportedKinds.includes(routeKind)
      ? routeKind
      : 'candidates';

    this.fields = this.configs[this.kind];

    this.reset();
    this.load();
    this.loadReferenceData();
  }

  get pageTitle(): string {
    return this.kind.charAt(0).toUpperCase() + this.kind.slice(1);
  }

  get entityLabel(): string {
    return this.kind === 'vacancies'
      ? 'vacancy'
      : this.kind === 'candidates'
        ? 'candidate'
        : 'client';
  }

  get isBusy(): boolean {
    return this.loading || this.saving || this.evaluating;
  }

  loadReferenceData(): void {
    if (this.kind === 'candidates') {
      this.api.list<Vacancy>('vacancies').subscribe({
        next: rows => this.vacancies = Array.isArray(rows) ? rows : [],
        error: () => this.error = 'Unable to load vacancies for evaluation.'
      });
    }

    if (this.kind === 'vacancies') {
      this.api.list<Record<string, any>>('clients').subscribe({
        next: rows => this.clients = Array.isArray(rows) ? rows : [],
        error: () => this.error = 'Unable to load clients for vacancies.'
      });
    }
  }

  reset(): void {
    this.editing = null;
    this.form = {};

    for (const field of this.fields) {
      this.form[field.key] = field.type === 'number' ? null : '';
    }

    if (this.kind === 'vacancies') {
      this.form['work_type'] = 'onsite';
    }

    this.error = '';
  }

  load(): void {
    this.loading = true;
    this.error = '';

    this.api.list<Record<string, any>>(
      this.kind,
      this.kind === 'vacancies' ? '' : this.search.trim()
    ).subscribe({
      next: rows => {
        this.items = Array.isArray(rows) ? rows : [];
        this.loading = false;
      },
      error: error => {
        this.loading = false;
        this.error = this.getErrorMessage(
          error,
          `Could not load ${this.kind}. Check API access and the FastAPI server.`
        );
      }
    });
  }

  edit(row: Record<string, any>): void {
    const id = Number(row['id']);

    if (!Number.isInteger(id) || id <= 0) {
      this.error = 'Invalid record selected.';
      return;
    }

    this.error = '';
    this.message = '';
    this.editing = id;
    this.form = { ...row };

    for (const key of ['skills', 'required_skills', 'nice_skills']) {
      if (Array.isArray(this.form[key])) {
        this.form[key] = this.form[key].join(', ');
      }
    }

    window.scrollTo({
      top: 0,
      behavior: 'smooth'
    });
  }

  save(): void {
    if (this.saving) {
      return;
    }

    this.error = '';
    this.message = '';

    const title = String(
      this.form['name'] ?? this.form['title'] ?? ''
    ).trim();

    if (!title) {
      this.error = this.kind === 'vacancies'
        ? 'Job title is required.'
        : this.kind === 'clients'
          ? 'Company name is required.'
          : 'Candidate name is required.';
      return;
    }

    if (this.kind === 'vacancies') {
      if (!this.form['client_id']) {
        this.error = 'Please select a client.';
        return;
      }

      const min = this.toOptionalNumber(this.form['salary_min']);
      const max = this.toOptionalNumber(this.form['salary_max']);

      if (min !== null && min < 0) {
        this.error = 'Minimum salary cannot be negative.';
        return;
      }

      if (max !== null && max < 0) {
        this.error = 'Maximum salary cannot be negative.';
        return;
      }

      if (min !== null && max !== null && max < min) {
        this.error = 'Maximum salary cannot be lower than minimum salary.';
        return;
      }
    }

    if (this.kind === 'candidates') {
      const experience = this.toOptionalNumber(
        this.form['years_experience']
      );

      if (experience !== null && experience < 0) {
        this.error = 'Years of experience cannot be negative.';
        return;
      }
    }

    const body: Record<string, any> = {};

    for (const field of this.fields) {
      // Preserve the existing API rule: name is immutable when editing.
      if (this.editing !== null && field.key === 'name') {
        continue;
      }

      // Preserve the existing API rule for vacancy updates.
      if (
        this.editing !== null &&
        this.kind === 'vacancies' &&
        ['client_id', 'country'].includes(field.key)
      ) {
        continue;
      }

      let value = this.form[field.key];

      if (['skills', 'required_skills', 'nice_skills'].includes(field.key)) {
        value = String(value || '')
          .split(',')
          .map((skill: string) => skill.trim())
          .filter(Boolean);
      }

      if (field.type === 'number' || field.type === 'client') {
        value = this.toOptionalNumber(value);
      } else if (typeof value === 'string') {
        value = value.trim();
      }

      body[field.key] = value;
    }

    this.saving = true;

    const request = this.editing === null
      ? this.api.create(this.kind, body)
      : this.api.update(this.kind, this.editing, body);

    request.subscribe({
      next: () => {
        this.saving = false;
        this.message = this.editing === null
          ? `${this.entityLabel} created successfully.`
          : `${this.entityLabel} updated successfully.`;

        this.reset();
        this.load();
      },
      error: error => {
        this.saving = false;
        this.error = this.getErrorMessage(
          error,
          'Save failed. Check required fields and permissions.'
        );
      }
    });
  }

  remove(row: Record<string, any>): void {
    const id = Number(row['id']);

    if (!Number.isInteger(id) || id <= 0 || this.deletingId !== null) {
      return;
    }

    const label = row['name'] || row['title'] || `record #${id}`;

    if (!confirm(`Delete ${label}? This action cannot be undone.`)) {
      return;
    }

    this.error = '';
    this.message = '';
    this.deletingId = id;

    this.api.remove(this.kind, id).subscribe({
      next: () => {
        this.deletingId = null;
        this.message = `${this.entityLabel} deleted successfully.`;

        if (this.editing === id) {
          this.reset();
        }

        this.load();
      },
      error: error => {
        this.deletingId = null;
        this.error = this.getErrorMessage(error, 'Delete failed.');
      }
    });
  }

  evaluate(row: Record<string, any>): void {
    const candidateId = Number(row['id']);

    if (!Number.isInteger(candidateId) || candidateId <= 0) {
      this.error = 'Invalid candidate selected.';
      return;
    }

    if (!this.selectedVacancy) {
      this.error = 'Select a vacancy for evaluation first.';
      return;
    }

    if (this.evaluating) {
      return;
    }

    this.error = '';
    this.message = '';
    this.evaluation = null;
    this.selectedCandidate = candidateId;
    this.evaluating = true;

    this.api.evaluate(candidateId, this.selectedVacancy).subscribe({
      next: result => {
        this.evaluation = result;
        this.evaluating = false;
        this.message = 'Candidate evaluation completed.';
      },
      error: error => {
        this.evaluating = false;
        this.error = this.getErrorMessage(
          error,
          'Candidate evaluation failed.'
        );
      }
    });
  }

  upload(event: Event, row: Record<string, any>): void {
    const input = event.target as HTMLInputElement;
    const file = input.files?.[0];

    if (!file) {
      return;
    }

    const candidateId = Number(row['id']);

    if (!Number.isInteger(candidateId) || candidateId <= 0) {
      this.error = 'Invalid candidate selected.';
      input.value = '';
      return;
    }

    const extension = file.name.split('.').pop()?.toLowerCase();

    if (!extension || !['pdf', 'docx', 'txt'].includes(extension)) {
      this.error = 'Only PDF, DOCX, and TXT resume files are allowed.';
      input.value = '';
      return;
    }

    if (file.size === 0) {
      this.error = 'The selected file is empty.';
      input.value = '';
      return;
    }

    if (file.size > this.maxResumeSize) {
      this.error = 'Resume file must not exceed 10 MB.';
      input.value = '';
      return;
    }

    if (this.uploadId !== null) {
      input.value = '';
      return;
    }

    this.error = '';
    this.message = '';
    this.uploadId = candidateId;

    this.api.uploadResume(candidateId, file).subscribe({
      next: () => {
        this.uploadId = null;
        this.message = `Resume uploaded successfully for ${row['name'] || 'candidate'}.`;
        input.value = '';
        this.load();
      },
      error: error => {
        this.uploadId = null;
        this.error = this.getErrorMessage(
          error,
          'Resume upload failed.'
        );
        input.value = '';
      }
    });
  }

  isUploading(row: Record<string, any>): boolean {
    return this.uploadId === Number(row['id']);
  }

  isDeleting(row: Record<string, any>): boolean {
    return this.deletingId === Number(row['id']);
  }

  private toOptionalNumber(value: unknown): number | null {
    if (value === null || value === undefined || value === '') {
      return null;
    }

    const number = Number(value);

    return Number.isFinite(number) ? number : null;
  }

  private getErrorMessage(error: any, fallback: string): string {
    const detail = error?.error?.detail || error?.error?.message;

    return typeof detail === 'string' && detail.trim()
      ? detail
      : fallback;
  }
}
