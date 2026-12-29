
import { CommonModule } from '@angular/common';
import { Component, Input } from '@angular/core';

@Component({
  selector: 'app-experience',
  standalone: true,
  imports: [CommonModule],
  template: `
    <section class="experience-page">

      <ng-container [ngSwitch]="section">

        <div *ngSwitchCase="'offers'" class="experience-section">
          <h2>Career Offers</h2>
          <p>View and manage your career opportunities.</p>

          <div class="experience-card">
            <h3>Your Offers</h3>
            <p>
              Your offers will appear here when offer-management data
              is available.
            </p>
          </div>
        </div>

        <div *ngSwitchCase="'notifications'" class="experience-section">
          <h2>Notifications</h2>
          <p>Stay informed about updates to your career activity.</p>

          <div class="experience-card">
            <h3>Your Notifications</h3>
            <p>You don't have any notifications to display yet.</p>
          </div>
        </div>

        <div *ngSwitchCase="'pricing'" class="experience-section">
          <h2>Plans and Pricing</h2>
          <p>Explore available career portal plans.</p>

          <div class="experience-card">
            <h3>Plan Information</h3>
            <p>
              Plan details and subscription options can be displayed here
              once the pricing requirements are finalized.
            </p>
          </div>
        </div>

        <div *ngSwitchDefault class="experience-section">
          <h2>Experience</h2>
          <p>Select an option from the portal navigation.</p>
        </div>

      </ng-container>
    </section>
  `,
  styles: [`
    :host { display: block; }
    .experience-page { padding: 24px; }
    .experience-section h2 { margin-top: 0; }
    .experience-section > p { color: #64748b; }
    .experience-card {
      margin-top: 20px;
      padding: 20px;
      border: 1px solid #e2e8f0;
      border-radius: 12px;
      background: #fff;
    }
    .experience-card h3 { margin-top: 0; }
    .experience-card p { color: #64748b; }
  `]
})
export class ExperienceComponent {
  @Input() section = '';
}
