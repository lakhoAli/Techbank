
import { CommonModule } from '@angular/common';
import { Component, inject } from '@angular/core';
import { AuthService } from '../../core/auth.service';

import { CareerInsightsComponent } from '../insights/career-insights.component';
import { InterviewChatComponent } from '../interview-chat/interview-chat.component';
import { CareerToolsComponent } from '../career-tools/career-tools.component';
import { ExperienceComponent } from '../experience/experience.component';

type CandidateTab =
  | 'dashboard'
  | 'insights'
  | 'interview'
  | 'searches'
  | 'gaps'
  | 'backup'
  | 'offers'
  | 'notifications'
  | 'pricing';

@Component({
  selector: 'app-candidate',
  standalone: true,
  imports: [
    CommonModule,
    CareerInsightsComponent,
    InterviewChatComponent,
    CareerToolsComponent,
    ExperienceComponent
  ],
  template: `
    <section class="candidate-layout">

      <aside class="sidebar">
        <h2>Career Portal</h2>

        <div class="user-info">
          <div class="avatar">
            {{ auth.user()?.name?.charAt(0)?.toUpperCase() || 'U' }}
          </div>

          <strong>{{ auth.user()?.name || 'Candidate' }}</strong>
          <small>Candidate</small>
        </div>

        <nav>
          <button
            *ngFor="let item of navigation"
            type="button"
            [class.active]="tab === item.id"
            (click)="selectTab(item.id)">
            {{ item.label }}
          </button>
        </nav>

        <button class="logout-btn" (click)="logout()">
          Sign out
        </button>
      </aside>

      <main class="main-content">

        <ng-container [ngSwitch]="tab">

          <section *ngSwitchCase="'dashboard'">
            <h1>Welcome, {{ auth.user()?.name || 'Candidate' }}!</h1>
            <p>Your career development dashboard.</p>

            <div class="dashboard-cards">
              <article>
                <h3>Career Insights</h3>
                <p>Understand your career opportunities.</p>
                <button (click)="selectTab('insights')">Explore</button>
              </article>

              <article>
                <h3>Interview Practice</h3>
                <p>Prepare for upcoming interviews.</p>
                <button (click)="selectTab('interview')">Practice</button>
              </article>

              <article>
                <h3>Saved Searches</h3>
                <p>Manage your job search criteria.</p>
                <button (click)="selectTab('searches')">View Searches</button>
              </article>
            </div>
          </section>

          <app-career-insights
            *ngSwitchCase="'insights'"
            [jobId]="selectedJob"
            (selectJobs)="selectTab('dashboard')">
          </app-career-insights>

          <app-interview-chat
            *ngSwitchCase="'interview'"
            [jobId]="selectedJob">
          </app-interview-chat>

          <app-career-tools
            *ngSwitchCase="'searches'"
            section="searches">
          </app-career-tools>

          <app-career-tools
            *ngSwitchCase="'gaps'"
            section="gaps">
          </app-career-tools>

          <app-career-tools
            *ngSwitchCase="'backup'"
            section="backup">
          </app-career-tools>

          <app-experience
            *ngSwitchCase="'offers'"
            section="offers">
          </app-experience>

          <app-experience
            *ngSwitchCase="'notifications'"
            section="notifications">
          </app-experience>

          <app-experience
            *ngSwitchCase="'pricing'"
            section="pricing">
          </app-experience>

        </ng-container>

      </main>
    </section>
  `,
  styles: [`
    :host { display: block; }

    .candidate-layout {
      display: flex;
      min-height: 100vh;
      background: #f8fafc;
      font-family: Arial, sans-serif;
    }

    .sidebar {
      width: 250px;
      flex-shrink: 0;
      padding: 24px 16px;
      background: #172554;
      color: white;
      display: flex;
      flex-direction: column;
    }

    .sidebar h2 { margin: 0 0 30px; }

    .user-info {
      display: flex;
      flex-direction: column;
      gap: 8px;
      margin-bottom: 28px;
    }

    .user-info small { color: #bfdbfe; }

    .avatar {
      width: 45px;
      height: 45px;
      display: grid;
      place-items: center;
      border-radius: 50%;
      background: #2563eb;
      font-size: 20px;
    }

    nav {
      display: flex;
      flex-direction: column;
      gap: 8px;
    }

    nav button {
      text-align: left;
      padding: 12px;
      border: 0;
      border-radius: 7px;
      background: transparent;
      color: white;
      cursor: pointer;
    }

    nav button.active,
    nav button:hover {
      background: #2563eb;
    }

    .logout-btn {
      margin-top: auto;
      padding: 12px;
      background: #dc2626;
      color: white;
      border: 0;
      border-radius: 7px;
      cursor: pointer;
    }

    .main-content {
      flex: 1;
      min-width: 0;
      padding: 32px;
    }

    .dashboard-cards {
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 20px;
      margin-top: 30px;
    }

    .dashboard-cards article {
      padding: 22px;
      background: white;
      border: 1px solid #e2e8f0;
      border-radius: 12px;
    }

    .dashboard-cards button {
      padding: 10px 16px;
      border: 0;
      border-radius: 7px;
      color: white;
      background: #2563eb;
      cursor: pointer;
    }

    @media (max-width: 800px) {
      .candidate-layout { flex-direction: column; }
      .sidebar { width: auto; }
      .dashboard-cards { grid-template-columns: 1fr; }
      .main-content { padding: 20px; }
    }
  `]
})
export class CandidateComponent {

  auth = inject(AuthService);

  tab: CandidateTab = 'dashboard';
  selectedJob: string | null = null;

  navigation: { id: CandidateTab; label: string }[] = [
    { id: 'dashboard', label: 'Dashboard' },
    { id: 'insights', label: 'Career Insights' },
    { id: 'interview', label: 'Interview Practice' },
    { id: 'searches', label: 'Saved Searches' },
    { id: 'gaps', label: 'Skill Gaps' },
    { id: 'backup', label: 'Career Backup' },
    { id: 'offers', label: 'Offers' },
    { id: 'notifications', label: 'Notifications' },
    { id: 'pricing', label: 'Pricing' }
  ];

  selectTab(tab: CandidateTab): void {
    this.tab = tab;
  }

  logout(): void {
    this.auth.logout();
    window.location.href = '/login';
  }
}
