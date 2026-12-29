import {Component,inject,OnInit} from '@angular/core';
import {CommonModule} from '@angular/common';
import {FormsModule} from '@angular/forms';
import {HttpClient} from '@angular/common/http';
interface Assessment{id:string;candidate_id:string;vacancy_id:string;title:string;status:string;notes:string;session_id:string|null;}
@Component({selector:'app-recruiter-assessments',standalone:true,imports:[CommonModule,FormsModule],template:`
<main style="max-width:1000px;margin:2rem auto;padding:1.5rem;font-family:system-ui"><h1>Recruiter Interview Assessments</h1>
<p>Assign an assessment to a candidate, review submitted answers and compare practice results by vacancy.</p>
<div><label>Candidate ID <input [(ngModel)]="candidateId"></label> <label>Vacancy ID <input [(ngModel)]="vacancyId"></label>
<label>Assessment title <input [(ngModel)]="title"></label> <label>Completed session ID (optional) <input [(ngModel)]="sessionId"></label>
<button [disabled]="busy||!candidateId||!vacancyId||title.length<3" (click)="assign()">Assign assessment</button></div>
<p role="alert">{{message}}</p><h2>My assignments</h2><ul><li *ngFor="let a of assessments"><b>{{a.title}}</b> · {{a.candidate_id}} · {{a.vacancy_id}} · {{a.status}}
<button (click)="select(a)">Review</button></li></ul>
<section *ngIf="selected"><h2>Assessment review</h2><label>Recruiter notes<textarea rows="5" style="display:block;width:100%" [(ngModel)]="notes"></textarea></label>
<button [disabled]="busy||!notes.trim()" (click)="saveReview()">Save review</button><button (click)="report()">Generate assessment report</button>
<div *ngIf="reportData"><h3>Candidate answers</h3><article *ngFor="let r of reportData.answers"><h4>{{r.question}}</h4><p>{{r.answer||'Not answered'}}</p><pre style="white-space:pre-wrap">{{r.feedback|json}}</pre></article></div></section>
<h2>Compare candidates by vacancy</h2><input [(ngModel)]="compareVacancy" placeholder="Vacancy ID"><button (click)="compare()">Compare</button>
<ul><li *ngFor="let c of comparisons">{{c.candidate_id}} · {{c.answered}} answered · AI practice average: {{c.avg_practice_score??'Not graded'}}</li></ul>
<small>AI practice scores are not verified competence or hiring decisions. Recruiters must independently review assessment evidence.</small>
</main>`})
export class RecruiterAssessmentsComponent implements OnInit {
 private http=inject(HttpClient);candidateId='';vacancyId='';title='';sessionId='';message='';busy=false;assessments:Assessment[]=[];selected?:Assessment;notes='';reportData?:{answers:{question:string;answer:string|null;feedback:unknown}[]};compareVacancy='';comparisons:{candidate_id:string;answered:number;avg_practice_score:number|null}[]=[];
 ngOnInit(){this.refresh();}
 refresh(){this.http.get<Assessment[]>('/api/interview/recruiter/assessments').subscribe({next:v=>this.assessments=v,error:()=>this.message='Could not load assessments'});}
 assign(){this.busy=true;this.http.post('/api/interview/recruiter/assessments',{candidate_id:this.candidateId,vacancy_id:this.vacancyId,title:this.title,session_id:this.sessionId||null}).subscribe({next:()=>{this.busy=false;this.message='Assessment assigned';this.refresh();},error:e=>{this.busy=false;this.message=e.error?.detail||'Assignment failed';}});}
 select(a:Assessment){this.selected=a;this.notes=a.notes;this.reportData=undefined;}
 saveReview(){if(!this.selected)return;this.busy=true;this.http.post(`/api/interview/recruiter/assessments/${this.selected.id}/review`,{notes:this.notes,status:'reviewed'}).subscribe({next:()=>{this.busy=false;this.message='Review saved';this.refresh();},error:()=>{this.busy=false;this.message='Review failed';}});}
 report(){if(!this.selected)return;this.http.get<{answers:{question:string;answer:string|null;feedback:unknown}[]}>(`/api/interview/recruiter/assessments/${this.selected.id}/report`).subscribe({next:v=>this.reportData=v,error:()=>this.message='Report failed'});}
 compare(){if(!this.compareVacancy)return;this.http.get<typeof this.comparisons>(`/api/interview/recruiter/assessments/compare/by-vacancy/${encodeURIComponent(this.compareVacancy)}`).subscribe({next:v=>this.comparisons=v,error:()=>this.message='Comparison failed'});}
}
