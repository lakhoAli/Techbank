import { Component, inject, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { RouterLink } from '@angular/router';
interface Invoice { id: number; client_id: number; invoice_number: string; currency: string; status: string; total: string; balance_due: string; paid_amount: string; items: { description: string; line_total: string }[] }
@Component({ standalone: true, imports: [CommonModule, FormsModule, RouterLink], templateUrl: './billing.component.html', styleUrl: './billing.component.css' })
export class BillingComponent implements OnInit {
    private http = inject(HttpClient); private base = '/api/billing'; tab: 'invoices' | 'rates' | 'calculators' | 'revenue' = 'invoices'; invoices: Invoice[] = []; selected: Invoice | null = null; rates: Record<string, unknown>[] = []; summary: Record<string, unknown> = {}; error = ''; notice = ''; busy = false;
    invoice = { client_id: 0, invoice_number: '', issue_date: '', due_date: '', currency: 'USD', notes: '' }; line = { description: '', quantity: 1, unit_price: 0 }; payment = { amount: 0, paid_on: '', reference: '' }; tax = 0;
    rate = { client_id: 0, assignment_id: 0, description: '', rate_type: 'Hourly', rate_amount: 0, currency: 'USD' };
    placement = { placement_id: 0, fee_type: 'Fixed', value: 0, salary_base: 0 }; contract = { assignment_id: 0, start: '', end: '', hourly_rate: 0 }; calculation: Record<string, unknown> | null = null;
    ngOnInit() { this.refresh() }
    refresh() { this.http.get<Invoice[]>(this.base + '/invoices').subscribe({ next: x => this.invoices = x, error: e => this.fail(e, 'Invoices unavailable') }); this.http.get<Record<string, unknown>>(this.base + '/reports/revenue').subscribe({ next: x => this.summary = x, error: () => { } }); this.http.get<Record<string, unknown>[]>(this.base + '/rates').subscribe({ next: x => this.rates = x, error: () => { } }) }
    select(id: number) { this.http.get<Invoice>(this.base + '/invoices/' + id).subscribe({ next: x => this.selected = x, error: e => this.fail(e, 'Invoice not found') }) }
    create() { this.http.post<Invoice>(this.base + '/invoices', this.invoice).subscribe({ next: x => { this.notice = 'Draft invoice created'; this.refresh(); this.select(x.id) }, error: e => this.fail(e, 'Invoice creation failed') }) }
    addLine() { if (!this.selected) return; this.http.post(this.base + `/invoices/${this.selected.id}/items`, this.line).subscribe({ next: () => { this.notice = 'Line added'; this.select(this.selected!.id); this.refresh() }, error: e => this.fail(e, 'Line item failed') }) }
    setTax() { if (!this.selected) return; this.http.patch(this.base + `/invoices/${this.selected.id}/tax`, { tax_amount: this.tax }).subscribe({ next: () => { this.select(this.selected!.id); this.refresh() }, error: e => this.fail(e, 'Tax update failed') }) }
    issue() { if (!this.selected || !confirm('Issue invoice? Draft line items will become locked.')) return; this.http.post(this.base + `/invoices/${this.selected.id}/issue`, {}).subscribe({ next: () => { this.select(this.selected!.id); this.refresh() }, error: e => this.fail(e, 'Cannot issue invoice') }) }
    pay() { if (!this.selected) return; this.http.post(this.base + `/invoices/${this.selected.id}/payments`, this.payment).subscribe({ next: () => { this.notice = 'Payment recorded'; this.select(this.selected!.id); this.refresh() }, error: e => this.fail(e, 'Payment rejected') }) }
    download() { if (!this.selected) return; this.http.get(this.base + `/invoices/${this.selected.id}/pdf`, { responseType: 'blob' }).subscribe({ next: blob => { const url = URL.createObjectURL(blob); const a = document.createElement('a'); a.href = url; a.download = `invoice-${this.selected!.id}.pdf`; a.click(); setTimeout(() => URL.revokeObjectURL(url), 1000) }, error: e => this.fail(e, 'PDF export failed') }) }
    addRate() { this.http.post(this.base + '/rates', { ...this.rate, assignment_id: this.rate.assignment_id || null }).subscribe({ next: () => { this.notice = 'Rate saved'; this.refresh() }, error: e => this.fail(e, 'Rate creation failed') }) }
    calcPlacement() { this.http.post<Record<string, unknown>>(this.base + '/calculate/placement-fee', this.placement).subscribe({ next: x => this.calculation = x, error: e => this.fail(e, 'Placement fee calculation failed') }) }
    calcContract() { this.http.post<Record<string, unknown>>(this.base + '/calculate/contract-billing', this.contract).subscribe({ next: x => this.calculation = x, error: e => this.fail(e, 'Contract billing calculation failed') }) }
    private fail(e: HttpErrorResponse, message: string) { this.busy = false; this.error = typeof e.error?.detail === 'string' ? e.error.detail : message }
}
