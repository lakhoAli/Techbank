import { CommonModule } from '@angular/common';
import { Component, inject, OnInit } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { finalize } from 'rxjs';

import { AuthService, User } from '../../core/auth.service';

type StaffRole = 'recruiter' | 'admin';
type StaffStatus = 'Active' | 'Pending' | 'Disabled';

@Component({
  selector: 'app-admin',
  standalone: true,
  imports: [CommonModule, FormsModule, RouterLink],
  templateUrl: './admin.component.html',
  styleUrls: ['./admin.component.css']
})
export class AdminComponent implements OnInit {
  private readonly http = inject(HttpClient);
  private readonly auth = inject(AuthService);

  users: User[] = [];

  error = '';
  notice = '';

  loading = false;
  creating = false;
  updatingUserId: string | number | null = null;

  // The create-account screen is opened separately from the directory.
  showCreateForm = false;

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

  get staffUsers(): User[] {
    return this.users.filter(user =>
      user.role === 'admin' || user.role === 'recruiter'
    );
  }

  countStatus(status: StaffStatus): number {
    return this.staffUsers.filter(
      user => user.status?.toLowerCase() === status.toLowerCase()
    ).length;
  }

  load(): void {
    if (this.loading) {
      return;
    }

    this.loading = true;
    this.error = '';

    this.http.get<{ users: User[] }>('/api/admin/users')
      .pipe(finalize(() => this.loading = false))
      .subscribe({
        next: response => {
          this.users = Array.isArray(response?.users)
            ? response.users
            : [];
        },
        error: err => {
          this.handleError(err, 'Could not load staff accounts.');
        }
      });
  }

  openCreateForm(): void {
    this.error = '';
    this.notice = '';
    this.showCreateForm = true;
  }

  closeCreateForm(): void {
    this.showCreateForm = false;
    this.error = '';
    this.resetForm();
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
      .pipe(finalize(() => this.creating = false))
      .subscribe({
        next: () => {
          this.resetForm();
          this.showCreateForm = false;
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
      user.status === status ||
      (user.role === 'admin' && status === 'Disabled')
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
      .pipe(finalize(() => this.updatingUserId = null))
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

  initials(name: string): string {
    return (name || 'U')
      .trim()
      .split(/\s+/)
      .slice(0, 2)
      .map(part => part.charAt(0))
      .join('')
      .toUpperCase();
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

  logout(): void {
    this.auth.logout();
    window.location.href = '/login';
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