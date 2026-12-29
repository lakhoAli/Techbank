
import { Component, inject, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { finalize } from 'rxjs';
import {
  MarketplaceService,
  TalentProfile,
  Shortlist
} from './marketplace.service';

@Component({
  selector: 'app-global-talent-marketplace',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './marketplace.component.html',
  styleUrls: ['./marketplace.component.css']
})
export class MarketplaceComponent implements OnInit {
  private readonly api = inject(MarketplaceService);

  query = '';
  skill = '';
  minExperience = 0;

  items: TalentProfile[] = [];
  shortlisted: Shortlist[] = [];
  selected: TalentProfile | null = null;

  total = 0;
  offset = 0;
  readonly pageSize = 12;

  loading = false;
  shortlistLoading = false;

  error = '';
  shortlistError = '';
  message = '';

  private searchRequestId = 0;
  private shortlistRequestId = 0;

  private readonly busyTalentIds = new Set<string>();

  ngOnInit(): void {
    this.search();
    this.loadShortlists();
  }

  get currentPageStart(): number {
    return this.total === 0 ? 0 : this.offset + 1;
  }

  get currentPageEnd(): number {
    return Math.min(this.offset + this.items.length, this.total);
  }

  get hasPreviousPage(): boolean {
    return this.offset > 0;
  }

  get hasNextPage(): boolean {
    return this.offset + this.items.length < this.total;
  }

  private handleError(err: any): string {
    if (err?.status === 403) {
      return 'Your employer account is not verified or you do not have permission.';
    }

    if (err?.status === 401) {
      return 'Your session has expired. Please sign in again.';
    }

    if (err?.status === 503) {
      return 'Backend authentication is not configured.';
    }

    if (typeof err?.error?.detail === 'string') {
      return err.error.detail;
    }

    return 'Request failed. Please retry.';
  }

  search(reset = true): void {
    const experience = Number(this.minExperience);

    if (!Number.isFinite(experience) || experience < 0 || experience > 60) {
      this.error = 'Minimum experience must be between 0 and 60 years.';
      return;
    }

    if (reset) {
      this.offset = 0;
    }

    const requestId = ++this.searchRequestId;

    this.error = '';
    this.message = '';
    this.loading = true;

    this.api.search({
      q: this.query.trim(),
      skill: this.skill.trim(),
      min_experience: experience,
      limit: this.pageSize,
      offset: this.offset
    })
    .pipe(
      finalize(() => {
        if (requestId === this.searchRequestId) {
          this.loading = false;
        }
      })
    )
    .subscribe({
      next: response => {
        if (requestId !== this.searchRequestId) {
          return;
        }

        this.items = response.items ?? [];
        this.total = response.total ?? 0;

        if (this.selected) {
          const updated = this.items.find(
            item => item.talent_id === this.selected?.talent_id
          );

          if (updated) {
            this.selected = updated;
          }
        }
      },
      error: err => {
        if (requestId !== this.searchRequestId) {
          return;
        }

        this.items = [];
        this.total = 0;
        this.error = this.handleError(err);
      }
    });
  }

  page(step: number): void {
    if (this.loading || !Number.isInteger(step)) {
      return;
    }

    const nextOffset = this.offset + step * this.pageSize;

    if (nextOffset < 0 || nextOffset >= this.total && step > 0) {
      return;
    }

    this.offset = Math.max(0, nextOffset);
    this.search(false);
  }

  select(item: TalentProfile): void {
    this.selected = item;
  }

  closeProfile(): void {
    this.selected = null;
  }

  loadShortlists(): void {
    const requestId = ++this.shortlistRequestId;

    this.shortlistLoading = true;
    this.shortlistError = '';

    this.api.shortlists()
      .pipe(
        finalize(() => {
          if (requestId === this.shortlistRequestId) {
            this.shortlistLoading = false;
          }
        })
      )
      .subscribe({
        next: response => {
          if (requestId !== this.shortlistRequestId) {
            return;
          }

          this.shortlisted = response ?? [];
        },
        error: err => {
          if (requestId !== this.shortlistRequestId) {
            return;
          }

          this.shortlistError = this.handleError(err);
        }
      });
  }

  isShortlisted(id: string): boolean {
    return this.shortlisted.some(item => item.talent_id === id);
  }

  isBusy(id: string): boolean {
    return this.busyTalentIds.has(id);
  }

  add(id: string): void {
    if (!id || this.isShortlisted(id) || this.isBusy(id)) {
      return;
    }

    this.setBusy(id, true);
    this.error = '';
    this.message = '';

    this.api.shortlist(id)
      .pipe(finalize(() => this.setBusy(id, false)))
      .subscribe({
        next: () => {
          this.message = 'Candidate added to your shortlist.';
          this.loadShortlists();
        },
        error: err => {
          this.error = this.handleError(err);
        }
      });
  }

  remove(item: Shortlist): void {
    if (!item?.id || !item.talent_id || this.isBusy(item.talent_id)) {
      return;
    }

    this.setBusy(item.talent_id, true);
    this.error = '';
    this.message = '';

    this.api.remove(item.id)
      .pipe(finalize(() => this.setBusy(item.talent_id, false)))
      .subscribe({
        next: () => {
          this.message = 'Candidate removed from your shortlist.';
          this.loadShortlists();
        },
        error: err => {
          this.error = this.handleError(err);
        }
      });
  }

  private setBusy(id: string, busy: boolean): void {
    const updated = new Set(this.busyTalentIds);

    if (busy) {
      updated.add(id);
    } else {
      updated.delete(id);
    }

    this.busyTalentIds.clear();
    updated.forEach(value => this.busyTalentIds.add(value));
  }
}
