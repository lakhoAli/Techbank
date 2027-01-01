
import {
  Component,
  ElementRef,
  HostListener,
  inject,
  signal
} from '@angular/core';

import { RouterLink } from '@angular/router';

@Component({
  selector: 'tb-public-header',
  standalone: true,
  imports: [RouterLink],

  template: `
    <header class="p8-header">

      <div class="p8-header-container" #headerContainer>

        <!-- BRAND -->
        <a
          routerLink="/"
          class="p8-header-brand"
          aria-label="TechBank Global Home"
          (click)="close()"
        >

          <span class="p8-header-logo">
            <img
              src="assets/images/TechBankGlobal.png"
              alt=""
            >
          </span>

          <span class="p8-header-brand-copy">

            <span class="p8-header-brand-name">
              TechBank <strong>Global</strong>
            </span>

            <small>PAKISTAN TALENT TO THE WORLD</small>

          </span>

        </a>

        <!-- MOBILE MENU BUTTON -->
        <button
          class="p8-header-menu-toggle"
          type="button"
          [attr.aria-expanded]="open()"
          aria-controls="p8-public-navigation"
          [attr.aria-label]="
            open() ? 'Close navigation' : 'Open navigation'
          "
          (click)="toggle()"
        >

          @if (open()) {

            <svg viewBox="0 0 24 24" aria-hidden="true">
              <path d="M18 6L6 18M6 6l12 12"/>
            </svg>

          } @else {

            <svg viewBox="0 0 24 24" aria-hidden="true">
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
              fragment="home"
              (click)="close()"
            >
              Home
            </a>

            <a
              routerLink="/"
              fragment="about"
              (click)="close()"
            >
              About
            </a>

            <a
              routerLink="/"
              fragment="services"
              (click)="close()"
            >
              Services
            </a>
  <a
    routerLink="/jobs"
  >
    Explore Jobs
  </a>

            <a
              routerLink="/"
              fragment="contact"
              (click)="close()"
            >
              Contact
            </a>

          </div>

          <!-- HEADER ACTION -->
          <div class="p8-header-actions">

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

  private readonly elementRef = inject(ElementRef);

  readonly open = signal(false);

  toggle(): void {
    this.open.update(value => !value);
  }

  close(): void {
    this.open.set(false);
  }

  // Close menu using Escape key
  @HostListener('document:keydown.escape')
  onEscape(): void {
    this.close();
  }

  // Close menu when clicking outside header
  @HostListener('document:click', ['$event'])
  onDocumentClick(event: MouseEvent): void {

    if (!this.open()) {
      return;
    }

    const target = event.target;

    if (
      target instanceof Node &&
      !this.elementRef.nativeElement.contains(target)
    ) {
      this.close();
    }
  }

}
