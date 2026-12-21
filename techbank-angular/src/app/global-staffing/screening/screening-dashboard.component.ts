import { Component, OnInit, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { HttpErrorResponse } from '@angular/common/http';
import { finalize } from 'rxjs';
import { ScreeningService } from '../services/screening.service';
import { ScreeningCase, Interview, AuditEvent, TECH_CRITERIA, ENGLISH_CRITERIA } from '../models/screening.models';

type AssessmentKind = 'technical'|'english';
@Component({
  selector: 'app-screening-dashboard', standalone: true, imports: [CommonModule,FormsModule],
  templateUrl: './screening-dashboard.component.html', styleUrls: ['./screening-dashboard.component.css']
})
export class ScreeningDashboardComponent implements OnInit {
  private readonly api = inject(ScreeningService);
  cases: ScreeningCase[] = []; selected: ScreeningCase | null = null; events: AuditEvent[] = [];
  loading = false; busy = false; error = ''; notice = '';
  candidateId = ''; consent = false; kind: AssessmentKind = 'technical'; assessorId = ''; scheduleAt = '';
  interviewIds: Record<AssessmentKind,string> = {technical:'',english:''};
  feedback = ''; scores: Record<string,number> = {}; readinessPassed = false; readinessNotes = '';
  decisionType: 'VERIFIED'|'REJECTED'|'REASSESSMENT_REQUIRED'|'SUSPENDED' = 'VERIFIED'; decisionReason = '';
  readonly tech = TECH_CRITERIA; readonly english = ENGLISH_CRITERIA;
  ngOnInit(): void { this.refresh(); this.setKind('technical'); }
  get criteria(): Record<string,number> { return this.kind === 'technical' ? this.tech : this.english; }
  get total(): number { return Object.keys(this.criteria).reduce((s,k) => s + Number(this.scores[k] ?? 0),0); }
  get isValidScores(): boolean { return Object.entries(this.criteria).every(([k,max]) => Number.isInteger(Number(this.scores[k])) && this.scores[k] !== null && this.scores[k] !== undefined && Number(this.scores[k]) >= 0 && Number(this.scores[k]) <= max); }
  setKind(kind: AssessmentKind): void { this.kind=kind; this.scores=Object.fromEntries(Object.keys(this.criteria).map(k=>[k,0])); this.feedback=''; }
  private fail(err: unknown): void { const e=err as HttpErrorResponse; this.error = e.status === 403 ? 'Your account does not have permission for this operation.' : e.status === 503 ? 'Phase 9A authentication or database integration is not configured.' : (typeof e.error?.detail === 'string' ? e.error.detail : 'Request failed. Check the API connection and your permissions.'); }
  private run<T>(request: import('rxjs').Observable<T>, success: (value:T)=>void): void { this.error=''; this.notice=''; this.busy=true; request.pipe(finalize(()=>this.busy=false)).subscribe({next:success,error:e=>this.fail(e)}); }
  refresh(): void { this.error=''; this.loading=true; this.api.cases().pipe(finalize(()=>this.loading=false)).subscribe({next:v=>this.cases=v,error:e=>this.fail(e)}); }
  select(item: ScreeningCase): void { this.selected=item; this.events=[]; this.api.history(item.id).subscribe({next:v=>this.events=v,error:e=>this.fail(e)}); }
  private updated(item:ScreeningCase): void { this.selected=item; this.notice='Saved successfully.'; this.refresh(); this.api.history(item.id).subscribe({next:v=>this.events=v}); }
  create(): void { const id=this.candidateId.trim(); if(!id)return; this.run(this.api.create(id,this.consent),v=>{this.candidateId='';this.updated(v);}); }
  schedule(): void {
    if(!this.selected || !this.assessorId.trim() || !this.scheduleAt)return;
    const date=new Date(this.scheduleAt); if(!Number.isFinite(date.getTime())){this.error='Enter a valid interview date.';return;}
    this.run(this.api.schedule(this.selected.id,this.kind,this.assessorId.trim(),date.toISOString()),v=>{this.interviewIds[v.kind]=v.id;this.notice=`Interview scheduled. ID: ${v.id}`;this.reloadSelected();});
  }
  submitAssessment(): void {
    if(!this.selected || !this.interviewIds[this.kind].trim() || !this.feedback.trim() || !this.isValidScores)return;
    this.run(this.api.assess(this.selected.id,this.kind,this.interviewIds[this.kind].trim(),this.scores,this.feedback.trim()),v=>{this.notice=`Assessment recorded: ${v.total}/100 (${v.passed?'pass':'below threshold'}).`;this.reloadSelected();});
  }
  submitReadiness(): void { if(!this.selected || !this.readinessNotes.trim())return;this.run(this.api.readiness(this.selected.id,this.readinessPassed,this.readinessNotes.trim()),()=>{this.notice='Readiness saved.';this.reloadSelected();}); }
  submitDecision(): void { if(!this.selected || !this.decisionReason.trim())return;this.run(this.api.decision(this.selected.id,this.decisionType,this.decisionReason.trim()),v=>this.updated(v)); }
  updateConsent(value:boolean): void { if(!this.selected)return;this.run(this.api.consent(this.selected.id,value),v=>this.updated(v)); }
  reloadSelected(): void { if(!this.selected)return;const id=this.selected.id;this.api.case(id).subscribe({next:v=>this.updated(v),error:e=>this.fail(e)}); }
  trackCase(_:number,item:ScreeningCase):string {return item.id;}
}
