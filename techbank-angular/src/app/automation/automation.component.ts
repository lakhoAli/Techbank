import { Component, OnInit, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { RouterLink } from '@angular/router';
interface Rule { id: number; name: string; target_stage: string; action_type: string; action_text: string; enabled: number }
interface Run { id: number; rule_name: string; pipeline_entry_id: number; old_stage: string; new_stage: string; status: string; attempts: number; last_error: string }
interface Task { id: number; pipeline_entry_id: number; title: string; status: string }
interface Notice { id: number; pipeline_entry_id: number; message: string }
@Component({ standalone: true, imports: [CommonModule, FormsModule, RouterLink], templateUrl: './automation.component.html', styleUrl: './automation.component.css' })
export class AutomationComponent implements OnInit {
    private http = inject(HttpClient); private base = '/api/automation';
    tab: 'rules' | 'runs' | 'tasks' | 'notifications' = 'rules'; rules: Rule[] = []; runs: Run[] = []; tasks: Task[] = []; notifications: Notice[] = []; error = ''; notice = ''; busy = false;
    form = { name: '', trigger_type: 'pipeline_stage_changed', target_stage: 'Shortlisted', action_type: 'create_task', action_text: 'Schedule an interview', enabled: true };
    stages = ['Sourced', 'Applied', 'Screening', 'Shortlisted', 'Interview', 'Offer', 'Hired'];
    get pendingCount() { return this.runs.filter(r => r.status === 'Pending' || r.status === 'Retry').length }
    ngOnInit() { this.refresh() }
    refresh() { this.error = ''; this.http.get<Rule[]>(this.base + '/rules').subscribe({ next: x => this.rules = x, error: e => this.fail(e, 'Rules unavailable') }); this.http.get<Run[]>(this.base + '/runs').subscribe({ next: x => this.runs = x, error: e => this.fail(e, 'Runs unavailable') }); this.http.get<Task[]>(this.base + '/tasks').subscribe({ next: x => this.tasks = x, error: e => this.fail(e, 'Tasks unavailable') }); this.http.get<Notice[]>(this.base + '/notifications').subscribe({ next: x => this.notifications = x, error: e => this.fail(e, 'Notifications unavailable') }) }
    create() { if (!this.form.name.trim() || !this.form.action_text.trim()) return; this.busy = true; this.http.post(this.base + '/rules', this.form).subscribe({ next: () => { this.busy = false; this.notice = 'Rule created'; this.refresh() }, error: e => this.fail(e, 'Could not create rule') }) }
    toggle(rule: Rule) { this.http.patch(this.base + `/rules/${rule.id}`, { enabled: !rule.enabled }).subscribe({ next: () => this.refresh(), error: e => this.fail(e, 'Unable to update rule') }) }
    process() { this.busy = true; this.http.post<{ completed: number; failed: number }>(this.base + '/runs/process', {}).subscribe({ next: r => { this.busy = false; this.notice = `Completed ${r.completed}; failed ${r.failed}`; this.refresh() }, error: e => this.fail(e, 'Processing failed') }) }
    retry(run: Run) { this.http.post(this.base + `/runs/${run.id}/retry`, {}).subscribe({ next: () => this.refresh(), error: e => this.fail(e, 'Retry request failed') }) }
    finish(task: Task) { this.http.patch(this.base + `/tasks/${task.id}`, { status: 'Completed' }).subscribe({ next: () => this.refresh(), error: e => this.fail(e, 'Task update failed') }) }
    private fail(e: HttpErrorResponse, fallback: string) { this.busy = false; this.error = typeof e.error?.detail === 'string' ? e.error.detail : fallback }
}
