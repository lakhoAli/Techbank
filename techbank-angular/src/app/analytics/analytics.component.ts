import { Component, OnInit, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { AnalyticsService, Overview, Funnel, HireTime, Utilization, Revenue, ClientRevenue, RecruiterPerformance } from './analytics.service';
@Component({ standalone: true, imports: [CommonModule, FormsModule, RouterLink], templateUrl: './analytics.component.html', styleUrl: './analytics.component.css' })
export class AnalyticsComponent implements OnInit {
    private api = inject(AnalyticsService); overview: Overview | null = null; funnel: Funnel | null = null; hire: HireTime | null = null; util: Utilization | null = null; revenue: Revenue | null = null; clients: ClientRevenue | null = null; recruiters: RecruiterPerformance | null = null;
    errors: string[] = []; loading = false; start = ''; end = '';
    ngOnInit() { const today = new Date(); const start = new Date(today.getFullYear(), today.getMonth(), 1); this.start = this.localDate(start); this.end = this.localDate(today); this.refresh() }
    private localDate(d: Date) { return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}` }
    refresh() {
        this.errors = []; this.loading = true;
        this.api.overview().subscribe({ next: x => this.overview = x, error: () => this.errors.push('Overview unavailable') });
        this.api.funnel().subscribe({ next: x => this.funnel = x, error: () => this.errors.push('Funnel unavailable') });
        this.api.timeToHire().subscribe({ next: x => this.hire = x, error: () => this.errors.push('Time-to-hire unavailable') });
        this.api.recruiterPerformance().subscribe({ next: x => this.recruiters = x, error: () => this.errors.push('Recruiter performance unavailable') });
        this.api.revenue().subscribe({ next: x => this.revenue = x, error: () => this.errors.push('Revenue unavailable') });
        this.api.clientProfitability().subscribe({ next: x => this.clients = x, error: () => this.errors.push('Client revenue unavailable') });
        this.loadUtilization(); this.loading = false;
    }
    loadUtilization() { if (!this.start || !this.end || this.start > this.end) { this.errors.push('Choose a valid date range'); return } this.api.utilization(this.start, this.end).subscribe({ next: x => this.util = x, error: () => this.errors.push('Workforce hours unavailable') }) }
    get funnelMax() { return Math.max(1, ...(this.funnel?.stages || []).map(s => s.count)) }
    funnelWidth(n: number) { return Math.min(100, Math.max(0, n / this.funnelMax * 100)) }
    get maxHours() { return Math.max(1, ...(this.util?.assignments || []).map(a => a.worked_hours)) }
    hoursWidth(n: number) { return Math.min(100, Math.max(0, n / this.maxHours * 100)) }
    label(key: string) { return key.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase()) }
}
