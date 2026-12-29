
import { CommonModule } from '@angular/common';
import { Component, OnInit, inject } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { HttpErrorResponse } from '@angular/common/http';

import {
  CrmService,
  Client,
  Contact,
  Opportunity,
  Contract,
  Activity,
  CrmEntity
} from './crm.service';

type Tab = 'overview' | 'details' | CrmEntity;
type Row = Record<string, unknown>;

type Field = {
  key: string;
  label: string;
  type?: 'text' | 'email' | 'number' | 'date' | 'textarea' | 'checkbox' | 'select';
  options?: string[];
  required?: boolean;
};

@Component({
  standalone: true,
  selector: 'app-crm',
  imports: [CommonModule, FormsModule, RouterLink],
  templateUrl: './crm.component.html',
  styleUrl: './crm.component.css'
})
export class CrmComponent implements OnInit {

  private readonly api = inject(CrmService);

  // ---------------------------------------
  // Client state
  // ---------------------------------------

  clients: Client[] = [];
  selected: Client | null = null;

  search = '';

  detailsForm: Row = {};

  // ---------------------------------------
  // CRM navigation
  // ---------------------------------------

  tab: Tab = 'overview';

  readonly tabs: Tab[] = [
    'overview',
    'details',
    'contacts',
    'opportunities',
    'contracts',
    'activities'
  ];

  // ---------------------------------------
  // Loading and action states
  // ---------------------------------------

  loadingClients = false;
  loadingRows = false;
  saving = false;
  deletingId: number | null = null;

  error = '';
  notice = '';

  // ---------------------------------------
  // CRM records
  // ---------------------------------------

  rows: Row[] = [];
  summary: Record<string, unknown> | null = null;

  form: Row = {};
  editId: number | null = null;
  showForm = false;

  private clientRequestId = 0;
  private tabRequestId = 0;

  // ---------------------------------------
  // Form definitions
  // ---------------------------------------

  readonly fields: Record<CrmEntity, Field[]> = {

    contacts: [
      {
        key: 'name',
        label: 'Contact name',
        required: true
      },
      {
        key: 'title',
        label: 'Job title'
      },
      {
        key: 'email',
        label: 'Email',
        type: 'email'
      },
      {
        key: 'phone',
        label: 'Phone'
      },
      {
        key: 'is_primary',
        label: 'Primary contact',
        type: 'checkbox'
      },
      {
        key: 'notes',
        label: 'Notes',
        type: 'textarea'
      }
    ],

    opportunities: [
      {
        key: 'title',
        label: 'Opportunity name',
        required: true
      },
      {
        key: 'estimated_value',
        label: 'Estimated value',
        type: 'number'
      },
      {
        key: 'currency',
        label: 'Currency'
      },
      {
        key: 'stage',
        label: 'Stage',
        type: 'select',
        options: [
          'Lead',
          'Qualified',
          'Proposal',
          'Negotiation',
          'Won',
          'Lost'
        ]
      },
      {
        key: 'expected_close_date',
        label: 'Expected close',
        type: 'date'
      },
      {
        key: 'owner',
        label: 'Account manager'
      },
      {
        key: 'notes',
        label: 'Notes',
        type: 'textarea'
      }
    ],

    contracts: [
      {
        key: 'reference',
        label: 'Contract reference',
        required: true
      },
      {
        key: 'title',
        label: 'Contract title',
        required: true
      },
      {
        key: 'type',
        label: 'Contract type',
        type: 'select',
        options: [
          'Permanent placement',
          'Contract staffing',
          'Staff augmentation',
          'Other'
        ]
      },
      {
        key: 'start_date',
        label: 'Start date',
        type: 'date'
      },
      {
        key: 'end_date',
        label: 'End date',
        type: 'date'
      },
      {
        key: 'fee_type',
        label: 'Fee type',
        type: 'select',
        options: [
          'Fixed',
          'Percentage',
          'Hourly',
          'Monthly'
        ]
      },
      {
        key: 'fee_value',
        label: 'Fee amount/rate',
        type: 'number'
      },
      {
        key: 'currency',
        label: 'Currency'
      },
      {
        key: 'status',
        label: 'Status',
        type: 'select',
        options: [
          'Draft',
          'Active',
          'Expired',
          'Terminated'
        ]
      },
      {
        key: 'notes',
        label: 'Notes',
        type: 'textarea'
      }
    ],

    activities: [
      {
        key: 'type',
        label: 'Activity type',
        type: 'select',
        options: [
          'Call',
          'Email',
          'Meeting',
          'Note',
          'Follow-up'
        ],
        required: true
      },
      {
        key: 'subject',
        label: 'Subject',
        required: true
      },
      {
        key: 'description',
        label: 'Description',
        type: 'textarea'
      },
      {
        key: 'occurred_at',
        label: 'Activity date',
        type: 'date'
      }
    ]
  };

  // ---------------------------------------
  // Lifecycle
  // ---------------------------------------

  ngOnInit(): void {
    this.loadClients();
  }

  // ---------------------------------------
  // Getters
  // ---------------------------------------

