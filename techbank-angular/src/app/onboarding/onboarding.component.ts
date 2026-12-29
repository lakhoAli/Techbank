
import { Component, OnInit, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { RouterLink } from '@angular/router';
import { AuthService } from '../core/auth.service';

interface RecordItem {
  id: number;
  candidate_id: number;
  job_title: string;
  client_name: string;
  offer_status: string;
  verification_status: string;
  joining_status: string;
  joining_date: string | null;
}

interface Task {
  id: number;
  title: string;
  status: string;
  due_date: string | null;
}

interface DocumentItem {
  id: number;
  original_name: string;
  review_status: string;
  size: number;
}

interface ActivityEvent {
  event?: string;
  created_at?: string;
  [key: string]: unknown;
}

@Component({
  standalone: true,
  selector: 'app-onboarding',
  imports: [CommonModule, FormsModule, RouterLink],
  templateUrl: './onboarding.component.html',
  styleUrl: './onboarding.component.css'
})
export class OnboardingComponent implements OnInit {

  private readonly http = inject(HttpClient);

  readonly auth = inject(AuthService);
  readonly base = '/api/onboarding';

  records: RecordItem[] = [];
  selected: RecordItem | null = null;

  tasks: Task[] = [];
  documents: DocumentItem[] = [];
  events: ActivityEvent[] = [];

  error = '';
  notice = '';

  loading = false;
  busy = false;
  taskBusy = false;
  documentBusy = false;

  private recordsRequestId = 0;
  private detailsRequestId = 0;

  form = {
    candidate_id: 0,
    job_title: '',
    client_name: '',
    joining_date: '',
    notes: ''
  };

  task = {
    title: '',
    due_date: ''
  };

  readonly verificationStatuses = [
    'Not Started',
    'In Progress',
    'Verified',
    'Needs Review',
    'Failed'
  ];

  readonly joiningStatuses = [
    'Not Confirmed',
    'Confirmed',
    'Joined',
    'No Show'
  ];

  readonly taskStatuses = [
    'Pending',
    'In Progress',
    'Completed'
  ];

  get recruiter(): boolean {
    const role = this.auth.user()?.role?.toLowerCase();
    return role === 'recruiter' || role === 'admin';
  }

  get canDecideOffer(): boolean {
    return !this.recruiter &&
      this.selected?.offer_status?.toLowerCase() === 'pending';
  }

  ngOnInit(): void {
    this.refresh();
  }

  // -------------------------
  // Load onboarding records
  // -------------------------

  refresh(): void {
    const requestId = ++this.recordsRequestId;

    this.loading = true;
    this.error = '';

    const endpoint = this.recruiter ? '/records' : '/my';

    this.http.get<RecordItem[]>(this.base + endpoint).subscribe({
      next: items => {
        if (requestId !== this.recordsRequestId) return;

        this.records = Array.isArray(items) ? items : [];

        if (this.selected) {
          const updated = this.records.find(
            item => item.id === this.selected?.id
          );

          this.selected = updated ?? null;

          if (!updated) {
            this.clearDetails();
          }
        }

        this.loading = false;
      },
      error: error => {
        if (requestId !== this.recordsRequestId) return;

        this.loading = false;
        this.fail(error, 'Unable to load onboarding records.');
      }
    });
  }

  // -------------------------
  // Select onboarding record
  // -------------------------

  choose(item: RecordItem): void {
    if (this.selected?.id === item.id) return;

    this.selected = item;
    this.error = '';
    this.notice = '';

    this.loadDetails();
  }

  private clearDetails(): void {
    ++this.detailsRequestId;

    this.selected = null;
    this.tasks = [];
    this.documents = [];
    this.events = [];
  }

  // -------------------------
  // Load record details
  // -------------------------

  loadDetails(): void {
    if (!this.selected) return;

    const id = this.selected.id;
    const requestId = ++this.detailsRequestId;

    const prefix = this.recruiter
      ? `/records/${id}`
      : `/my/${id}`;

    this.tasks = [];
    this.documents = [];
    this.events = [];

    this.http.get<Task[]>(
      this.base + prefix + '/tasks'
    ).subscribe({
      next: items => {
        if (requestId !== this.detailsRequestId) return;
        this.tasks = Array.isArray(items) ? items : [];
      },
      error: error => {
        if (requestId !== this.detailsRequestId) return;
        this.fail(error, 'Unable to load the joining checklist.');
      }
    });

    this.http.get<DocumentItem[]>(
      this.base + prefix + '/documents'
    ).subscribe({
      next: items => {
        if (requestId !== this.detailsRequestId) return;
        this.documents = Array.isArray(items) ? items : [];
      },
      error: error => {
        if (requestId !== this.detailsRequestId) return;
        this.fail(error, 'Unable to load documents.');
      }
    });

    if (this.recruiter) {
      this.http.get<ActivityEvent[]>(
        this.base + prefix + '/events'
      ).subscribe({
        next: items => {
          if (requestId !== this.detailsRequestId) return;
          this.events = Array.isArray(items) ? items : [];
        },
        error: () => {
          if (requestId !== this.detailsRequestId) return;
          this.events = [];
        }
      });
    }
  }

  // -------------------------
  // Create onboarding
  // -------------------------

  create(): void {
    if (!this.recruiter || this.busy) return;

    const jobTitle = this.form.job_title.trim();

    if (!Number.isInteger(this.form.candidate_id) ||
        this.form.candidate_id <= 0) {
      this.error = 'Enter a valid candidate ID.';
      return;
    }

    if (!jobTitle) {
      this.error = 'Job title is required.';
      return;
    }

    if (jobTitle.length > 200) {
      this.error = 'Job title cannot exceed 200 characters.';
      return;
    }

    this.busy = true;
    this.error = '';
    this.notice = '';

    const payload = {
      candidate_id: this.form.candidate_id,
      job_title: jobTitle,
      client_name: this.form.client_name.trim(),
      joining_date: this.form.joining_date || null,
      notes: this.form.notes.trim()
    };

    this.http.post<RecordItem>(
      this.base + '/records',
      payload
    ).subscribe({
      next: created => {
        this.busy = false;

        this.form = {
          candidate_id: 0,
          job_title: '',
          client_name: '',
          joining_date: '',
          notes: ''
        };

        this.notice = 'Onboarding created successfully.';

        if (created?.id) {
          this.selected = created;
          this.tasks = [];
          this.documents = [];
          this.events = [];
          this.loadDetails();
        }

        this.refresh();
      },
      error: error => {
        this.fail(error, 'Unable to create onboarding.');
      }
    });
  }

  // -------------------------
  // Update onboarding
  // -------------------------

  update(fields: Record<string, unknown>): void {
    if (!this.recruiter || !this.selected || this.busy) return;

    const id = this.selected.id;

    this.busy = true;
    this.error = '';
    this.notice = '';

    this.http.patch<RecordItem>(
      `${this.base}/records/${id}`,
      fields
    ).subscribe({
      next: updated => {
        this.busy = false;

        if (updated) {
          this.selected = updated;
        }

        this.notice = 'Onboarding record updated successfully.';
        this.refresh();
      },
      error: error => {
        this.fail(error, 'Unable to update onboarding.');
      }
    });
  }

  // -------------------------
  // Candidate offer decision
  // -------------------------

  decide(decision: 'Accepted' | 'Declined'): void {
    if (!this.selected || !this.canDecideOffer || this.busy) {
      return;
    }

    if (!confirm(`Confirm offer ${decision.toLowerCase()}?`)) {
      return;
    }

    const id = this.selected.id;

    this.busy = true;
    this.error = '';
    this.notice = '';

    this.http.post(
      `${this.base}/my/${id}/offer`,
      { decision }
    ).subscribe({
      next: () => {
        this.busy = false;
        this.notice = `Offer ${decision.toLowerCase()} successfully.`;
        this.refresh();
      },
      error: error => {
        this.fail(error, 'Unable to record offer decision.');
      }
    });
  }

  // -------------------------
  // Add checklist task
  // -------------------------

  addTask(): void {
    if (!this.recruiter || !this.selected || this.taskBusy) {
      return;
    }

    const title = this.task.title.trim();

    if (!title) {
      this.error = 'Task title is required.';
      return;
    }

    if (title.length > 200) {
      this.error = 'Task title cannot exceed 200 characters.';
      return;
    }

    const id = this.selected.id;

    this.taskBusy = true;
    this.error = '';

    this.http.post(
      `${this.base}/records/${id}/tasks`,
      {
        title,
        due_date: this.task.due_date || null
      }
    ).subscribe({
      next: () => {
        this.taskBusy = false;
        this.task = { title: '', due_date: '' };
        this.notice = 'Checklist task added.';
        this.loadDetails();
      },
      error: error => {
        this.taskBusy = false;
        this.fail(error, 'Unable to add checklist task.');
      }
    });
  }

  // -------------------------
  // Update checklist task
  // -------------------------

  updateTask(item: Task, status: string): void {
    if (!this.recruiter || !this.selected || this.taskBusy) {
      return;
    }

    if (!this.taskStatuses.includes(status)) {
      this.error = 'Invalid task status.';
      return;
    }

    const id = this.selected.id;

    this.taskBusy = true;
    this.error = '';

    this.http.patch(
      `${this.base}/records/${id}/tasks/${item.id}`,
      { status }
    ).subscribe({
      next: () => {
        this.taskBusy = false;
        this.notice = 'Checklist task updated.';
        this.loadDetails();
      },
      error: error => {
        this.taskBusy = false;
        this.fail(error, 'Unable to update checklist task.');
      }
    });
  }

  // -------------------------
  // Upload document
  // -------------------------

  upload(event: Event): void {
    const input = event.target as HTMLInputElement;
    const file = input.files?.[0];

    if (!file || !this.selected || this.documentBusy) return;

    const allowedTypes = [
      'application/pdf',
      'image/png',
      'image/jpeg'
    ];

    const allowedExtensions = /\.(pdf|png|jpe?g)$/i;

    if (
      !allowedTypes.includes(file.type) ||
      !allowedExtensions.test(file.name)
    ) {
      this.error = 'Only PDF, PNG and JPEG files are allowed.';
      input.value = '';
      return;
    }

    if (file.size === 0) {
      this.error = 'The selected file is empty.';
      input.value = '';
      return;
    }

    if (file.size > 5 * 1024 * 1024) {
      this.error = 'Maximum file size is 5 MB.';
      input.value = '';
      return;
    }

    const id = this.selected.id;

    const prefix = this.recruiter
      ? `/records/${id}`
      : `/my/${id}`;

    const data = new FormData();
    data.append('file', file, file.name);

    this.documentBusy = true;
    this.error = '';

    this.http.post(
      this.base + prefix + '/documents',
      data
    ).subscribe({
      next: () => {
        this.documentBusy = false;
        input.value = '';

        this.notice = 'Document uploaded successfully.';
        this.loadDetails();
      },
      error: error => {
        this.documentBusy = false;
        input.value = '';

        this.fail(error, 'Document upload failed.');
      }
    });
  }

  // -------------------------
  // Review document
  // -------------------------

  review(
    doc: DocumentItem,
    status: 'Approved' | 'Rejected'
  ): void {
    if (!this.recruiter || !this.selected || this.documentBusy) {
      return;
    }

    if (!confirm(`Confirm document ${status.toLowerCase()}?`)) {
      return;
    }

    const id = this.selected.id;

    this.documentBusy = true;
    this.error = '';

    this.http.patch(
      `${this.base}/records/${id}/documents/${doc.id}`,
      { status }
    ).subscribe({
      next: () => {
        this.documentBusy = false;
        this.notice = `Document ${status.toLowerCase()}.`;
        this.loadDetails();
      },
      error: error => {
        this.documentBusy = false;
        this.fail(error, 'Document review failed.');
      }
    });
  }

  // -------------------------
  // Download document
  // -------------------------

  download(doc: DocumentItem): void {
    if (!this.recruiter || !this.selected || this.documentBusy) {
      return;
    }

    const id = this.selected.id;

    this.documentBusy = true;
    this.error = '';

    this.http.get(
      `${this.base}/records/${id}/documents/${doc.id}/download`,
      { responseType: 'blob' }
    ).subscribe({
      next: blob => {
        this.documentBusy = false;

        if (!blob.size) {
          this.error = 'The downloaded document is empty.';
          return;
        }

        const url = URL.createObjectURL(blob);
        const anchor = document.createElement('a');

        anchor.href = url;
        anchor.download = doc.original_name || 'document';
        anchor.style.display = 'none';

        document.body.appendChild(anchor);
        anchor.click();
        anchor.remove();

        window.setTimeout(() => {
          URL.revokeObjectURL(url);
        }, 1000);
      },
      error: error => {
        this.documentBusy = false;
        this.fail(error, 'Document download failed.');
      }
    });
  }

  // -------------------------
  // Error handling
  // -------------------------

  private fail(
    error: HttpErrorResponse,
    fallback: string
  ): void {
    this.busy = false;
    this.taskBusy = false;
    this.documentBusy = false;

    const detail = error.error?.detail;

    if (typeof detail === 'string') {
      this.error = detail;
      return;
    }

    if (Array.isArray(detail)) {
      this.error = detail
        .map(item => item?.msg)
        .filter(Boolean)
        .join(', ') || fallback;
      return;
    }

    if (error.status === 401) {
      this.error = 'Your session has expired. Please sign in again.';
      return;
    }

    if (error.status === 403) {
      this.error = 'You do not have permission to perform this action.';
      return;
    }

    if (error.status === 404) {
      this.error = 'The requested onboarding record was not found.';
      return;
    }

    if (error.status === 0) {
      this.error = 'Unable to connect to the server. Check your connection.';
      return;
    }

    this.error = fallback;
  }
}
