
import { Component } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterLink } from '@angular/router';

@Component({
  standalone: true,
  selector: 'app-forbidden',
  imports: [CommonModule, RouterLink],
  template: `
    <section class="auth-page">

      <div class="auth-card">

        <div class="forbidden-icon" aria-hidden="true">
          <span>403</span>
        </div>

        <span class="eyebrow">
          TECHBANK GLOBAL
        </span>

        <h1>Access Denied</h1>

        <p class="description">
          Your account does not have permission to access this page.
          Please contact your administrator if you believe this
          is a mistake.
        </p>

        <div class="actions">

          <a routerLink="/login" class="primary-btn">
            Sign in with another account
          </a>

          <a routerLink="/" class="secondary-link">
            Return to Home
          </a>

        </div>

        <p class="footer-note">
          Error Code: 403 · Forbidden
        </p>

      </div>

    </section>
  `,
  styles: [`
    .auth-page {
      min-height: 100vh;
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 24px;
      background: #f4f8fc;
      color: #20344f;
    }

    .auth-card {
      width: 100%;
      max-width: 460px;
      padding: 40px;
      text-align: center;
      background: #fff;
      border: 1px solid #e2eaf3;
      border-radius: 20px;
      box-shadow: 0 12px 35px rgba(32, 52, 79, 0.06);
    }

    .forbidden-icon {
      width: 90px;
      height: 90px;
      display: flex;
      align-items: center;
      justify-content: center;
      margin: 0 auto 24px;
      border-radius: 50%;
      background: #fff0ef;
      color: #dc3636;
    }

    .forbidden-icon span {
      font-size: 25px;
      font-weight: 800;
    }

    .eyebrow {
      font-size: 10px;
      font-weight: 800;
      letter-spacing: 1.5px;
      color: #7890a9;
    }

    h1 {
      margin: 12px 0;
      font-size: 28px;
      color: #20344f;
    }

    .description {
      color: #8293a7;
      font-size: 14px;
      line-height: 1.8;
      margin-bottom: 28px;
    }

    .actions {
      display: flex;
      flex-direction: column;
      gap: 16px;
    }

    .primary-btn {
      display: block;
      padding: 13px 18px;
      border-radius: 10px;
      background: #087de5;
      color: #fff;
      text-decoration: none;
      font-size: 14px;
      font-weight: 600;
    }

    .primary-btn:hover {
      background: #0668c0;
    }

    .secondary-link {
      color: #2069ae;
      text-decoration: none;
      font-size: 13px;
    }

    .footer-note {
      margin-top: 30px;
      padding-top: 18px;
      border-top: 1px solid #e8eef6;
      color: #9aa9b9;
      font-size: 11px;
    }

    @media (max-width: 480px) {
      .auth-card {
        padding: 28px 20px;
      }

      h1 {
        font-size: 24px;
      }
    }
  `]
})
export class ForbiddenComponent {}
