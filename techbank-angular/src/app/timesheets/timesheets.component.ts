
import { Component, inject, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { HttpClient, HttpErrorResponse, HttpParams } from '@angular/common/http';
import { RouterLink } from '@angular/router';

interface Sheet {
  id: number;
  assignment_id: number;
  week_start: string;
  status: string;
  regular_hours: number;
  overtime_hours: number;
  billable_hours: number;
  total_hours: number;
  entries?: Entry[];
}

interface Entry {
  id: number;
  work_date: string;
  regular_hours: number;
  overtime_hours: number;
  billable: boolean;
  notes: string;
}

interface Leave {
  id: number;
  assignment_id: number;
  start_date: string;
  end_date: string;
  leave_type: string;
  status: string;
  reason: string;
}

interface AttendanceReport {
  assignment_id: number;
  days_worked: number;
  regular_hours: number;
  overtime_hours: number;
  billable_hours: number;
  [key: string]: number;
}

@Component({
  standalone: true,
  selector: 'app-timesheets',
  imports: [CommonModule, FormsModule, RouterLink],
  templateUrl: './timesheets.component.html',
  styleUrl: './timesheets.component.css'
})
export class TimesheetsComponent implements OnInit {

  private readonly http = inject(HttpClient);
  private readonly base = '/api/workforce';

  tab: 'timesheets' | 'leave' | 'reports' = 'timesheets';

  error = '';
  notice = '';

  loading = false;
  busy = false;
  reportLoading = false;

  sheets: Sheet[] = [];
  selected: Sheet | null = null;
  entries: Entry[] = [];
  leaves: Leave[] = [];
  report: AttendanceReport[] = [];

  createForm = {
    assignment_id: 0,
    week_start: ''
  };

  entry = {
    work_date: '',
    regular_hours: 8,
    overtime_hours: 0,
    billable: true,
    notes: ''
  };

  leaveForm = {
    assignment_id: 0,
    start_date: '',
    end_date: '',
    leave_type: 'Annual',
    reason: ''
  };

  reportForm = {
    start: '',
    end: ''
  };

  reviewer = '';
  reason = '';

  readonly leaveTypes = [
    'Annual',
    'Sick',
    'Unpaid',
    'Other'
  ];

  private sheetsRequestId = 0;
  private leaveRequestId = 0;
  private detailsRequestId = 0;
  private reportRequestId = 0;

  ngOnInit(): void {
    this.refresh();
  }

  // -------------------------
  // Navigation
  // -------------------------

  setTab(tab: 'timesheets' | 'leave' | 'reports'): void {
    this.tab = tab;
    this.error = '';
    this.notice = '';

    if (tab === 'reports') {
      this.report = [];
    }
  }

  // -------------------------
  // Refresh data
  // -------------------------

  refresh(): void {
    this.error = '';
    this.loadSheets();
    this.loadLeaves();
  }

  private loadSheets(): void {
    const requestId = ++this.sheetsRequestId;

    this.loading = true;

    this.http.get<Sheet[]>(`${this.base}/timesheets`).subscribe({
      next: items => {
        if (requestId !== this.sheetsRequestId) return;

        this.sheets = Array.isArray(items) ? items : [];

        if (this.selected) {
          const updated = this.sheets.find(
            item => item.id === this.selected?.id
          );

          this.selected = updated ?? null;

          if (!updated) {
            this.clearSelected();
          }
        }

        this.loading = false;
      },
      error: error => {
        if (requestId !== this.sheetsRequestId) return;

        this.loading = false;
        this.fail(error, 'Could not load timesheets.');
      }
    });
  }

  private loadLeaves(): void {
    const requestId = ++this.leaveRequestId;

    this.http.get<Leave[]>(`${this.base}/leave`).subscribe({
      next: items => {
        if (requestId !== this.leaveRequestId) return;
        this.leaves = Array.isArray(items) ? items : [];
      },
      error: error => {
        if (requestId !== this.leaveRequestId) return;
        this.fail(error, 'Could not load leave requests.');
      }
    });
  }

  // -------------------------
  // Timesheet selection
  // -------------------------

  select(sheet: Sheet): void {
    if (this.selected?.id === sheet.id) return;

    this.selected = sheet;
    this.entries = [];
    this.error = '';
    this.notice = '';

    this.loadDetails();
  }

  private clearSelected(): void {
    ++this.detailsRequestId;

    this.selected = null;
    this.entries = [];
  }

  loadDetails(): void {
    if (!this.selected) return;

    const id = this.selected.id;
    const requestId = ++this.detailsRequestId;

    this.http.get<Sheet & { entries: Entry[] }>(
      `${this.base}/timesheets/${id}`
    ).subscribe({
      next: result => {
        if (requestId !== this.detailsRequestId) return;

        this.selected = result;
        this.entries = Array.isArray(result.entries)
          ? result.entries
          : [];
      },
      error: error => {
        if (requestId !== this.detailsRequestId) return;
        this.fail(error, 'Could not load timesheet entries.');
      }
    });
  }

  // -------------------------
  // Create timesheet
  // -------------------------

  create(): void {
    if (this.busy) return;

    if (
      !Number.isInteger(this.createForm.assignment_id) ||
      this.createForm.assignment_id <= 0
    ) {
      this.error = 'Enter a valid staffing assignment ID.';
      return;
    }

    if (!this.createForm.week_start) {
      this.error = 'Select a week starting date.';
      return;
    }

    const date = this.parseDate(this.createForm.week_start);

    if (!date || date.getDay() !== 1) {
      this.error = 'The week starting date must be a Monday.';
      return;
    }

    this.busy = true;
    this.error = '';
    this.notice = '';

    this.http.post(
      `${this.base}/timesheets`,
      this.createForm
    ).subscribe({
      next: () => {
        this.busy = false;
        this.notice = 'Timesheet created successfully.';

        this.createForm = {
          assignment_id: 0,
          week_start: ''
        };

        this.refresh();
      },
      error: error => {
        this.fail(error, 'Could not create timesheet.');
      }
    });
  }

  // -------------------------
  // Save daily hours
  // -------------------------

  saveEntry(): void {
    if (!this.selected || this.busy) return;

    if (!this.canEditSelected()) {
      this.error = 'This timesheet can no longer be edited.';
      return;
    }

    if (!this.entry.work_date) {
      this.error = 'Select a work date.';
      return;
    }

    const workDate = this.parseDate(this.entry.work_date);
    const weekStart = this.parseDate(this.selected.week_start);

    if (!workDate || !weekStart) {
      this.error = 'Invalid work date or timesheet week.';
      return;
    }

    const weekEnd = new Date(weekStart);
    weekEnd.setDate(weekEnd.getDate() + 6);

    if (workDate < weekStart || workDate > weekEnd) {
      this.error = 'Work date must fall within the selected timesheet week.';
      return;
    }

    const regular = Number(this.entry.regular_hours);
    const overtime = Number(this.entry.overtime_hours);

    if (!Number.isFinite(regular) || regular < 0 || regular > 24) {
      this.error = 'Regular hours must be between 0 and 24.';
      return;
    }

    if (!Number.isFinite(overtime) || overtime < 0 || overtime > 24) {
      this.error = 'Overtime hours must be between 0 and 24.';
      return;
    }

    if (regular + overtime > 24) {
      this.error = 'Total daily hours cannot exceed 24.';
      return;
    }

    if (regular + overtime === 0) {
      this.error = 'Enter at least one hour.';
      return;
    }

    const id = this.selected.id;

    const payload = {
      work_date: this.entry.work_date,
      regular_hours: regular,
      overtime_hours: overtime,
      billable: this.entry.billable,
      notes: this.entry.notes.trim()
    };

    this.busy = true;
    this.error = '';
    this.notice = '';

    this.http.put(
      `${this.base}/timesheets/${id}/entries`,
      payload
    ).subscribe({
      next: () => {
        this.busy = false;
        this.notice = 'Working hours saved successfully.';

        this.loadDetails();
        this.loadSheets();
      },
      error: error => {
        this.fail(error, 'Hours could not be saved.');
      }
    });
  }

  canEditSelected(): boolean {
    const status = this.selected?.status?.toLowerCase();

    return status === 'draft' || status === 'rejected';
  }

  // -------------------------
  // Submit timesheet
  // -------------------------

  submit(): void {
    if (!this.selected || this.busy || !this.canEditSelected()) {
      return;
    }

    if (!this.entries.length) {
      this.error = 'Add at least one daily entry before submitting.';
      return;
    }

    if (!confirm('Submit timesheet for review?')) {
      return;
    }

    const id = this.selected.id;

    this.busy = true;
    this.error = '';
    this.notice = '';

    this.http.post(
      `${this.base}/timesheets/${id}/submit`,
      {}
    ).subscribe({
      next: () => {
        this.busy = false;
        this.notice = 'Timesheet submitted for review.';

        this.loadDetails();
        this.loadSheets();
      },
      error: error => {
        this.fail(error, 'Timesheet submission failed.');
      }
    });
  }

  // -------------------------
  // Review timesheet
  // -------------------------

  review(decision: 'Approved' | 'Rejected'): void {
    if (
      !this.selected ||
      this.busy ||
      this.selected.status?.toLowerCase() !== 'submitted'
    ) {
      return;
    }

    if (!this.reviewer.trim()) {
      this.error = 'Reviewer name is required.';
      return;
    }

    if (decision === 'Rejected' && !this.reason.trim()) {
      this.error = 'A rejection reason is required.';
      return;
    }

    if (!confirm(`Confirm timesheet ${decision.toLowerCase()}?`)) {
      return;
    }

    const id = this.selected.id;

    this.busy = true;
    this.error = '';
    this.notice = '';

    this.http.post(
      `${this.base}/timesheets/${id}/review`,
      {
        decision,
        reviewer: this.reviewer.trim(),
        reason: this.reason.trim()
      }
    ).subscribe({
      next: () => {
        this.busy = false;
        this.notice = `Timesheet ${decision.toLowerCase()} successfully.`;
        this.reason = '';

        this.loadDetails();
        this.loadSheets();
      },
      error: error => {
        this.fail(error, 'Timesheet review failed.');
      }
    });
  }

  // -------------------------
  // Request leave
  // -------------------------

  requestLeave(): void {
    if (this.busy) return;

    if (
      !Number.isInteger(this.leaveForm.assignment_id) ||
      this.leaveForm.assignment_id <= 0
    ) {
      this.error = 'Enter a valid staffing assignment ID.';
      return;
    }

    if (!this.leaveForm.start_date || !this.leaveForm.end_date) {
      this.error = 'Select both leave dates.';
      return;
    }

    const start = this.parseDate(this.leaveForm.start_date);
    const end = this.parseDate(this.leaveForm.end_date);

    if (!start || !end || end < start) {
      this.error = 'Leave end date must be on or after the start date.';
      return;
    }

    if (!this.leaveTypes.includes(this.leaveForm.leave_type)) {
      this.error = 'Select a valid leave type.';
      return;
    }

    this.busy = true;
    this.error = '';
    this.notice = '';

    this.http.post(
      `${this.base}/leave`,
      {
        ...this.leaveForm,
        reason: this.leaveForm.reason.trim()
      }
    ).subscribe({
      next: () => {
        this.busy = false;
        this.notice = 'Leave request created successfully.';

        this.leaveForm = {
          assignment_id: 0,
          start_date: '',
          end_date: '',
          leave_type: 'Annual',
          reason: ''
        };

        this.loadLeaves();
      },
      error: error => {
        this.fail(error, 'Leave request failed.');
      }
    });
  }

  // -------------------------
  // Review leave request
  // -------------------------

  reviewLeave(
    item: Leave,
    decision: 'Approved' | 'Rejected'
  ): void {
    if (this.busy || item.status?.toLowerCase() !== 'pending') {
      return;
    }

    if (!this.reviewer.trim()) {
      this.error = 'Reviewer name is required.';
      return;
    }

    if (!confirm(`Confirm leave request ${decision.toLowerCase()}?`)) {
      return;
    }

    this.busy = true;
    this.error = '';
    this.notice = '';

    this.http.post(
      `${this.base}/leave/${item.id}/review`,
      {
        decision,
        reviewer: this.reviewer.trim()
      }
    ).subscribe({
      next: () => {
        this.busy = false;
        this.notice = `Leave request ${decision.toLowerCase()}.`;
        this.loadLeaves();
      },
      error: error => {
        this.fail(error, 'Leave review failed.');
      }
    });
  }

  // -------------------------
  // Attendance report
  // -------------------------

  loadReport(): void {
    if (this.reportLoading) return;

    if (!this.reportForm.start || !this.reportForm.end) {
      this.error = 'Select both report dates.';
      return;
    }

    const start = this.parseDate(this.reportForm.start);
    const end = this.parseDate(this.reportForm.end);

    if (!start || !end || end < start) {
      this.error = 'Report end date must be on or after the start date.';
      return;
    }

    const requestId = ++this.reportRequestId;

    const params = new HttpParams()
      .set('start', this.reportForm.start)
      .set('end', this.reportForm.end);

    this.reportLoading = true;
    this.error = '';
    this.notice = '';

    this.http.get<AttendanceReport[]>(
      `${this.base}/reports/attendance`,
      { params }
    ).subscribe({
      next: items => {
        if (requestId !== this.reportRequestId) return;

        this.report = Array.isArray(items) ? items : [];
        this.reportLoading = false;
      },
      error: error => {
        if (requestId !== this.reportRequestId) return;

        this.reportLoading = false;
        this.fail(error, 'Attendance report unavailable.');
      }
    });
  }

  // -------------------------
  // Date helper
  // -------------------------

  private parseDate(value: string): Date | null {
    if (!/^\d{4}-\d{2}-\d{2}$/.test(value)) {
      return null;
    }

    const [year, month, day] = value.split('-').map(Number);
    const date = new Date(year, month - 1, day);

    if (
      date.getFullYear() !== year ||
      date.getMonth() !== month - 1 ||
      date.getDate() !== day
    ) {
      return null;
    }

    return date;
  }

  // -------------------------
  // Error handling
  // -------------------------

  private fail(
    error: HttpErrorResponse,
    fallback: string
  ): void {
    this.busy = false;
    this.reportLoading = false;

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
    } else if (error.status === 403) {
      this.error = 'You do not have permission to perform this action.';
    } else if (error.status === 404) {
      this.error = 'The requested workforce record was not found.';
    } else if (error.status === 0) {
      this.error = 'Unable to connect to the server.';
    } else {
      this.error = fallback;
    }
  }
}
