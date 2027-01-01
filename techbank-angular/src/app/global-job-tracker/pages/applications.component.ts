import { Component } from '@angular/core';
import { CommonModule } from '@angular/common';



import { PageBase } from '../shared/page-base';
@Component({standalone:true,imports:[CommonModule],template:`<div class="page-heading"><div><span class="eyebrow">PIPELINE / APPLICATIONS</span><h2>My applications</h2><p>Applications are scoped to the authenticated JWT subject.</p></div><button (click)="load('/api/applications')">Refresh ↻</button></div><p class="error" *ngIf="error()">{{error()}}</p><div class="panel"><div class="table-wrap"><table><thead><tr><th>Job ID</th><th>Status</th><th>Notes</th><th>Follow-up</th></tr></thead><tbody><tr *ngFor="let a of data()"><td><code>{{a.job_id}}</code></td><td><span class="pill">{{a.status}}</span></td><td>{{a.notes||'—'}}</td><td>{{a.follow_up_at?(a.follow_up_at|date:'mediumDate'):'—'}}</td></tr></tbody></table></div><p class="empty" *ngIf="!data().length">No applications found.</p></div>`})
export class ApplicationsPage extends PageBase {constructor(){super();this.load('/api/applications');}}
