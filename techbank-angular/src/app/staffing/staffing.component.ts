
import { Component, OnInit, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { RouterLink } from '@angular/router';

interface Placement {
  id: number;
  candidate_id: number;
  client_id: number;
  placement_type: string;
  job_title: string;
  start_date: string;
  end_date: string | null;
  status: string;
  agreed_rate: number;
  currency: string;
}

interface Assignment {
  id: number;
  placement_id: number;
  consultant_name: string;
  assignment_start: string;
  assignment_end: string | null;
  status: string;
}

type StaffingTab = 'placements' | 'assignments' | 'history';

@Component({
  standalone: true,
  selector: 'app-staffing',
  imports: [CommonModule, FormsModule, RouterLink],
  templateUrl: './staffing.component.html',
  styleUrl: './staffing.component.css'
})
export class StaffingComponent implements OnInit {
  private readonly http = inject(HttpClient);

  readonly base = '/api/staffing';

  tab: StaffingTab = 'placements';

  placements: Placement[] = [];
  assignments: Assignment[] = [];
  history: Record<string, unknown>[] = [];

  overview: Record<string, number> = {};

  selectedId = 0;

  error = '';
  notice = '';

  loadingPlacements = false;
  loadingAssignments = false;
  loadingOverview = false;
  loadingHistory = false;

  busyAction = '';

  placement = {
    candidate_id: 0,
    client_id: 0,
    placement_type: 'Contract',
    job_title: '',
    start_date: '',
    end_date: '',
    agreed_rate: 0,
    currency: 'USD',
    notes: ''
  };

  assignment = {
    placement_id: 0,
    consultant_name: '',
    assignment_start: '',
    assignment_end: '',
    notes: ''
  };

  extension = {
    assignment_id: 0,
    new_end: '',
    reason: ''
  };

  readonly placementStatuses = [
    'Proposed',
    'Confirmed',
    'Active',
    'Completed',
    'Cancelled'
  ];

  readonly assignmentStatuses = [
    'Active',
    'On Hold',
    'Completed',
    'Cancelled'
  ];

  ngOnInit(): void {
    this.refresh();
  }

  // get isBusy(): boolean {
  //   return this.busyAction !== '';
  // }
    get isBusy(): boolean {
    return this.busyAction !== '';
  }

  objectKeys(value: unknown): string[] {
    return value && typeof value === 'object' ? Object.keys(value) : [];
  }

  // refresh(): void {

  refresh(): void {
    this.error = '';
    this.notice = '';

    this.loadPlacements();
    this.loadAssignments();
    this.loadOverview();
  }

  loadPlacements(): void {
    this.loadingPlacements = true;

    this.http.get<Placement[]>(`${this.base}/placements`).subscribe({
      next: response => {
        this.placements = Array.isArray(response) ? response : [];
        this.loadingPlacements = false;
      },
      error: () => {
        this.loadingPlacements = false;
        this.error = 'Unable to load placements.';
      }
    });
  }

  loadAssignments(): void {
    this.loadingAssignments = true;

    this.http.get<Assignment[]>(`${this.base}/assignments`).subscribe({
      next: response => {
        this.assignments = Array.isArray(response) ? response : [];
        this.loadingAssignments = false;
      },
      error: () => {
        this.loadingAssignments = false;
        this.error = 'Unable to load assignments.';
      }
    });
  }

  loadOverview(): void {
    this.loadingOverview = true;

    this.http.get<Record<string, number>>(`${this.base}/overview`).subscribe({
      next: response => {
        this.overview = response ?? {};
        this.loadingOverview = false;
      },
      error: () => {
        this.loadingOverview = false;
        this.error = 'Unable to load staffing overview.';
      }
    });
  }

  createPlacement(): void {
    this.error = '';
    this.notice = '';

    const startDate = this.placement.start_date;
    const endDate = this.placement.end_date;

    if (
      !Number.isInteger(this.placement.candidate_id) ||
      this.placement.candidate_id <= 0
    ) {
      this.error = 'Enter a valid candidate ID.';
      return;
    }

    if (
      !Number.isInteger(this.placement.client_id) ||
      this.placement.client_id <= 0
    ) {
      this.error = 'Enter a valid client ID.';
      return;
    }

    if (!this.placement.job_title.trim()) {
      this.error = 'Job title is required.';
      return;
    }

    if (!startDate) {
      this.error = 'Placement start date is required.';
      return;
    }

    if (endDate && endDate < startDate) {
      this.error = 'Placement end date cannot be before its start date.';
      return;
    }

    if (
      !Number.isFinite(this.placement.agreed_rate) ||
      this.placement.agreed_rate < 0
    ) {
      this.error = 'Agreed rate must be a valid non-negative number.';
      return;
    }

    const currency = this.placement.currency.trim().toUpperCase();

    if (!/^[A-Z]{3}$/.test(currency)) {
      this.error = 'Enter a valid three-letter currency code.';
      return;
    }

    this.busyAction = 'create-placement';

    const payload = {
      ...this.placement,
      job_title: this.placement.job_title.trim(),
      currency,
      end_date: endDate || null
    };

    this.http.post<Placement>(`${this.base}/placements`, payload).subscribe({
      next: () => {
        this.busyAction = '';
        this.notice = 'Placement created successfully.';

        this.placement = {
          candidate_id: 0,
          client_id: 0,
          placement_type: 'Contract',
          job_title: '',
          start_date: '',
          end_date: '',
          agreed_rate: 0,
          currency: 'USD',
          notes: ''
        };

        this.refresh();
      },
      error: error => {
        this.busyAction = '';
        this.error = this.getErrorMessage(error, 'Placement creation failed.');
      }
    });
  }

  setPlacementStatus(placement: Placement, status: string): void {
    if (!this.placementStatuses.includes(status)) {
      this.error = 'Invalid placement status.';
      return;
    }

    if (placement.status === status) {
      return;
    }

    this.updateStatus(
      `placement-${placement.id}`,
      `${this.base}/placements/${placement.id}`,
      status,
      'Placement status updated.',
      'Placement status update failed.',
      this.loadPlacements.bind(this)
    );
  }

  createAssignment(): void {
    this.error = '';
    this.notice = '';

    if (!this.assignment.placement_id) {
      this.error = 'Select a placement.';
      return;
    }

    if (!this.placements.some(p => p.id === this.assignment.placement_id)) {
      this.error = 'Select a valid placement.';
      return;
    }

    if (!this.assignment.consultant_name.trim()) {
      this.error = 'Consultant name is required.';
      return;
    }

    if (!this.assignment.assignment_start) {
      this.error = 'Assignment start date is required.';
      return;
    }

    if (
      this.assignment.assignment_end &&
      this.assignment.assignment_end < this.assignment.assignment_start
    ) {
      this.error = 'Assignment end date cannot be before its start date.';
      return;
    }

    this.busyAction = 'create-assignment';

    const payload = {
      ...this.assignment,
      consultant_name: this.assignment.consultant_name.trim(),
      assignment_end: this.assignment.assignment_end || null
    };

    this.http.post<Assignment>(`${this.base}/assignments`, payload).subscribe({
      next: () => {
        this.busyAction = '';
        this.notice = 'Assignment created successfully.';

        this.assignment = {
          placement_id: 0,
          consultant_name: '',
          assignment_start: '',
          assignment_end: '',
          notes: ''
        };

        this.refresh();
      },
      error: error => {
        this.busyAction = '';
        this.error = this.getErrorMessage(error, 'Assignment creation failed.');
      }
    });
  }

  setAssignmentStatus(assignment: Assignment, status: string): void {
    if (!this.assignmentStatuses.includes(status)) {
      this.error = 'Invalid assignment status.';
      return;
    }

    if (assignment.status === status) {
      return;
    }

    this.updateStatus(
      `assignment-${assignment.id}`,
      `${this.base}/assignments/${assignment.id}`,
      status,
      'Assignment status updated.',
      'Assignment status update failed.',
      this.loadAssignments.bind(this)
    );
  }

  extend(): void {
    this.error = '';
    this.notice = '';

    const assignment = this.assignments.find(
      item => item.id === this.extension.assignment_id
    );

    if (!assignment) {
      this.error = 'Select a valid assignment.';
      return;
    }

    if (!this.extension.new_end) {
      this.error = 'New end date is required.';
      return;
    }

    const currentEnd = assignment.assignment_end || assignment.assignment_start;

    if (this.extension.new_end <= currentEnd) {
      this.error = 'New end date must be later than the current assignment end date.';
      return;
    }

    if (!this.extension.reason.trim()) {
      this.error = 'Please provide a reason for the extension.';
      return;
    }

    this.busyAction = 'extend-assignment';

    this.http.post(
      `${this.base}/assignments/${assignment.id}/extensions`,
      {
        new_end: this.extension.new_end,
        reason: this.extension.reason.trim()
      }
    ).subscribe({
      next: () => {
        this.busyAction = '';
        this.notice = 'Assignment extension recorded successfully.';

        this.extension = {
          assignment_id: 0,
          new_end: '',
          reason: ''
        };

        this.refresh();
      },
      error: error => {
        this.busyAction = '';
        this.error = this.getErrorMessage(error, 'Assignment extension failed.');
      }
    });
  }

  loadHistory(id: number): void {
    if (!Number.isInteger(id) || id <= 0) {
      this.error = 'Invalid placement selected.';
      return;
    }

    this.error = '';
    this.notice = '';
    this.history = [];
    this.selectedId = id;
    this.tab = 'history';
    this.loadingHistory = true;

    this.http.get<Record<string, unknown>[]>(
      `${this.base}/placements/${id}/history`
    ).subscribe({
      next: response => {
        this.history = Array.isArray(response) ? response : [];
        this.loadingHistory = false;
      },
      error: error => {
        this.loadingHistory = false;
        this.error = this.getErrorMessage(error, 'Placement history is unavailable.');
      }
    });
  }

  private updateStatus(
    action: string,
    url: string,
    status: string,
    successMessage: string,
    errorMessage: string,
    reload: () => void
  ): void {
    if (this.isBusy) {
      return;
    }

    this.error = '';
    this.notice = '';
    this.busyAction = action;

    this.http.patch(url, { status }).subscribe({
      next: () => {
        this.busyAction = '';
        this.notice = successMessage;
        reload();
        this.loadOverview();
      },
      error: error => {
        this.busyAction = '';
        this.error = this.getErrorMessage(error, errorMessage);
      }
    });
  }

  private getErrorMessage(error: unknown, fallback: string): string {
    if (error instanceof HttpErrorResponse) {
      const message = error.error?.detail || error.error?.message;

      if (typeof message === 'string' && message.trim()) {
        return message;
      }
    }

    return fallback;
  }
}
