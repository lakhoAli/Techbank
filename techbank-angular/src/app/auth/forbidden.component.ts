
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

        <!-- ERROR ICON -->
        <div class="forbidden-icon" aria-hidden="true">
          <span>403</span>
        </div>

        <!-- BRAND -->
        <span class="eyebrow">
          TECHBANK GLOBAL
        </span>

        <!-- HEADING -->
        <h1>Access Denied</h1>

        <p class="description">
          Your account does not have permission to access this page.
          Please contact your administrator if you believe this
          is a mistake.
        </p>

        <!-- ACTIONS -->
        <div class="actions">

          <a
            routerLink="/login"
            class="primary-btn"
          >
            Sign in with another account
          </a>

          <a
            routerLink="/"
            class="secondary-link"
          >
            <span aria-hidden="true">←</span>
            Back to Home
          </a>

        </div>

        <!-- ERROR DETAILS -->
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
      box-sizing: border-box;
      padding: 24px;
      background: #f4f8fc;
      color: #20344f;
    }

    .auth-card {
      width: 100%;
      max-width: 460px;
      padding: 40px;
      box-sizing: border-box;
      text-align: center;
      background: #fff;
      border: 1px solid #e2eaf3;
      border-radius: 20px;
      box-shadow: 0 12px 35px rgba(32, 52, 79, 0.06);
    }

    /* FORBIDDEN ICON */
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

    /* BRAND */
    .eyebrow {
      display: inline-block;
      font-size: 10px;
      font-weight: 800;
      letter-spacing: 1.5px;
      color: #7890a9;
    }

    /* HEADING */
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

    /* ACTIONS */
    .actions {
      display: flex;
      flex-direction: column;
      align-items: stretch;
      gap: 18px;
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
      transition: background 0.2s ease;
    }

    .primary-btn:hover {
      background: #0668c0;
    }

    .secondary-link {
      display: inline-flex;
      justify-content: center;
      align-items: center;
      gap: 8px;
      color: #2069ae;
      text-decoration: none;
      font-size: 13px;
      font-weight: 600;
      transition: color 0.2s ease;
    }

    .secondary-link:hover {
      color: #087de5;
      text-decoration: underline;
    }

    /* FOOTER */
    .footer-note {
      margin-top: 30px;
      padding-top: 18px;
      border-top: 1px solid #e8eef6;
      color: #9aa9b9;
      font-size: 11px;
    }

    /* RESPONSIVE */
    @media (max-width: 480px) {
      .auth-page {
        padding: 16px;
      }

      .auth-card {
        padding: 28px 20px;
      }

      .forbidden-icon {
        width: 76px;
        height: 76px;
      }

      h1 {
        font-size: 24px;
      }
    }
  `]
})
export class ForbiddenComponent {}
