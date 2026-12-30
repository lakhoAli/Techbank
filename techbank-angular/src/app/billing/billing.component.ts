
import { Component, OnInit, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { RouterLink } from '@angular/router';
import { Observable } from 'rxjs';
import { forkJoin, of } from 'rxjs';
import { catchError, finalize } from 'rxjs/operators';

interface InvoiceItem {
  description: string;
  line_total: string;
}

interface Invoice {
  id: number;
  client_id: number;
  invoice_number: string;
  currency: string;
  status: string;
  total: string;
  balance_due: string;
  paid_amount: string;
  items: InvoiceItem[];
}

type BillingTab = 'invoices' | 'rates' | 'calculators' | 'revenue';

@Component({
  standalone: true,
  selector: 'app-billing',
  imports: [CommonModule, FormsModule, RouterLink],
  templateUrl: './billing.component.html',
  styleUrl: './billing.component.css'
})
export class BillingComponent implements OnInit {

  private http = inject(HttpClient);
  private readonly base = '/api/billing';

  tab: BillingTab = 'invoices';

  invoices: Invoice[] = [];
  selected: Invoice | null = null;

  rates: Record<string, unknown>[] = [];
  summary: Record<string, unknown> = {};

  error = '';
  notice = '';

  loading = false;
  busyAction = '';

  invoice = {
    client_id: 0,
    invoice_number: '',
    issue_date: '',
    due_date: '',
    currency: 'USD',
    notes: ''
  };

  line = {
    description: '',
    quantity: 1,
    unit_price: 0
  };

  payment = {
    amount: 0,
    paid_on: '',
    reference: ''
  };

  tax = 0;

  rate = {
    client_id: 0,
    assignment_id: 0,
    description: '',
    rate_type: 'Hourly',
    rate_amount: 0,
    currency: 'USD'
  };

  placement = {
    placement_id: 0,
    fee_type: 'Fixed',
    value: 0,
    salary_base: 0
  };

  contract = {
    assignment_id: 0,
    start: '',
    end: '',
    hourly_rate: 0
  };

  calculation: Record<string, unknown> | null = null;

  ngOnInit(): void {
    this.refresh();
  }

  get isDraft(): boolean {
    return this.selected?.status?.toLowerCase() === 'draft';
  }

  get canRecordPayment(): boolean {
    const status = this.selected?.status?.toLowerCase();

    return status === 'issued' || status === 'partially paid';
  }

  get remainingBalance(): number {
    return Number(this.selected?.balance_due ?? 0);
  }

  refresh(): void {

    if (this.loading) {
      return;
    }

    this.loading = true;
    this.error = '';

    forkJoin({
      invoices: this.http.get<Invoice[]>(
        `${this.base}/invoices`
      ).pipe(catchError(() => of(null))),

      revenue: this.http.get<Record<string, unknown>>(
        `${this.base}/reports/revenue`
      ).pipe(catchError(() => of(null))),

      rates: this.http.get<Record<string, unknown>[]>(
        `${this.base}/rates`
      ).pipe(catchError(() => of(null)))
    })
    .pipe(
      finalize(() => this.loading = false)
    )
    .subscribe(result => {

      const errors: string[] = [];

      if (result.invoices !== null) {
        this.invoices = result.invoices;
      } else {
        errors.push('Invoices unavailable');
      }

      if (result.revenue !== null) {
        this.summary = result.revenue;
      } else {
        errors.push('Revenue report unavailable');
      }

      if (result.rates !== null) {
        this.rates = result.rates;
      } else {
        errors.push('Billing rates unavailable');
      }

      this.error = errors.join('. ');
    });
  }

  select(id: number): void {

    this.error = '';

    this.http.get<Invoice>(
      `${this.base}/invoices/${id}`
    ).subscribe({

      next: invoice => {
        this.selected = invoice;
        this.tax = 0;
        this.payment.amount = 0;
      },

      error: e => {
        this.fail(e, 'Invoice not found.');
      }
    });
  }

  create(): void {

    if (this.busyAction) {
      return;
    }

    const invoiceNumber = this.invoice.invoice_number.trim();
    const currency = this.invoice.currency.trim().toUpperCase();

    if (this.invoice.client_id <= 0) {
      this.error = 'Enter a valid client ID.';
      return;
    }

    if (!invoiceNumber || !currency) {
      this.error = 'Invoice number and currency are required.';
      return;
    }

    if (
      !this.invoice.issue_date ||
      !this.invoice.due_date ||
      this.invoice.due_date < this.invoice.issue_date
    ) {
      this.error = 'Due date must be on or after the issue date.';
      return;
    }

    const payload = {
      ...this.invoice,
      invoice_number: invoiceNumber,
      currency
    };

    this.runAction(
      'create',
      this.http.post<Invoice>(
        `${this.base}/invoices`,
        payload
      ),
      created => {
        this.notice = 'Draft invoice created successfully.';
        this.selected = created;
        this.invoice.invoice_number = '';
        this.invoice.notes = '';
        this.refresh();
      },
      'Invoice creation failed.'
    );
  }

  addLine(): void {

    const invoiceId = this.selected?.id;

    if (!invoiceId || !this.isDraft || this.busyAction) {
      return;
    }

    if (!this.line.description.trim()) {
      this.error = 'Line item description is required.';
      return;
    }

    if (
      !Number.isFinite(this.line.quantity) ||
      this.line.quantity <= 0 ||
      !Number.isFinite(this.line.unit_price) ||
      this.line.unit_price < 0
    ) {
      this.error = 'Enter a valid quantity and unit price.';
      return;
    }

    this.runAction(
      'line',
      this.http.post(
        `${this.base}/invoices/${invoiceId}/items`,
        {
          ...this.line,
          description: this.line.description.trim()
        }
      ),
      () => {
        this.notice = 'Invoice line added.';
        this.line = {
          description: '',
          quantity: 1,
          unit_price: 0
        };
        this.select(invoiceId);
        this.refresh();
      },
      'Adding invoice line failed.'
    );
  }

  setTax(): void {

    const invoiceId = this.selected?.id;

    if (!invoiceId || !this.isDraft || this.busyAction) {
      return;
    }

    if (!Number.isFinite(this.tax) || this.tax < 0) {
      this.error = 'Enter a valid non-negative tax amount.';
      return;
    }

    this.runAction(
      'tax',
      this.http.patch(
        `${this.base}/invoices/${invoiceId}/tax`,
        { tax_amount: this.tax }
      ),
      () => {
        this.notice = 'Invoice tax updated.';
        this.select(invoiceId);
        this.refresh();
      },
      'Tax update failed.'
    );
  }

  issue(): void {

    const invoiceId = this.selected?.id;

    if (!invoiceId || !this.isDraft || this.busyAction) {
      return;
    }

    if (!confirm(
      'Issue this invoice? Draft line items will become locked.'
    )) {
      return;
    }

    this.runAction(
      'issue',
      this.http.post(
        `${this.base}/invoices/${invoiceId}/issue`,
        {}
      ),
      () => {
        this.notice = 'Invoice issued successfully.';
        this.select(invoiceId);
        this.refresh();
      },
      'Cannot issue invoice.'
    );
  }

  pay(): void {

    const invoiceId = this.selected?.id;

    if (!invoiceId || !this.canRecordPayment || this.busyAction) {
      return;
    }

    if (
      !Number.isFinite(this.payment.amount) ||
      this.payment.amount <= 0
    ) {
      this.error = 'Payment amount must be greater than zero.';
      return;
    }

    if (this.payment.amount > this.remainingBalance) {
      this.error = 'Payment cannot exceed the outstanding balance.';
      return;
    }

    if (!this.payment.paid_on) {
      this.error = 'Payment date is required.';
      return;
    }

    this.runAction(
      'payment',
      this.http.post(
        `${this.base}/invoices/${invoiceId}/payments`,
        this.payment
      ),
      () => {
        this.notice = 'Payment recorded successfully.';
        this.payment.amount = 0;
        this.payment.reference = '';
        this.select(invoiceId);
        this.refresh();
      },
      'Payment rejected.'
    );
  }

  download(): void {

    const invoiceId = this.selected?.id;

    if (!invoiceId || this.busyAction) {
      return;
    }

    this.busyAction = 'download';
    this.error = '';

    this.http.get(
      `${this.base}/invoices/${invoiceId}/pdf`,
      { responseType: 'blob' }
    )
    .pipe(
      finalize(() => this.busyAction = '')
    )
    .subscribe({

      next: blob => {

        if (!blob.size) {
          this.error = 'The generated invoice PDF is empty.';
          return;
        }

        const url = URL.createObjectURL(blob);
        const anchor = document.createElement('a');

        anchor.href = url;
        anchor.download = `invoice-${invoiceId}.pdf`;
        anchor.click();

        setTimeout(() => URL.revokeObjectURL(url), 1000);
      },

      error: e => {
        this.fail(e, 'PDF export failed.');
      }
    });
  }

  addRate(): void {

    if (this.busyAction) {
      return;
    }

    if (
      this.rate.client_id <= 0 ||
      !this.rate.description.trim() ||
      !this.rate.currency.trim() ||
      this.rate.rate_amount < 0 ||
      !Number.isFinite(this.rate.rate_amount)
    ) {
      this.error = 'Enter valid billing rate details.';
      return;
    }

    if (
      this.rate.assignment_id < 0 ||
      !Number.isFinite(this.rate.assignment_id)
    ) {
      this.error = 'Enter a valid assignment ID.';
      return;
    }

    const payload = {
      ...this.rate,
      description: this.rate.description.trim(),
      currency: this.rate.currency.trim().toUpperCase(),
      assignment_id: this.rate.assignment_id || null
    };

    this.runAction(
      'rate',
      this.http.post(`${this.base}/rates`, payload),
      () => {
        this.notice = 'Billing rate saved.';
        this.refresh();
      },
      'Rate creation failed.'
    );
  }

  calcPlacement(): void {

    if (
      this.placement.placement_id <= 0 ||
      this.placement.value < 0 ||
      this.placement.salary_base < 0 ||
      !Number.isFinite(this.placement.value) ||
      !Number.isFinite(this.placement.salary_base)
    ) {
      this.error = 'Enter valid placement fee details.';
      return;
    }

    if (
      this.placement.fee_type === 'Percentage' &&
      this.placement.value > 100
    ) {
      this.error = 'Percentage fee cannot exceed 100%.';
      return;
    }

    this.calculate(
      '/calculate/placement-fee',
      this.placement,
      'Placement fee calculation failed.'
    );
  }

  calcContract(): void {

    if (
      this.contract.assignment_id <= 0 ||
      !this.contract.start ||
      !this.contract.end ||
      this.contract.start > this.contract.end ||
      this.contract.hourly_rate < 0 ||
      !Number.isFinite(this.contract.hourly_rate)
    ) {
      this.error = 'Enter valid contract details and date range.';
      return;
    }

    this.calculate(
      '/calculate/contract-billing',
      this.contract,
      'Contract billing calculation failed.'
    );
  }

  private calculate(
    endpoint: string,
    payload: object,
    fallback: string
  ): void {

    if (this.busyAction) {
      return;
    }

    this.calculation = null;

    this.runAction(
      'calculate',
      this.http.post<Record<string, unknown>>(
        this.base + endpoint,
        payload
      ),
      result => {
        this.calculation = result;
        this.notice = 'Calculation completed.';
      },
      fallback
    );
  }

    private runAction<T>(
    action: string,
    request: Observable<T>,
    success: (result: T) => void,
    fallback: string
  ): void {
  // private runAction<T>(
  //   action: string,
  //   request: import('@angular/common/http').Observable<T>,
  //   // request: import('@angular/common/http').Observable<T>,
  //   success: (result: T) => void,
  //   fallback: string
  // ): void {

    this.error = '';
    this.notice = '';
    this.busyAction = action;

    request.pipe(
      finalize(() => this.busyAction = '')
    ).subscribe({

      next: result => success(result),

      error: (e: HttpErrorResponse) => {
        this.fail(e, fallback);
      }
    });
  }

  private fail(
    e: HttpErrorResponse,
    fallback: string
  ): void {

    const detail = e.error?.detail;

    if (typeof detail === 'string') {
      this.error = detail;
    } else if (Array.isArray(detail)) {
      this.error = detail
        .map(item => item.msg || 'Invalid input')
        .join(', ');
    } else if (e.status === 0) {
      this.error = 'Unable to connect to the billing backend.';
    } else if (e.status === 403) {
      this.error = 'You do not have permission to perform this action.';
    } else if (e.status === 409) {
      this.error = 'This billing operation conflicts with the current invoice state.';
    } else {
      this.error = fallback;
    }
  }
}
