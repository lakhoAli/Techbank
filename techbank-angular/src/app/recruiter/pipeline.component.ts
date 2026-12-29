
import { CommonModule } from '@angular/common';
import { Component, inject, OnInit } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import {
  RecruitmentService,
  PipelineEntry,
  Candidate,
  Vacancy
} from '../core/recruitment.service';

@Component({
  standalone: true,
  imports: [CommonModule, FormsModule, RouterLink],
  templateUrl: './pipeline.component.html',
  styleUrls: ['./crud.component.css', './pipeline.component.css']
})
export class PipelineComponent implements OnInit {
  private readonly api = inject(RecruitmentService);

  readonly stages = [
    'Sourced',
    'Applied',
    'Screening',
    'Shortlisted',
    'Interview',
    'Offer',
    'Hired'
  ];

  entries: PipelineEntry[] = [];
  candidates: Candidate[] = [];
  vacancies: Vacancy[] = [];

  form = {
    candidate_id: 0,
    vacancy_id: 0,
    stage: 'Sourced',
    notes: ''
  };

  error = '';
  message = '';

  loadingPipeline = false;
  loadingCandidates = false;
  loadingVacancies = false;
  creating = false;

  draggedId: number | null = null;
  dragOverStage = '';

  private readonly updatingIds = new Set<number>();
  private readonly deletingIds = new Set<number>();

  ngOnInit(): void {
    this.load();
    this.loadCandidates();
    this.loadVacancies();
  }

  get isLoading(): boolean {
    return this.loadingPipeline ||
      this.loadingCandidates ||
      this.loadingVacancies;
  }

  get availableCandidates(): Candidate[] {
    return this.candidates.filter(candidate =>
      !this.entries.some(entry =>
        entry.candidate_id === candidate.id &&
        entry.vacancy_id === this.form.vacancy_id
      )
    );
  }

  load(): void {
    this.loadingPipeline = true;
    this.error = '';

    this.api.list<PipelineEntry>('pipeline').subscribe({
      next: response => {
        this.entries = Array.isArray(response) ? response : [];
        this.loadingPipeline = false;
      },
      error: () => {
        this.loadingPipeline = false;
        this.error = 'Cannot load the recruitment pipeline.';
      }
    });
  }

  loadCandidates(): void {
    this.loadingCandidates = true;

    this.api.list<Candidate>('candidates').subscribe({
      next: response => {
        this.candidates = Array.isArray(response) ? response : [];
        this.loadingCandidates = false;
      },
      error: () => {
        this.loadingCandidates = false;
        this.error = 'Unable to load candidates.';
      }
    });
  }

  loadVacancies(): void {
    this.loadingVacancies = true;

    this.api.list<Vacancy>('vacancies').subscribe({
      next: response => {
        this.vacancies = Array.isArray(response) ? response : [];
        this.loadingVacancies = false;
      },
      error: () => {
        this.loadingVacancies = false;
        this.error = 'Unable to load vacancies.';
      }
    });
  }

  byStage(stage: string): PipelineEntry[] {
    return this.entries.filter(entry => entry.stage === stage);
  }

  isEntryBusy(id: number): boolean {
    return this.updatingIds.has(id) || this.deletingIds.has(id);
  }

  create(): void {
    this.error = '';
    this.message = '';

    if (!Number.isInteger(this.form.candidate_id) || this.form.candidate_id <= 0) {
      this.error = 'Please select a valid candidate.';
      return;
    }

    if (!Number.isInteger(this.form.vacancy_id) || this.form.vacancy_id <= 0) {
      this.error = 'Please select a valid vacancy.';
      return;
    }

    if (!this.stages.includes(this.form.stage)) {
      this.error = 'Please select a valid pipeline stage.';
      return;
    }

    const candidateExists = this.candidates.some(
      candidate => candidate.id === this.form.candidate_id
    );

    const vacancyExists = this.vacancies.some(
      vacancy => vacancy.id === this.form.vacancy_id
    );

    if (!candidateExists || !vacancyExists) {
      this.error = 'The selected candidate or vacancy is unavailable.';
      return;
    }

    const alreadyExists = this.entries.some(entry =>
      entry.candidate_id === this.form.candidate_id &&
      entry.vacancy_id === this.form.vacancy_id
    );

    if (alreadyExists) {
      this.error = 'This candidate is already in the selected vacancy pipeline.';
      return;
    }

    if (this.creating) {
      return;
    }

    this.creating = true;

    this.api.create('pipeline', {
      ...this.form,
      notes: this.form.notes.trim()
    }).subscribe({
      next: () => {
        this.creating = false;
        this.message = 'Candidate added to the recruitment pipeline.';

        this.form = {
          candidate_id: 0,
          vacancy_id: 0,
          stage: 'Sourced',
          notes: ''
        };

        this.load();
      },
      error: error => {
        this.creating = false;
        this.error = this.getErrorMessage(
          error,
          'Could not add candidate to the pipeline.'
        );
      }
    });
  }

