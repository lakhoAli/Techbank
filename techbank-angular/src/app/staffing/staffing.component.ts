import { Component, OnInit, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { HttpClient } from '@angular/common/http';
import { RouterLink } from '@angular/router';
interface Placement { id: number; candidate_id: number; client_id: number; placement_type: string; job_title: string; start_date: string; end_date: string | null; status: string; agreed_rate: number; currency: string }
interface Assignment { id: number; placement_id: number; consultant_name: string; assignment_start: string; assignment_end: string | null; status: string }
@Component({ standalone: true, imports: [CommonModule, FormsModule, RouterLink], templateUrl: './staffing.component.html', styleUrl: './staffing.component.css' })
export class StaffingComponent implements OnInit {
    private http = inject(HttpClient); base = '/api/staffing'; tab: 'placements' | 'assignments' | 'history' = 'placements'; placements: Placement[] = []; assignments: Assignment[] = []; history: Record<string, unknown>[] = []; overview: Record<string, number> = {}; selectedId = 0; error = ''; notice = ''; busy = false;
    placement = { candidate_id: 0, client_id: 0, placement_type: 'Contract', job_title: '', start_date: '', end_date: '', agreed_rate: 0, currency: 'USD', notes: '' };
    assignment = { placement_id: 0, consultant_name: '', assignment_start: '', assignment_end: '', notes: '' };
    extension = { assignment_id: 0, new_end: '', reason: '' };
    ngOnInit() { this.refresh() }
    refresh() { this.error = ''; this.http.get<Placement[]>(this.base + '/placements').subscribe({ next: x => this.placements = x, error: () => this.error = 'Unable to load placements' }); this.http.get<Assignment[]>(this.base + '/assignments').subscribe({ next: x => this.assignments = x, error: () => this.error = 'Unable to load assignments' }); this.http.get<Record<string, number>>(this.base + '/overview').subscribe({ next: x => this.overview = x, error: () => { } }) }
    createPlacement() { if (!this.placement.candidate_id || !this.placement.client_id || !this.placement.job_title.trim() || !this.placement.start_date) return; this.busy = true; this.http.post(this.base + '/placements', { ...this.placement, end_date: this.placement.end_date || null }).subscribe({ next: () => { this.busy = false; this.notice = 'Placement created'; this.refresh() }, error: () => { this.busy = false; this.error = 'Placement creation failed' } }) }
    setPlacementStatus(p: Placement, status: string) { this.http.patch(this.base + '/placements/' + p.id, { status }).subscribe({ next: () => this.refresh(), error: () => this.error = 'Status update failed' }) }
    createAssignment() { if (!this.assignment.placement_id || !this.assignment.consultant_name.trim() || !this.assignment.assignment_start) return; this.http.post(this.base + '/assignments', { ...this.assignment, assignment_end: this.assignment.assignment_end || null }).subscribe({ next: () => { this.notice = 'Assignment created'; this.refresh() }, error: () => this.error = 'Assignment creation failed' }) }
    setAssignmentStatus(a: Assignment, status: string) { this.http.patch(this.base + '/assignments/' + a.id, { status }).subscribe({ next: () => this.refresh(), error: () => this.error = 'Assignment update failed' }) }
    extend() { if (!this.extension.assignment_id || !this.extension.new_end) return; this.http.post(this.base + '/assignments/' + this.extension.assignment_id + '/extensions', { new_end: this.extension.new_end, reason: this.extension.reason }).subscribe({ next: () => { this.notice = 'Extension recorded'; this.refresh() }, error: () => this.error = 'Extension failed: date must be later than the current end' }) }
    loadHistory(id: number) { this.selectedId = id; this.tab = 'history'; this.http.get<Record<string, unknown>[]>(this.base + '/placements/' + id + '/history').subscribe({ next: x => this.history = x, error: () => this.error = 'History unavailable' }) }
}
