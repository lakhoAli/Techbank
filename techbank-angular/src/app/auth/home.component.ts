
import {
  Component,
  inject,
  OnInit
} from '@angular/core';

import { Router } from '@angular/router';
import { finalize, take } from 'rxjs/operators';

import { AuthService } from '../core/auth.service';

@Component({
  standalone: true,
  selector: 'app-home',
  template: `
    <section class="home-loading">
      <div class="loader"></div>
      <p>Opening your workspace...</p>
    </section>
  `,
  styles: [`
    .home-loading {
      min-height: 100vh;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      background: #f4f8fc;
      color: #64748b;
      font-size: 14px;
    }

    .loader {
      width: 35px;
      height: 35px;
      border: 3px solid #dbeafe;
      border-top-color: #087de5;
      border-radius: 50%;
      animation: spin 0.8s linear infinite;
    }

    @keyframes spin {
      to {
        transform: rotate(360deg);
      }
    }
  `]
})
export class HomeComponent implements OnInit {

  private auth = inject(AuthService);
  private router = inject(Router);

  private navigating = false;

  ngOnInit(): void {
    this.initializeWorkspace();
  }

  private initializeWorkspace(): void {

    // Existing authenticated user
    if (this.auth.user()) {
      this.redirectUser();
      return;
    }

    // Restore authentication from existing session
    this.auth.restore()
      .pipe(
        take(1)
      )
      .subscribe({
        next: () => {
          this.redirectUser();
        },

        error: () => {
          this.navigate('/login');
        }
      });
  }

  private redirectUser(): void {

    if (this.navigating) {
      return;
    }

    const user = this.auth.user();

    // Not authenticated
    if (!user) {
      this.navigate('/login');
      return;
    }

    // Inactive account
    if (user.status?.toLowerCase() !== 'active') {
      this.navigate('/forbidden');
      return;
    }

    const role = user.role?.toLowerCase();

    // Role-based workspace routing
    switch (role) {

      case 'candidate':
        this.navigate('/candidate');
        break;

      case 'recruiter':
        this.navigate('/recruiter');
        break;

      case 'admin':
        this.navigate('/admin');
        break;

      default:
        this.navigate('/forbidden');
        break;
    }
  }

  private navigate(url: string): void {

    if (this.navigating) {
      return;
    }

    this.navigating = true;

    void this.router.navigateByUrl(url)
      .then(success => {
        if (!success) {
          this.navigating = false;
        }
      })
      .catch(() => {
        this.navigating = false;
      });
  }
}
