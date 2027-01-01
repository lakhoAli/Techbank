
import { Component, inject } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import {  NgIf } from '@angular/common';
import { HttpErrorResponse } from '@angular/common/http';
import { AuthService } from '../core/auth.service';

@Component({
  standalone: true,
  selector: 'app-login',
  imports: [FormsModule, RouterLink, NgIf],
  template: `
    <section class="auth-card">

      <a routerLink="/" class="auth-home-link">
        <span aria-hidden="true">←</span>
        Back to Home
      </a>

      <h1>Welcome back</h1>
      <p>Sign in to TechBank Global</p>

      <form (ngSubmit)="submit()" #loginForm="ngForm">

        <label for="email">Email</label>
        <input
          id="email"
          type="email"
          name="email"
          [(ngModel)]="email"
          required
          email
          autocomplete="username"
          placeholder="Enter your email"
        />

        <label for="password">Password</label>
        <input
          id="password"
          type="password"
          name="password"
          [(ngModel)]="password"
          required
          autocomplete="current-password"
          placeholder="Enter your password"
        />

        <p class="error" role="alert" *ngIf="error">
          {{ error }}
        </p>

        <button
          class="primary"
          type="submit"
          [disabled]="busy || loginForm.invalid"
        >
          {{ busy ? 'Signing in...' : 'Sign in' }}
        </button>

      </form>

      <p>
        New here?
        <a routerLink="/register">Create account</a>
      </p>

    </section>
  `,
  styles: [`
    .auth-card {
      max-width: 420px;
      margin: 70px auto;
      padding: 35px;
      background: #fff;
      border: 1px solid #e2eaf3;
      border-radius: 18px;
      box-shadow: 0 12px 35px rgba(25, 55, 90, .08);
    }

    .auth-home-link {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      color: #087de5;
      text-decoration: none;
      font-size: 14px;
      font-weight: 600;
      margin-bottom: 24px;
      transition: color .2s ease;
    }

    .auth-home-link:hover {
      color: #075bb0;
      text-decoration: underline;
    }

    h1 {
      color: #20344f;
      margin-bottom: 8px;
    }

    .auth-card > p {
      color: #8293a7;
      font-size: 14px;
    }

    label {
      display: block;
      margin-top: 18px;
      font-size: 13px;
      font-weight: 600;
      color: #344861;
    }

    input {
      display: block;
      width: 100%;
      box-sizing: border-box;
      margin-top: 7px;
      padding: 12px;
      border: 1px solid #dbe6f1;
      border-radius: 9px;
      outline: none;
    }

    input:focus {
      border-color: #087de5;
    }

    .primary {
      width: 100%;
      margin-top: 20px;
      padding: 13px;
      border: none;
      border-radius: 9px;
      background: #087de5;
      color: white;
      font-weight: 700;
      cursor: pointer;
    }

    .primary:disabled {
      opacity: .6;
      cursor: not-allowed;
    }

    .error {
      color: #b42b2b !important;
      font-size: 13px;
    }

    a {
      color: #087de5;
      text-decoration: none;
    }
  `]
})
export class LoginComponent {

  private auth = inject(AuthService);
  private router = inject(Router);

  email = '';
  password = '';

  busy = false;
  error = '';

  submit(): void {

    if (this.busy || !this.email.trim() || !this.password) {
      return;
    }

    this.busy = true;
    this.error = '';

    this.auth.login(this.email.trim(), this.password)
      .subscribe({

        next: ({ user }) => {

          this.busy = false;

          const status = user.status?.toLowerCase();

          if (status !== 'active') {

            this.auth.logout();

            this.error = status === 'pending'
              ? 'Your account is awaiting administrator approval.'
              : 'This account is not active. Please contact your administrator.';

            return;
          }

          this.redirectByRole(user.role);
        },

        error: (e: HttpErrorResponse) => {

          this.busy = false;
          this.error = this.getErrorMessage(e);
        }
      });
  }

  private redirectByRole(role: string): void {
    const normalizedRole = (role || '').trim().toLowerCase();

    console.log('Redirecting user with role:', normalizedRole);

    switch (normalizedRole) {
      case 'candidate':
        void this.router.navigateByUrl('/candidate');
        break;

      case 'recruiter':
        void this.router.navigateByUrl('/recruiter');
        break;

      case 'admin':
        void this.router.navigateByUrl('/admin');
        break;

      default:
        this.auth.logout();
        this.error = `Unrecognized account role: ${normalizedRole || 'empty'}. Please contact your administrator.`;
        break;
    }
  }

  private getErrorMessage(error: HttpErrorResponse): string {

    const detail = error.error?.detail;

    if (typeof detail === 'string') {
      return detail;
    }

    if (Array.isArray(detail)) {
      return detail
        .map(item => item.msg || 'Invalid input')
        .join(', ');
    }

    if (typeof error.error?.message === 'string') {
      return error.error.message;
    }

    if (error.status === 0) {
      return 'Unable to connect to the backend. Please try again.';
    }

    if (error.status === 401) {
      return 'Invalid email or password.';
    }

    if (error.status === 403) {
      return 'Your account does not have permission to sign in.';
    }

    return 'Sign-in failed. Please try again.';
  }
}