  dragStart(event: DragEvent, entry: PipelineEntry): void {
    if (this.isEntryBusy(entry.id)) {
      event.preventDefault();
      return;
    }

    this.draggedId = entry.id;

    if (event.dataTransfer) {
      event.dataTransfer.effectAllowed = 'move';
      event.dataTransfer.setData('text/plain', String(entry.id));
    }
  }

  dragOver(event: DragEvent, stage: string): void {
    event.preventDefault();

    if (!this.stages.includes(stage)) {
      return;
    }

    this.dragOverStage = stage;

    if (event.dataTransfer) {
      event.dataTransfer.dropEffect = 'move';
    }
  }

  drop(event: DragEvent, stage: string): void {
    event.preventDefault();

    const transferredId = Number(
      event.dataTransfer?.getData('text/plain')
    );

    const id = this.draggedId ?? transferredId;

    this.draggedId = null;
    this.dragOverStage = '';

    if (!Number.isInteger(id) || id <= 0 || !this.stages.includes(stage)) {
      return;
    }

    const entry = this.entries.find(item => item.id === id);

    if (entry && entry.stage !== stage && !this.isEntryBusy(entry.id)) {
      this.move(entry, stage);
    }
  }

  dragEnd(): void {
    this.draggedId = null;
    this.dragOverStage = '';
  }

  move(entry: PipelineEntry, stage: string): void {
    this.error = '';
    this.message = '';

    if (!this.stages.includes(stage)) {
      this.error = 'Invalid recruitment stage.';
      return;
    }

    if (entry.stage === stage || this.isEntryBusy(entry.id)) {
      return;
    }

    this.updatingIds.add(entry.id);

    this.api.update('pipeline', entry.id, { stage }).subscribe({
      next: () => {
        this.updatingIds.delete(entry.id);

        // Update the local card immediately after the server confirms.
        this.entries = this.entries.map(item =>
          item.id === entry.id ? { ...item, stage } : item
        );

        this.message = `${entry.candidate_name} moved to ${stage}.`;
      },
      error: error => {
        this.updatingIds.delete(entry.id);
        this.error = this.getErrorMessage(
          error,
          'Could not update the candidate stage.'
        );

        // Reload to restore the server's actual state.
        this.load();
      }
    });
  }

  schedule(entry: PipelineEntry, event: Event): void {
    const input = event.target as HTMLInputElement;
    const date = input.value;

    if (!date) {
      return;
    }

    if (this.isEntryBusy(entry.id)) {
      return;
    }

    const parsedDate = new Date(date);

    if (Number.isNaN(parsedDate.getTime())) {
      this.error = 'Please enter a valid interview date.';
      return;
    }

    this.error = '';
    this.message = '';
    this.updatingIds.add(entry.id);

    this.api.update('pipeline', entry.id, {
      interview_date: parsedDate.toISOString()
    }).subscribe({
      next: () => {
        this.updatingIds.delete(entry.id);

        this.entries = this.entries.map(item =>
          item.id === entry.id
            ? { ...item, interview_date: parsedDate.toISOString() }
            : item
        );

        this.message = 'Interview date updated.';
      },
      error: error => {
        this.updatingIds.delete(entry.id);
        this.error = this.getErrorMessage(
          error,
          'Could not schedule the interview.'
        );

        this.load();
      }
    });
  }

  remove(entry: PipelineEntry): void {
    if (this.isEntryBusy(entry.id)) {
      return;
    }

    const confirmed = confirm(
      `Remove ${entry.candidate_name} from this vacancy pipeline?`
    );

    if (!confirmed) {
      return;
    }

    this.error = '';
    this.message = '';
    this.deletingIds.add(entry.id);

    this.api.remove('pipeline', entry.id).subscribe({
      next: () => {
        this.deletingIds.delete(entry.id);
        this.entries = this.entries.filter(item => item.id !== entry.id);
        this.message = 'Pipeline entry removed.';
      },
      error: error => {
        this.deletingIds.delete(entry.id);
        this.error = this.getErrorMessage(
          error,
          'Could not remove the pipeline entry.'
        );
      }
    });
  }

  candidateName(entry: PipelineEntry): string {
    return entry.candidate_name?.trim() || `Candidate #${entry.candidate_id}`;
  }

  vacancyTitle(entry: PipelineEntry): string {
    return entry.vacancy_title?.trim() || `Vacancy #${entry.vacancy_id}`;
  }

  private getErrorMessage(error: any, fallback: string): string {
    const detail = error?.error?.detail || error?.error?.message;

    return typeof detail === 'string' && detail.trim()
      ? detail
      : fallback;
  }
}
