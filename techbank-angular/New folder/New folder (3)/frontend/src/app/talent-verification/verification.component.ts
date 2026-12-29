import {Component,inject,OnInit} from '@angular/core';
import {CommonModule} from '@angular/common';
import {FormsModule} from '@angular/forms';
import {HttpClient} from '@angular/common/http';
type Stage='technical'|'english'|'remote_readiness'|'mock_interview';
interface CaseRow{id:string;candidate_id:string;status:string;recruiter_id:string|null;}
@Component({selector:'app-talent-verification',standalone:true,imports:[CommonModule,FormsModule],template:`
<main class="verification"><header><span>TECHBANK GLOBAL</span><h1>Verified Professional Review</h1><p>Evidence-based screening with separate recruiter review and administrator approval.</p></header>
<p role="alert" aria-live="polite">{{message}}</p>
<section><h2>Open candidate verification</h2><label>Candidate ID <input [(ngModel)]="candidateId"></label> <button [disabled]="busy||!candidateId.trim()" (click)="create()">Open case</button></section>
<section><h2>Verification cases</h2><ul><li *ngFor="let c of cases"><b>{{c.candidate_id}}</b> · {{c.status}} <button (click)="select(c)">Review</button></li></ul></section>
<section *ngIf="selected"><h2>Candidate: {{selected.candidate_id}}</h2><p>Case status: <strong>{{selected.status}}</strong></p>
<h3>Assessment evidence</h3><ul><li *ngFor="let e of evidence">{{e.stage}} · {{e.result}} · {{e.notes}}</li></ul>
<div *ngIf="selected.status==='draft'||selected.status==='rejected'"><label>Assessment category<select [(ngModel)]="stage"><option value="technical">Technical evaluation</option><option value="english">English communication</option><option value="remote_readiness">Remote-work readiness</option><option value="mock_interview">Mock interview</option></select></label>
<label>Result<select [(ngModel)]="result"><option value="pass">Pass</option><option value="needs_improvement">Needs improvement</option><option value="fail">Fail</option></select></label>
<label>Evidence reference (optional)<input [(ngModel)]="reference" placeholder="Assessment or session ID"></label>
<label>Human reviewer notes<textarea [(ngModel)]="notes" rows="4"></textarea></label><button [disabled]="busy||notes.length<10" (click)="saveEvidence()">Save evidence</button></div>
<label>Review or decision notes<textarea [(ngModel)]="decisionNotes" rows="4"></textarea></label>
<div class="actions"><button [disabled]="busy||decisionNotes.length<10||!(selected.status==='draft'||selected.status==='rejected')" (click)="act('recruiter-review')">Submit recruiter review</button>
<button [disabled]="busy||decisionNotes.length<10||selected.status!=='reviewed'" (click)="act('approve')">Administrator approve</button>
<button [disabled]="busy||decisionNotes.length<10||selected.status!=='reviewed'" (click)="act('reject')">Administrator reject</button></div>
</section><footer>AI practice scores alone never issue a badge. Approval requires all four reviewed stages and a separate administrator.</footer></main>` ,styles:[`:host{display:block;background:#f4f7fb;min-height:100vh;color:#19324d;font-family:system-ui}.verification{max-width:900px;margin:auto;padding:24px}header{background:#103c60;color:white;padding:30px;border-radius:16px}section{background:white;padding:24px;border:1px solid #dae4ed;border-radius:12px;margin:20px 0}label{display:block;margin:12px 0}input,select,textarea{display:block;max-width:100%;width:100%;padding:10px;border:1px solid #a4b7c8;border-radius:6px;box-sizing:border-box}button{padding:10px 14px;margin:6px;border:1px solid #0b6e89;border-radius:7px;background:#0b6e89;color:white;cursor:pointer}button:disabled{opacity:.45}button:focus-visible{outline:3px solid #1eb8c6}.actions{display:flex;flex-wrap:wrap}li{padding:8px}footer{color:#556575}`]})
export class VerificationComponent implements OnInit {
 private http=inject(HttpClient);candidateId='';cases:CaseRow[]=[];selected?:CaseRow;evidence:{stage:string;result:string;notes:string}[]=[];
 stage:Stage='technical';result='pass';notes='';reference='';decisionNotes='';message='';busy=false;
 ngOnInit(){this.refresh();}
 refresh(){this.http.get<CaseRow[]>('/api/verification/cases').subscribe({next:v=>this.cases=v,error:()=>this.message='Unable to load cases. Staff authentication required.'});}
 create(){this.busy=true;this.http.post<{id:string}>('/api/verification/cases',{candidate_id:this.candidateId}).subscribe({next:()=>{this.busy=false;this.refresh();this.message='Case opened';},error:e=>this.fail(e)});}
 select(c:CaseRow){this.selected=c;this.http.get<{case:CaseRow;evidence:typeof this.evidence}>(`/api/verification/cases/${c.id}`).subscribe({next:v=>{this.selected=v.case;this.evidence=v.evidence;},error:e=>this.fail(e)});}
 saveEvidence(){if(!this.selected)return;this.busy=true;this.http.post(`/api/verification/cases/${this.selected.id}/evidence`,{stage:this.stage,result:this.result,notes:this.notes,source_reference:this.reference||null}).subscribe({next:()=>{this.busy=false;this.select(this.selected!);this.message='Evidence saved';},error:e=>this.fail(e)});}
 act(action:string){if(!this.selected)return;this.busy=true;this.http.post(`/api/verification/cases/${this.selected.id}/${action}`,{notes:this.decisionNotes}).subscribe({next:()=>{this.busy=false;this.message='Decision recorded';this.refresh();this.select(this.selected!);},error:e=>this.fail(e)});}
 fail(e:any){this.busy=false;this.message=e.error?.detail||'Request failed';}
}
