import { Component, signal } from '@angular/core';
import {
  RouterLink,
  RouterLinkActive
} from '@angular/router';

@Component({
  selector: 'tb-public-header',
  standalone: true,
  imports: [
    RouterLink,
    RouterLinkActive
  ],
  template: `
    <header class="p8-header">

      <div class="p8-header-container">

        <!-- BRAND -->
        <a
          routerLink="/"
          class="p8-header-brand"
          aria-label="TechBank Global Home"
          (click)="close()"
        >

          <div class="p8-header-logo">

            <img
              src="assets/images/TechBankGlobal.png"
              alt="TechBank Global company logo"
            >

          </div>

          <div class="p8-header-brand-copy">

            <span class="p8-header-brand-name">
              TechBank <strong>Global</strong>
            </span>

            <small>
              PAKISTAN TALENT TO THE WORLD
            </small>

          </div>

        </a>

        <!-- MOBILE MENU BUTTON -->
        <button
          class="p8-header-menu-toggle"
          type="button"
          [attr.aria-expanded]="open()"
          aria-controls="p8-public-navigation"
          [attr.aria-label]="
            open()
              ? 'Close navigation'
              : 'Open navigation'
          "
          (click)="toggle()"
        >

          @if (open()) {

            <svg
              viewBox="0 0 24 24"
              aria-hidden="true"
            >
              <path d="M18 6L6 18M6 6l12 12"/>
            </svg>

          } @else {

            <svg
              viewBox="0 0 24 24"
              aria-hidden="true"
            >
              <path d="M4 7H20M4 12H20M4 17H20"/>
            </svg>

          }

        </button>

        <!-- NAVIGATION -->
        <nav
          id="p8-public-navigation"
          class="p8-header-navigation"
          [class.p8-header-expanded]="open()"
          aria-label="Main navigation"
        >

          <div class="p8-header-nav-links">

            <a
              routerLink="/"
              [routerLinkActiveOptions]="{ exact: true }"
              routerLinkActive="p8-header-active"
              (click)="close()"
            >
              Home
            </a>

            <a
              routerLink="/jobs"
              routerLinkActive="p8-header-active"
              (click)="close()"
            >
              Find Jobs
            </a>

            <a
              routerLink="/hire-talent"
              routerLinkActive="p8-header-active"
              (click)="close()"
            >
              Hire Talent
            </a>

            <a
              routerLink="/staffing-solutions"
              routerLinkActive="p8-header-active"
              (click)="close()"
            >
              Staffing
            </a>

            <a
              routerLink="/ai-career"
              routerLinkActive="p8-header-active"
              (click)="close()"
            >
              AI Career
            </a>

            <a
              routerLink="/verified-talent"
              routerLinkActive="p8-header-active"
              (click)="close()"
            >
              Verified Talent
            </a>

            <a
              routerLink="/about"
              routerLinkActive="p8-header-active"
              (click)="close()"
            >
              About
            </a>

            <a
              routerLink="/contact"
              routerLinkActive="p8-header-active"
              (click)="close()"
            >
              Contact
            </a>

          </div>

          <!-- ACCOUNT ACTIONS -->
          <div class="p8-header-actions">

            <a
              routerLink="/login"
              class="p8-header-login"
              (click)="close()"
            >
              Log In
            </a>

            <a
              routerLink="/register"
              class="p8-header-get-started"
              (click)="close()"
            >
              Get Started
              <span aria-hidden="true">→</span>
            </a>

          </div>

        </nav>

      </div>

    </header>
  `,
  styleUrls: ['./public-header.component.css']
})
export class PublicHeaderComponent {

  readonly open = signal(false);

  toggle(): void {
    this.open.update(value => !value);
  }

  close(): void {
    this.open.set(false);
  }

}