  get entity(): CrmEntity | null {
    const entities: CrmEntity[] = [
      'contacts',
      'opportunities',
      'contracts',
      'activities'
    ];

    return entities.includes(this.tab as CrmEntity)
      ? this.tab as CrmEntity
      : null;
  }

  get currentFields(): Field[] {
    return this.entity ? this.fields[this.entity] : [];
  }

  get loading(): boolean {
    return this.loadingClients || this.loadingRows;
  }

  // ---------------------------------------
  // Client loading
  // ---------------------------------------

  loadClients(): void {

    const requestId = ++this.clientRequestId;

    this.loadingClients = true;
    this.error = '';
    this.notice = '';

    this.api.clients(this.search.trim()).subscribe({

      next: items => {

        if (requestId !== this.clientRequestId) return;

        this.clients = items ?? [];

        if (this.selected) {
          const updated = this.clients.find(
            client => client.id === this.selected?.id
          );

          if (updated) {
            this.selected = updated;
          } else {
            this.selected = null;
            this.rows = [];
            this.summary = null;
          }
        }

        this.loadingClients = false;
      },

      error: error => {

        if (requestId !== this.clientRequestId) return;

        this.loadingClients = false;
        this.fail(error, 'Could not load clients.');
      }

    });
  }

  // ---------------------------------------
  // Client selection
  // ---------------------------------------

  choose(client: Client): void {

    this.selected = client;

    this.tab = 'overview';

    this.rows = [];
    this.summary = null;

    this.showForm = false;
    this.editId = null;

    this.error = '';
    this.notice = '';

    this.openDetails();

    this.loadTab();
  }

  // ---------------------------------------
  // Tab navigation
  // ---------------------------------------

  setTab(tab: Tab): void {

    if (this.tab === tab) return;

    this.tab = tab;

    this.showForm = false;
    this.editId = null;

    this.error = '';
    this.notice = '';

    if (tab === 'details') {
      this.openDetails();
    }

    this.loadTab();
  }

  // ---------------------------------------
  // Load selected client data
  // ---------------------------------------

  loadTab(): void {

    if (!this.selected) return;

    const requestId = ++this.tabRequestId;
    const clientId = this.selected.id;

    this.rows = [];
    this.summary = null;

    if (this.tab === 'details') {
      this.loadingRows = false;
      return;
    }

    if (this.tab === 'overview') {

      this.loadingRows = true;

      this.api.overview(clientId).subscribe({

        next: result => {

          if (requestId !== this.tabRequestId) return;

          this.summary = result ?? null;
          this.loadingRows = false;
        },

        error: error => {

          if (requestId !== this.tabRequestId) return;

          this.summary = null;
          this.loadingRows = false;

          if (error.status !== 404) {
            this.fail(error, 'Unable to load client overview.');
          }
        }

      });

      return;
    }

    const entity = this.entity;

    if (!entity) {
      this.loadingRows = false;
      return;
    }

    this.loadingRows = true;

    this.api.list<Row>(entity, clientId).subscribe({

      next: result => {

        if (requestId !== this.tabRequestId) return;

        this.rows = result ?? [];
        this.loadingRows = false;
      },

      error: error => {

        if (requestId !== this.tabRequestId) return;

        this.rows = [];
        this.loadingRows = false;

        this.fail(
          error,
          'Unable to load CRM records. Check the FastAPI endpoint.'
        );
      }

    });
  }

  // ---------------------------------------
  // Client details
  // ---------------------------------------

  openDetails(): void {

    if (!this.selected) return;

    this.detailsForm = {
      industry: this.selected.industry ?? '',
      location: this.selected.location ?? '',
      website: this.selected.website ?? '',
      contact_name: this.selected.contact_name ?? '',
      contact_email: this.selected.contact_email ?? '',
      contact_phone: this.selected.contact_phone ?? '',
      status: this.selected.status ?? '',
      notes: this.selected.notes ?? ''
    };
  }

  saveDetails(): void {

    if (!this.selected || this.saving) return;

    const clientId = this.selected.id;

    const payload = {
      industry: this.stringValue('industry'),
      location: this.stringValue('location'),
      website: this.stringValue('website'),
      contact_name: this.stringValue('contact_name'),
      contact_email: this.stringValue('contact_email'),
      contact_phone: this.stringValue('contact_phone'),
      status: this.stringValue('status'),
      notes: this.stringValue('notes')
    };

    if (
      payload.contact_email &&
      !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(payload.contact_email)
    ) {
      this.error = 'Enter a valid contact email address.';
      return;
    }

    this.saving = true;
    this.error = '';
    this.notice = '';

    this.api.clientUpdate(clientId, payload).subscribe({

      next: updated => {

        this.saving = false;

        if (this.selected?.id !== clientId) return;

        if (updated) {
          this.selected = {
            ...this.selected,
            ...updated
          };
        }

        this.notice = 'Client updated successfully.';

        this.loadClients();
      },

      error: error => {
        this.saving = false;
        this.fail(error, 'Could not update client.');
      }

    });
  }

  // ---------------------------------------
  // Create record
  // ---------------------------------------

