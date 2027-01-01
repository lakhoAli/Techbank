
import { Component, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { HttpErrorResponse } from '@angular/common/http';

import {
  AuthService,
  RegisterRequest
} from '../core/auth.service';

@Component({
  standalone: true,
  selector: 'app-register',
  imports: [CommonModule, FormsModule, RouterLink],

  template: `
    <section class="auth-card">

      <a routerLink="/" class="auth-home-link">
        <span aria-hidden="true">←</span>
        Back to Home
      </a>

      <span class="eyebrow">TECHBANK GLOBAL</span>

      <h1>Create account</h1>
      <p class="subtitle">Join our recruitment platform</p>

      <form #registerForm="ngForm" (ngSubmit)="submit()">

        <label for="name">Full name</label>
        <input
          id="name"
          name="name"
          type="text"
          [(ngModel)]="form.name"
          required
          minlength="2"
          maxlength="100"
          autocomplete="name"
          placeholder="Enter your full name"
        />

        <label for="email">Email address</label>
        <input
          id="email"
          name="email"
          type="email"
          [(ngModel)]="form.email"
          required
          email
          autocomplete="email"
          placeholder="Enter your email"
        />

        <label for="password">Password</label>
        <input
          id="password"
          name="password"
          type="password"
          [(ngModel)]="form.password"
          required
          minlength="8"
          autocomplete="new-password"
          placeholder="Create a password"
        />

        <label for="role">Account type</label>
        <select
          id="role"
          name="role"
          [(ngModel)]="form.role"
          required
        >
          <option value="candidate">Candidate</option>
          <option value="recruiter">
            Recruiter (requires approval)
          </option>
        </select>

        <p class="error" role="alert" *ngIf="error">
          {{ error }}
        </p>

        <p class="success" role="status" *ngIf="message">
          {{ message }}
        </p>

        <button
          class="primary"
          type="submit"
          [disabled]="busy || registerForm.invalid"
        >
          {{ busy ? 'Creating account...' : 'Create account' }}
        </button>

      </form>

      <p class="login-link">
        Already have an account?
        <a routerLink="/login">Sign in</a>
      </p>

    </section>
  `,

  styles: [`
    .auth-card {
      max-width: 440px;
      margin: 45px auto;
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

    .eyebrow {
      display: block;
      color: #087de5;
      font-size: 10px;
      font-weight: 800;
      letter-spacing: 1.5px;
    }

    h1 {
      color: #20344f;
      margin: 12px 0 6px;
    }

    .subtitle {
      color: #8293a7;
      font-size: 14px;
      margin-bottom: 25px;
    }

    label {
      display: block;
      margin-top: 17px;
      font-size: 13px;
      font-weight: 600;
      color: #344861;
    }

    input, select {
      display: block;
      width: 100%;
      box-sizing: border-box;
      margin-top: 7px;
      padding: 12px;
      border: 1px solid #dbe6f1;
      border-radius: 9px;
      background: white;
      outline: none;
    }

    input:focus, select:focus {
      border-color: #087de5;
    }

    .primary {
      width: 100%;
      margin-top: 22px;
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

    .error, .success {
      font-size: 13px;
      line-height: 1.6;
      margin-top: 14px;
    }

    .error {
      color: #b42b2b;
    }

    .success {
      color: #16834b;
    }

    .login-link {
      margin-top: 24px;
      text-align: center;
      color: #8293a7;
      font-size: 13px;
    }

    a {
      color: #087de5;
      text-decoration: none;
      font-weight: 600;
    }
  `]
})
export class RegisterComponent {

  private auth = inject(AuthService);

  form: RegisterRequest = {
    name: '',
    email: '',
    password: '',
    role: 'candidate'
  };

  busy = false;
  error = '';
  message = '';

  submit(): void {

    if (this.busy) {
      return;
    }

    this.error = '';
    this.message = '';

    const request: RegisterRequest = {
      ...this.form,
      name: this.form.name.trim(),
      email: this.form.email.trim().toLowerCase()
    };

    if (!request.name || !request.email || !request.password) {
      this.error = 'Please complete all required fields.';
      return;
    }

    this.busy = true;

    this.auth.register(request).subscribe({

      next: () => {

        this.busy = false;

        this.message = request.role === 'recruiter'
          ? 'Account created successfully. Wait for administrator approval before signing in.'
          : 'Account created successfully. You can now sign in.';

        this.form = {
          name: '',
          email: '',
          password: '',
          role: 'candidate'
        };
      },

      error: (e: HttpErrorResponse) => {

        this.busy = false;
        this.error = this.getErrorMessage(e);
      }
    });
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

    if (error.status === 0) {
      return 'Unable to connect to the backend. Please try again.';
    }

    if (error.status === 409) {
      return 'An account with this email already exists.';
    }

    return 'Registration failed. Please check your information and try again.';
  }
}
