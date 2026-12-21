import { Component, DestroyRef, OnInit, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { JobApplicationService, ApplicationFailure } from './job-application.service';
import { PublicVacanciesService, PublicVacancy } from './public-vacancies.service';

@Component({standalone:true,imports:[CommonModule,FormsModule,RouterLink],template:`
<section class="apply-page"><a [routerLink]="['/jobs',jobId]">← Back to job details</a>
<div *ngIf="checking()" role="status">Checking your candidate session…</div>
<div *ngIf="sessionError()" class="apply-alert" role="alert">Session check failed. Please retry. <button type="button" (click)="verify()">Retry</button></div>
<div *ngIf="!checking() && !sessionError() && !signedIn()" class="apply-panel"><h1>Sign in to apply</h1><p>Sign in with your candidate account to continue your application.</p><a class="btn btn-primary" [routerLink]="['/login']" [queryParams]="{returnUrl:returnUrl}">Sign in</a> <a routerLink="/register" [queryParams]="{returnUrl:returnUrl}">Create account</a><p>After login, return to this page to finish applying.</p></div>
<ng-container *ngIf="!checking() && signedIn()"><h1>Apply for {{job()?.title || 'this vacancy'}}</h1><p *ngIf="job()">{{job()?.company}} · {{job()?.location}}</p>
<div class="apply-alert" role="alert" *ngIf="loadError()">Unable to verify this vacancy. <button type="button" (click)="loadJob()">Retry</button></div>
<div class="apply-panel" *ngIf="!submitted() && !duplicate() && !loadError() && job()"><form (ngSubmit)="submit()" #form="ngForm">
<label for="resume">Resume (PDF, DOCX or TXT, maximum 5 MB)</label><input id="resume" type="file" accept=".pdf,.docx,.txt" (change)="onFile($event)" required />
<p class="apply-help" *ngIf="resume()">Selected: {{resume()?.name}}</p>
<label for="cover">Cover letter (optional, up to 2000 characters)</label><textarea id="cover" name="cover" [(ngModel)]="coverLetter" maxlength="2000" rows="5"></textarea>
<div class="apply-alert" role="alert" *ngIf="message()">{{message()}}</div>
<button class="btn btn-primary" type="submit" [disabled]="sending() || !resume()">{{sending()?'Submitting…':'Submit application'}}</button></form></div>
<div class="apply-panel" *ngIf="submitted()" role="status"><h2>Application received</h2><p>Your submission was acknowledged by the recruitment API.</p><p *ngIf="reference()">Reference: {{reference()}}</p><a routerLink="/candidate">Go to candidate portal</a></div>
<div class="apply-panel" *ngIf="duplicate()" role="status"><h2>Application already exists</h2><p>You appear to have already applied for this vacancy. No new application was submitted.</p><a routerLink="/candidate">Review your applications</a></div>
</ng-container></section>`})
export class JobApplyComponent implements OnInit {
 private route=inject(ActivatedRoute);private router=inject(Router);private api=inject(JobApplicationService);private vacancies=inject(PublicVacanciesService);private destroy=inject(DestroyRef);
 jobId=this.route.snapshot.paramMap.get('id')??'';
 returnUrl='/jobs/'+encodeURIComponent(this.jobId)+'/apply';
 checking=signal(true);sessionError=signal(false);signedIn=signal(false);job=signal<PublicVacancy|null>(null);loadError=signal(false);
 resume=signal<File|null>(null);coverLetter='';sending=signal(false);message=signal('');submitted=signal(false);duplicate=signal(false);reference=signal('');
 ngOnInit(){this.verify();this.loadJob();}
 verify(){this.checking.set(true);this.sessionError.set(false);this.api.checkSession().pipe(takeUntilDestroyed(this.destroy)).subscribe({next:ok=>{this.signedIn.set(ok);this.checking.set(false);},error:()=>{this.sessionError.set(true);this.checking.set(false);}});}
 loadJob(){this.loadError.set(false);this.vacancies.list().pipe(takeUntilDestroyed(this.destroy)).subscribe({next:jobs=>{const job=jobs.find(j=>j.id===this.jobId)??null;this.job.set(job);if(!job)this.loadError.set(true);},error:()=>this.loadError.set(true)});}
 onFile(event:Event){this.message.set('');const input=event.target as HTMLInputElement;const f=input.files?.[0]??null;
  if(!f){this.resume.set(null);return;}
  const ext=f.name.split('.').pop()?.toLowerCase();if(!['pdf','docx','txt'].includes(ext??'')||f.size===0||f.size>5*1024*1024){this.resume.set(null);input.value='';this.message.set('Choose a nonempty PDF, DOCX or TXT file of 5 MB or less.');return;}
  this.resume.set(f);
 }
 submit(){const f=this.resume();if(!f||this.sending()||!this.job())return;
  this.sending.set(true);this.message.set('');this.api.submit(this.jobId,f,this.coverLetter).pipe(takeUntilDestroyed(this.destroy)).subscribe({next:r=>{this.sending.set(false);if(r.kind==='duplicate')this.duplicate.set(true);else{this.submitted.set(true);this.reference.set(r.reference??'');}},error:(e:ApplicationFailure)=>{this.sending.set(false);switch(e){case 'duplicate':this.duplicate.set(true);break;case 'unauthorized':this.signedIn.set(false);this.message.set('Your session expired. Sign in again.');break;case 'validation':this.message.set('Application rejected by the API. Check required fields and file format.');break;case 'unavailable':this.message.set('The server could not confirm submission. Check your application history before retrying to avoid duplicates.');break;default:this.message.set('Unable to confirm application. Check your application history before retrying.');}}});
 }
}
