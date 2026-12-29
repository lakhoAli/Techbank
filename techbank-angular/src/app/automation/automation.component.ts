
import { Component, OnInit, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { RouterLink } from '@angular/router';

import {
  forkJoin,
  of
} from 'rxjs';

import {
  catchError,
  finalize
} from 'rxjs/operators';

interface Rule {
  id: number;
  name: string;
  target_stage: string;
  action_type: string;
  action_text: string;
  enabled: number | boolean;
}

interface Run {
  id: number;
  rule_name: string;
  pipeline_entry_id: number;
  old_stage: string;
  new_stage: string;
  status: string;
  attempts: number;
  last_error: string | null;
}

interface Task {
  id: number;
  pipeline_entry_id: number;
  title: string;
  status: string;
}

interface Notice {
  id: number;
  pipeline_entry_id: number;
  message: string;
}

interface ProcessResult {
  completed: number;
  failed: number;
}

@Component({
  standalone: true,
  selector: 'app-automation',
  imports: [CommonModule, FormsModule, RouterLink],
  templateUrl: './automation.component.html',
  styleUrl: './automation.component.css'
})
export class AutomationComponent implements OnInit {

  private http = inject(HttpClient);

  private readonly base = '/api/automation';

  tab: 'rules' | 'runs' | 'tasks' | 'notifications' = 'rules';

  rules: Rule[] = [];
  runs: Run[] = [];
  tasks: Task[] = [];
  notifications: Notice[] = [];

  error = '';
  notice = '';

  loading = false;
  busy = false;

  updatingRuleId: number | null = null;
  retryingRunId: number | null = null;
  updatingTaskId: number | null = null;

  form = {
    name: '',
    trigger_type: 'pipeline_stage_changed',
    target_stage: 'Shortlisted',
    action_type: 'create_task',
    action_text: 'Schedule an interview',
    enabled: true
  };

  stages = [
    'Sourced',
    'Applied',
    'Screening',
    'Shortlisted',
    'Interview',
    'Offer',
    'Hired'
  ];

  get pendingCount(): number {
    return this.runs.filter(run => {
      const status = run.status?.toLowerCase();
      return status === 'pending' || status === 'retry';
    }).length;
  }

  get openTaskCount(): number {
    return this.tasks.filter(
      task => task.status?.toLowerCase() === 'open'
    ).length;
  }

  ngOnInit(): void {
    this.refresh();
  }

  refresh(): void {

    if (this.loading) {
      return;
    }

    this.loading = true;
    this.error = '';
    this.notice = '';

    forkJoin({
      rules: this.http.get<Rule[]>(`${this.base}/rules`).pipe(
        catchError(() => of(null))
      ),

      runs: this.http.get<Run[]>(`${this.base}/runs`).pipe(
        catchError(() => of(null))
      ),

      tasks: this.http.get<Task[]>(`${this.base}/tasks`).pipe(
        catchError(() => of(null))
      ),

      notifications: this.http.get<Notice[]>(
        `${this.base}/notifications`
      ).pipe(
        catchError(() => of(null))
      )
    })
    .pipe(
      finalize(() => this.loading = false)
    )
    .subscribe(result => {

      const errors: string[] = [];

      if (result.rules !== null) {
        this.rules = result.rules;
      } else {
        errors.push('Rules unavailable');
      }

      if (result.runs !== null) {
        this.runs = result.runs;
      } else {
        errors.push('Execution history unavailable');
      }

      if (result.tasks !== null) {
        this.tasks = result.tasks;
      } else {
        errors.push('Tasks unavailable');
      }

      if (result.notifications !== null) {
        this.notifications = result.notifications;
      } else {
        errors.push('Notifications unavailable');
      }

      this.error = errors.join('. ');
    });
  }

  create(): void {

    if (this.busy) {
      return;
    }

    const name = this.form.name.trim();
    const actionText = this.form.action_text.trim();

    if (!name || !actionText) {
      this.error = 'Rule name and action text are required.';
      return;
    }

    if (actionText.length > 500) {
      this.error = 'Action text cannot exceed 500 characters.';
      return;
    }

    this.error = '';
    this.notice = '';
    this.busy = true;

    const payload = {
      ...this.form,
      name,
      action_text: actionText
    };

    this.http.post<Rule>(
      `${this.base}/rules`,
      payload
    )
    .pipe(
      finalize(() => this.busy = false)
    )
    .subscribe({

      next: () => {
        this.form.name = '';
        this.form.action_text = '';

        this.notice = 'Automation rule created successfully.';

        this.refresh();
      },

      error: (e: HttpErrorResponse) => {
        this.fail(e, 'Could not create automation rule.');
      }
    });
  }

  toggle(rule: Rule): void {

    if (this.updatingRuleId !== null) {
      return;
    }

    this.error = '';
    this.notice = '';
    this.updatingRuleId = rule.id;

    const enabled = !Boolean(rule.enabled);

    this.http.patch(
      `${this.base}/rules/${rule.id}`,
      { enabled }
    )
    .pipe(
      finalize(() => this.updatingRuleId = null)
    )
    .subscribe({

      next: () => {
        this.notice = 'Automation rule updated.';
        this.refresh();
      },

      error: (e: HttpErrorResponse) => {
        this.fail(e, 'Unable to update automation rule.');
      }
    });
  }

  process(): void {

    if (this.busy) {
      return;
    }

    this.error = '';
    this.notice = '';
    this.busy = true;

    this.http.post<ProcessResult>(
      `${this.base}/runs/process`,
      {}
    )
    .pipe(
      finalize(() => this.busy = false)
    )
    .subscribe({

      next: result => {
        this.notice =
          `Completed ${result.completed}; failed ${result.failed}.`;

        this.refresh();
      },

      error: (e: HttpErrorResponse) => {
        this.fail(e, 'Automation processing failed.');
      }
    });
  }

  retry(run: Run): void {

    if (this.retryingRunId !== null) {
      return;
    }

    this.error = '';
    this.notice = '';
    this.retryingRunId = run.id;

    this.http.post(
      `${this.base}/runs/${run.id}/retry`,
      {}
    )
    .pipe(
      finalize(() => this.retryingRunId = null)
    )
    .subscribe({

      next: () => {
        this.notice = 'Retry requested successfully.';
        this.refresh();
      },

      error: (e: HttpErrorResponse) => {
        this.fail(e, 'Retry request failed.');
      }
    });
  }

  finish(task: Task): void {

    if (this.updatingTaskId !== null) {
      return;
    }

    this.error = '';
    this.notice = '';
    this.updatingTaskId = task.id;

    this.http.patch(
      `${this.base}/tasks/${task.id}`,
      { status: 'Completed' }
    )
    .pipe(
      finalize(() => this.updatingTaskId = null)
    )
    .subscribe({

      next: () => {
        this.notice = 'Task marked as completed.';
        this.refresh();
      },

      error: (e: HttpErrorResponse) => {
        this.fail(e, 'Unable to update task.');
      }
    });
  }

  isEnabled(rule: Rule): boolean {
    return Boolean(rule.enabled);
  }

  private fail(
    e: HttpErrorResponse,
    fallback: string
  ): void {

    const detail = e.error?.detail;

    if (typeof detail === 'string') {
      this.error = detail;
    } else if (Array.isArray(detail)) {
      this.error = detail
        .map(item => item.msg || 'Invalid input')
        .join(', ');
    } else if (e.status === 0) {
      this.error = 'Unable to connect to the backend.';
    } else if (e.status === 403) {
      this.error = 'You do not have permission to perform this action.';
    } else {
      this.error = fallback;
    }
  }
}
