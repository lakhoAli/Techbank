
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
    <header class="top" *ngIf="showGlobalHeader">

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

    <main [class.app-public-host]="isPublicRoute">
      <router-outlet></router-outlet>
    </main>
  `
})
export class AppComponent {

  private router = inject(Router);

  dark = false;
  isPublicRoute = false;
  showGlobalHeader = true;

  constructor() {

    try {
      this.dark =
        localStorage.getItem('techbank_theme') === 'dark';
    } catch {}

    this.applyTheme();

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

    this.updateLayout();
  }

  private updateLayout(): void {

    const url = this.router.url.split('?')[0].split('#')[0];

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

    const isPortalRoute =
      url === '/recruiter' ||
      url.startsWith('/recruiter/') ||
      url === '/candidate' ||
      url.startsWith('/candidate/') ||
      url === '/admin' ||
      url.startsWith('/admin/');

    this.showGlobalHeader =
      !this.isPublicRoute && !isPortalRoute;
  }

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

  private applyTheme(): void {

    if (typeof document !== 'undefined') {
      document.documentElement.classList.toggle(
        'tb-dark',
        this.dark
      );
    }
  }
}
