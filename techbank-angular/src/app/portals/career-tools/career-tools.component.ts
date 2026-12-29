
import { CommonModule } from '@angular/common';
import { Component, EventEmitter, Input, Output } from '@angular/core';
import { FormsModule } from '@angular/forms';

@Component({
  selector: 'app-career-tools',
  standalone: true,
  imports: [CommonModule, FormsModule],
  template: `
    <section class="career-tools-page">

      <ng-container [ngSwitch]="section">

        <div *ngSwitchCase="'searches'" class="tool-section">
          <h2>Saved Job Searches</h2>
          <p>Run a job search using your saved search criteria.</p>

          <form (ngSubmit)="runSearch()">
            <label for="savedSearch">Search keywords</label>

            <div class="search-row">
              <input
                id="savedSearch"
                type="text"
                name="savedSearch"
                [(ngModel)]="searchText"
                placeholder="Example: Java Developer" />

              <button type="submit" [disabled]="!searchText.trim()">
                Run Search
              </button>
            </div>
          </form>
        </div>

        <div *ngSwitchCase="'gaps'" class="tool-section">
          <h2>Career Skill Gaps</h2>
          <p>
            Identify skills you may need to improve for your target roles.
          </p>

          <div class="tool-placeholder">
            <h3>Skill Gap Analysis</h3>
            <p>
              Skill gap analysis will be available when the career analysis
              functionality is connected to the backend.
            </p>
          </div>
        </div>

        <div *ngSwitchCase="'backup'" class="tool-section">
          <h2>Career Backup</h2>
          <p>Keep a backup of your important career information.</p>

          <div class="tool-placeholder">
            <h3>Career Data Backup</h3>
            <p>
              Backup and restore functionality can be connected here when
              the corresponding backend endpoints are available.
            </p>
          </div>
        </div>

        <div *ngSwitchDefault class="tool-section">
          <h2>Career Tools</h2>
          <p>Select a career tool from the portal navigation.</p>
        </div>

      </ng-container>
    </section>
  `,
  styles: [`
    :host { display: block; }
    .career-tools-page { padding: 24px; }
    .tool-section h2 { margin-top: 0; }
    .tool-section > p { color: #64748b; }
    .search-row {
      display: flex;
      gap: 10px;
      margin-top: 10px;
    }
    .search-row input {
      flex: 1;
      min-width: 0;
      padding: 12px;
      border: 1px solid #cbd5e1;
      border-radius: 8px;
    }
    .search-row button {
      padding: 10px 18px;
      border: 0;
      border-radius: 8px;
      background: #2563eb;
      color: white;
      cursor: pointer;
    }
    .search-row button:disabled {
      opacity: .5;
      cursor: not-allowed;
    }
    .tool-placeholder {
      margin-top: 20px;
      padding: 20px;
      border: 1px solid #e2e8f0;
      border-radius: 12px;
      background: #f8fafc;
    }
    @media (max-width: 600px) {
      .search-row { flex-direction: column; }
    }
  `]
})
export class CareerToolsComponent {
  @Input() section = '';

  @Output() searchRequested = new EventEmitter<string>();

  searchText = '';

  runSearch(): void {
    const query = this.searchText.trim();

    if (!query) {
      return;
    }

    this.searchRequested.emit(query);
  }
}
