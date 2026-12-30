
import { CommonModule } from '@angular/common';
import { Component, inject, OnInit } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { finalize } from 'rxjs';

import { User } from '../../core/auth.service';

type StaffRole = 'recruiter' | 'admin';
type StaffStatus = 'Active' | 'Pending' | 'Disabled';

@Component({
  selector: 'app-admin',
  standalone: true,
  imports: [CommonModule, FormsModule, RouterLink],
  template: `
    <section class="portal">

      <header class="admin-header">
        <div>
          <a routerLink="/recruiter">← Dashboard</a>
          <h1>Staff Administration</h1>
          <p>Manage staff accounts, permissions and account status.</p>
        </div>

        <button type="button" (click)="load()" [disabled]="loading">
          {{ loading ? 'Refreshing...' : 'Refresh Users' }}
        </button>
      </header>

      <div *ngIf="error" class="alert error" role="alert">
        {{ error }}
      </div>

      <div *ngIf="notice" class="alert success" role="status">
        {{ notice }}
      </div>

      <!-- Create staff account -->
      <form class="admin-form" (ngSubmit)="create()">
        <h2>Create Staff Account</h2>

        <div class="form-grid">

          <label>
            Full name
            <input
              name="name"
              [(ngModel)]="form.name"
              placeholder="Enter full name"
              maxlength="120"
              autocomplete="name"
              required
            >
          </label>

          <label>
            Email address
            <input
              name="email"
              type="email"
              [(ngModel)]="form.email"
              placeholder="name@example.com"
              maxlength="254"
              autocomplete="email"
              required
            >
          </label>

          <label>
            Password
            <input
              name="password"
              type="password"
              [(ngModel)]="form.password"
              placeholder="Minimum 12 characters"
              minlength="12"
              autocomplete="new-password"
              required
            >
          </label>

          <label>
            Role
            <select name="role" [(ngModel)]="form.role">
              <option value="recruiter">Recruiter</option>
              <option value="admin">Admin</option>
            </select>
          </label>

        </div>

        <p class="muted">
          Create accounts only for authorized staff members.
        </p>

        <button
          type="submit"
          class="primary"
          [disabled]="creating || !isCreateFormValid"
        >
          {{ creating ? 'Creating account...' : 'Create Staff Account' }}
        </button>
      </form>

      <!-- Staff list -->
      <section class="users-section">

        <div class="section-heading">
          <div>
            <h2>Staff Accounts</h2>
            <p>{{ users.length }} accounts loaded</p>
          </div>
        </div>

        <div *ngIf="loading && users.length === 0" class="empty-state">
          Loading staff accounts...
        </div>

        <div *ngIf="!loading && users.length === 0" class="empty-state">
          No staff accounts found.
        </div>

        <article
          class="user-card"
          *ngFor="let u of users; trackBy: trackUser"
        >

          <div class="user-info">
            <strong>{{ u.name }}</strong>
            <p>{{ u.email }}</p>

            <div class="user-meta">
              <span class="role">{{ u.role }}</span>

              <span
                class="status"
                [ngClass]="statusClass(u.status)"
              >
                {{ u.status }}
              </span>
            </div>
          </div>

          <div class="user-actions">

            <button
              type="button"
              (click)="setStatus(u, 'Active')"
              [disabled]="isUpdating(u) || u.status === 'Active'"
            >
              Approve
            </button>

            <button
              type="button"
              (click)="setStatus(u, 'Pending')"
              [disabled]="isUpdating(u) || u.status === 'Pending'"
            >
              Pending
            </button>

            <button
              type="button"
              class="danger"
              (click)="setStatus(u, 'Disabled')"
              [disabled]="isUpdating(u) || u.status === 'Disabled'"
            >
              {{ isUpdating(u) ? 'Updating...' : 'Disable' }}
            </button>

          </div>

        </article>

      </section>

    </section>
  `
})
export class AdminComponent implements OnInit {

  private readonly http = inject(HttpClient);

  users: User[] = [];

  error = '';
  notice = '';

  loading = false;
  creating = false;

  updatingUserId: string | number | null = null;

  form: {
    name: string;
    email: string;
    password: string;
    role: StaffRole;
  } = {
    name: '',
    email: '',
    password: '',
    role: 'recruiter'
  };

  ngOnInit(): void {
    this.load();
  }

  get isCreateFormValid(): boolean {
    return (
      this.form.name.trim().length > 0 &&
      this.form.email.trim().length > 0 &&
      this.form.password.length >= 12 &&
      /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(this.form.email.trim())
    );
  }

  load(): void {
    if (this.loading) {
      return;
    }

    this.loading = true;
    this.error = '';

    this.http.get<User[]>('/api/admin/users')
      .pipe(
        finalize(() => this.loading = false)
      )
      .subscribe({
        next: users => {
          this.users = Array.isArray(users) ? users : [];
        },
        error: err => {
          this.handleError(err, 'Could not load staff accounts.');
        }
      });
  }

  create(): void {
    if (this.creating || !this.isCreateFormValid) {
      return;
    }

    this.error = '';
    this.notice = '';
    this.creating = true;

    const payload = {
      name: this.form.name.trim(),
      email: this.form.email.trim().toLowerCase(),
      password: this.form.password,
      role: this.form.role
    };

    this.http.post('/api/admin/users', payload)
      .pipe(
        finalize(() => this.creating = false)
      )
      .subscribe({
        next: () => {
          this.resetForm();
          this.notice = 'Staff account created successfully.';
          this.load();
        },
        error: err => {
          this.handleError(err, 'Could not create staff account.');
        }
      });
  }

  setStatus(user: User, status: StaffStatus): void {
    if (
      this.updatingUserId !== null ||
      user.status === status
    ) {
      return;
    }

    if (
      status === 'Disabled' &&
      !window.confirm(`Are you sure you want to disable ${user.name}'s account?`)
    ) {
      return;
    }

    this.error = '';
    this.notice = '';
    this.updatingUserId = user.id;

    this.http.patch(
      `/api/admin/users/${encodeURIComponent(String(user.id))}`,
      { status }
    )
      .pipe(
        finalize(() => this.updatingUserId = null)
      )
      .subscribe({
        next: () => {
          this.notice = `${user.name}'s account status updated to ${status}.`;
          this.load();
        },
        error: err => {
          this.handleError(err, 'Staff account status update failed.');
        }
      });
  }

  isUpdating(user: User): boolean {
    return this.updatingUserId === user.id;
  }

  statusClass(status: string): string {
    switch (status?.toLowerCase()) {
      case 'active':
        return 'active';

      case 'pending':
        return 'pending';

      case 'disabled':
        return 'disabled';

      default:
        return 'unknown';
    }
  }

  trackUser(index: number, user: User): string | number {
    return user.id;
  }

  private resetForm(): void {
    this.form = {
      name: '',
      email: '',
      password: '',
      role: 'recruiter'
    };
  }

  private handleError(err: unknown, fallback: string): void {
    if (err instanceof HttpErrorResponse) {
      if (err.status === 401) {
        this.error = 'Your session has expired. Please log in again.';
        return;
      }

      if (err.status === 403) {
        this.error = 'You are not authorized to perform this action.';
        return;
      }

      if (err.status === 409) {
        this.error = 'A staff account with this email already exists.';
        return;
      }

      const detail = err.error?.detail;

      this.error =
        typeof detail === 'string' && detail.trim()
          ? detail
          : fallback;

      return;
    }

    this.error = fallback;
  }
}
