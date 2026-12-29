
import { Component, inject } from '@angular/core';
import { Router } from '@angular/router';
import { AuthService } from '../core/auth.service';

@Component({
  standalone: true,
  selector: 'app-portal',
  template: `
    <section class="dashboard">

      <header class="dashboard-header">
        <div>
          <h1>
            {{ isCandidate ? 'Candidate Portal' : 'Recruiter Dashboard' }}
          </h1>
          <p>Welcome back, {{ auth.user()?.name || 'User' }}!</p>
        </div>

        <button class="logout-btn" (click)="logout()">
          Sign out
        </button>
      </header>

      @if (auth.user(); as user) {

        <section class="profile-card">
          <div class="avatar">
            {{ user.name?.charAt(0)?.toUpperCase() || 'U' }}
          </div>

          <div class="profile-info">
            <h2>{{ user.name }}</h2>
            <p>{{ user.email || 'Email not available' }}</p>
            <span class="role-badge">
              {{ user.role }}
            </span>
          </div>
        </section>

        @if (isCandidate) {
          <section class="content">
            <h2>Candidate Overview</h2>
            <div class="cards">
              <article class="card">
                <h3>My Profile</h3>
                <p>Manage your professional information.</p>
                <button (click)="navigate('/profile')">
                  View Profile
                </button>
              </article>

              <article class="card">
                <h3>Find Jobs</h3>
                <p>Explore available job opportunities.</p>
                <button (click)="navigate('/jobs')">
                  Browse Jobs
                </button>
              </article>

              <article class="card">
                <h3>My Applications</h3>
                <p>Track your job applications.</p>
                <button (click)="navigate('/applications')">
                  View Applications
                </button>
              </article>
            </div>
          </section>
        } @else {
          <section class="content">
            <h2>Recruiter Overview</h2>
            <div class="cards">
              <article class="card">
                <h3>Company Profile</h3>
                <p>Manage your company information.</p>
                <button (click)="navigate('/company')">
                  View Company
                </button>
              </article>

              <article class="card">
                <h3>Post Jobs</h3>
                <p>Create and manage job opportunities.</p>
                <button (click)="navigate('/jobs/create')">
                  Create Job
                </button>
              </article>

              <article class="card">
                <h3>Applicants</h3>
                <p>Review and manage job applicants.</p>
                <button (click)="navigate('/applicants')">
                  View Applicants
                </button>
              </article>
            </div>
          </section>
        }

      } @else {
        <p class="loading">Loading user information...</p>
      }

    </section>
  `,

  styles: [`
    .dashboard {
      max-width: 1100px;
      margin: 40px auto;
      padding: 24px;
      font-family: Arial, sans-serif;
    }

    .dashboard-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 30px;
      gap: 16px;
    }

    h1 {
      font-size: 28px;
      color: #1e293b;
      margin-bottom: 8px;
    }

    .dashboard-header p {
      color: #64748b;
    }

    .logout-btn {
      background: #dc2626;
      color: white;
      border: none;
      padding: 11px 20px;
      border-radius: 8px;
      cursor: pointer;
    }

    .profile-card {
      display: flex;
      align-items: center;
      gap: 20px;
      background: #f8fafc;
      border: 1px solid #e2e8f0;
      border-radius: 12px;
      padding: 24px;
      margin-bottom: 35px;
    }

    .avatar {
      width: 60px;
      height: 60px;
      display: grid;
      place-items: center;
      border-radius: 50%;
      background: #2563eb;
      color: white;
      font-size: 25px;
      font-weight: bold;
    }

    .profile-info h2 {
      margin: 0 0 6px;
    }

    .profile-info p {
      color: #64748b;
      margin: 5px 0;
    }

    .role-badge {
      display: inline-block;
      background: #dbeafe;
      color: #1d4ed8;
      padding: 5px 12px;
      border-radius: 20px;
      font-size: 12px;
      text-transform: capitalize;
    }

    .content h2 {
      color: #1e293b;
      margin-bottom: 20px;
    }

    .cards {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 20px;
    }

    .card {
      padding: 24px;
      border: 1px solid #e2e8f0;
      border-radius: 12px;
      background: white;
      box-shadow: 0 3px 12px rgba(0,0,0,0.04);
    }

    .card h3 {
      color: #334155;
    }

    .card p {
      color: #64748b;
      min-height: 40px;
    }

    .card button {
      background: #2563eb;
      color: white;
      border: none;
      padding: 10px 16px;
      border-radius: 7px;
      cursor: pointer;
    }

    button:hover {
      opacity: 0.85;
    }

    .loading {
      text-align: center;
      color: #64748b;
    }

    @media (max-width: 768px) {
      .cards {
        grid-template-columns: 1fr;
      }

      .dashboard-header {
        align-items: flex-start;
      }
    }
  `]
})
export class PortalComponent {

  auth = inject(AuthService);
  private router = inject(Router);

  get isCandidate(): boolean {
    return this.auth.user()?.role === 'candidate';
  }

  navigate(path: string): void {
    void this.router.navigateByUrl(path);
  }

  logout(): void {
    this.auth.logout();
    void this.router.navigateByUrl('/login');
  }
}
