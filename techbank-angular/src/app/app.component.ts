import { Component, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import {
  Router,
  RouterOutlet,
  NavigationEnd
} from '@angular/router';

import { filter } from 'rxjs/operators';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [
    RouterOutlet,
    CommonModule
  ],
  template: `

    <!-- ==========================================
         AUTHENTICATED APPLICATION HEADER
         ========================================== -->

    <header class="top" *ngIf="!isPublicRoute">

      <div class="logo">
        ◩ TechBank <span>Global</span>
      </div>

      <span>
        Pakistan Talent to the World
      </span>

      <button
        type="button"
        class="theme-toggle"
        (click)="toggleTheme()"
        [attr.aria-label]="dark
          ? 'Switch to light mode'
          : 'Switch to dark mode'">

        {{ dark ? '☀ Light' : '☾ Dark' }}

      </button>

    </header>

    <!-- ==========================================
         APPLICATION CONTENT
         ========================================== -->

    <main [class.app-public-host]="isPublicRoute">

      <router-outlet></router-outlet>

    </main>

  `
})
export class AppComponent {

  private router = inject(Router);

  dark = false;

  isPublicRoute = false;

  constructor() {

    // Restore existing theme preference
    try {
      this.dark =
        localStorage.getItem('techbank_theme') === 'dark';
    } catch {}

    this.applyTheme();

    // Detect public routes after navigation
    this.router.events
      .pipe(
        filter(
          (event): event is NavigationEnd =>
            event instanceof NavigationEnd
        )
      )
      .subscribe(() => {
        this.updateLayout();
      });

    // Handle initial route state
    this.updateLayout();
  }

  /**
   * Determine whether the current route belongs
   * to the public website.
   */
  private updateLayout(): void {

    let route = this.router.routerState.snapshot.root;

    this.isPublicRoute = false;

    while (route) {

      if (route.data?.['publicLayout'] === true) {
        this.isPublicRoute = true;
        break;
      }

      if (!route.firstChild) {
        break;
      }

      route = route.firstChild;
    }
  }

  /**
   * Toggle light/dark mode.
   */
  toggleTheme(): void {

    this.dark = !this.dark;

    this.applyTheme();

    try {
      localStorage.setItem(
        'techbank_theme',
        this.dark ? 'dark' : 'light'
      );
    } catch {}
  }

  /**
   * Apply theme to the document.
   */
  private applyTheme(): void {

    if (typeof document !== 'undefined') {

      document.documentElement.classList.toggle(
        'tb-dark',
        this.dark
      );

    }
  }

}