  openCreate(): void {

    if (!this.entity || this.saving) return;

    this.editId = null;

    this.form = {
      currency: 'USD',
      stage: 'Lead',
      status: 'Draft',
      type: 'Call',
      is_primary: false
    };

    this.showForm = true;
    this.error = '';
    this.notice = '';
  }

  // ---------------------------------------
  // Edit record
  // ---------------------------------------

  openEdit(row: Row): void {

    const id = Number(row['id']);

    if (!Number.isInteger(id) || id <= 0) {
      this.error = 'This record has an invalid ID and cannot be edited.';
      return;
    }

    this.editId = id;
    this.form = { ...row };

    this.showForm = true;
    this.error = '';
    this.notice = '';
  }

  // ---------------------------------------
  // Save record
  // ---------------------------------------

  save(): void {

    if (!this.selected || !this.entity || this.saving) return;

    const entity = this.entity;
    const clientId = this.selected.id;

    this.error = '';
    this.notice = '';

    const payload: Row = {};

    for (const field of this.currentFields) {

      const value = this.form[field.key];

      if (
        field.required &&
        (value == null || String(value).trim() === '')
      ) {
        this.error = `${field.label} is required.`;
        return;
      }

      if (field.type === 'email' && value) {

        if (
          !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(String(value).trim())
        ) {
          this.error = `Enter a valid ${field.label.toLowerCase()}.`;
          return;
        }
      }

      if (field.type === 'number') {

        if (value === '' || value == null) {
          payload[field.key] = null;
          continue;
        }

        const numberValue = Number(value);

        if (!Number.isFinite(numberValue)) {
          this.error = `${field.label} must be a valid number.`;
          return;
        }

        if (numberValue < 0) {
          this.error = `${field.label} cannot be negative.`;
          return;
        }

        payload[field.key] = numberValue;
        continue;
      }

      if (field.type === 'checkbox') {
        payload[field.key] = Boolean(value);
        continue;
      }

      if (typeof value === 'string') {
        payload[field.key] = value.trim();
      } else if (value !== undefined) {
        payload[field.key] = value;
      }
    }

    if (entity === 'contracts') {

      const start = payload['start_date'];
      const end = payload['end_date'];

      if (start && end && String(end) < String(start)) {
        this.error = 'Contract end date cannot be before its start date.';
        return;
      }
    }

    this.saving = true;

    const request = this.editId === null
      ? this.api.create<Row>(entity, clientId, payload)
      : this.api.update<Row>(
          entity,
          clientId,
          this.editId,
          payload
        );

    request.subscribe({

      next: () => {

        this.saving = false;
        this.showForm = false;
        this.editId = null;

        this.notice = 'Record saved successfully.';

        this.loadTab();
      },

      error: error => {
        this.saving = false;
        this.fail(error, 'Could not save the record.');
      }

    });
  }

  // ---------------------------------------
  // Delete record
  // ---------------------------------------

  remove(row: Row): void {

    if (!this.selected || !this.entity || this.deletingId !== null) {
      return;
    }

    const id = Number(row['id']);

    if (!Number.isInteger(id) || id <= 0) {
      this.error = 'Invalid record ID.';
      return;
    }

    if (!confirm('Are you sure you want to delete this record?')) {
      return;
    }

    const entity = this.entity;
    const clientId = this.selected.id;

    this.deletingId = id;
    this.error = '';
    this.notice = '';

    this.api.delete(entity, clientId, id).subscribe({

      next: () => {

        this.deletingId = null;
        this.notice = 'Record deleted successfully.';

        this.loadTab();
      },

      error: error => {
        this.deletingId = null;
        this.fail(error, 'Could not delete the record.');
      }

    });
  }

  // ---------------------------------------
  // Formatting helpers
  // ---------------------------------------

  format(value: unknown): string {

    if (value == null || value === '') {
      return '—';
    }

    if (Array.isArray(value)) {
      return value.join(', ');
    }

    if (typeof value === 'object') {
      return JSON.stringify(value);
    }

    return String(value);
  }

  keys(row: Row): string[] {

    return Object.keys(row)
      .filter(key => !['id', 'client_id'].includes(key))
      .slice(0, 4);
  }

  private stringValue(key: string): string {
    return String(this.detailsForm[key] ?? '').trim();
  }

  // ---------------------------------------
  // Error handling
  // ---------------------------------------

  private fail(
    error: HttpErrorResponse,
    fallback: string
  ): void {

    const detail = error.error?.detail;

    this.error =
      typeof detail === 'string'
        ? detail
        : Array.isArray(detail)
          ? detail.map(item => item.msg ?? 'Invalid input').join(', ')
          : error.status === 0
            ? 'Unable to connect to the server. Check your connection.'
            : error.status === 401
              ? 'Your session has expired. Please sign in again.'
              : error.status === 403
                ? 'You do not have permission to perform this action.'
                : error.status === 404
                  ? 'The requested CRM resource was not found.'
                  : error.status >= 500
                    ? 'A server error occurred. Please try again.'
                    : fallback;
  }
}
