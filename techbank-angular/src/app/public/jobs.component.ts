import { Component, DestroyRef, OnInit, inject, signal, computed } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { PublicVacanciesService, PublicVacancy } from './public-vacancies.service';
@Component({standalone:true,imports:[CommonModule,FormsModule,RouterLink],template:`
<section class="jobs-page"><div class="jobs-intro"><span class="eyebrow">CAREER OPPORTUNITIES</span><h1>Find work that moves you forward.</h1><p>Explore open roles from TechBank Global's recruitment platform.</p></div>
<div class="job-filters"><label>Keywords<input type="search" [ngModel]="query()" (ngModelChange)="query.set($event)" placeholder="Title, company, skill" /></label><label>Location<input type="search" [ngModel]="location()" (ngModelChange)="location.set($event)" placeholder="City or remote" /></label><label>Employment type<select [ngModel]="type()" (ngModelChange)="type.set($event)"><option value="">All types</option><option *ngFor="let t of types()" [value]="t">{{t}}</option></select></label><button type="button" class="btn btn-outline" (click)="clear()">Clear filters</button></div>
<div class="jobs-status" aria-live="polite"><span *ngIf="loading()">Loading vacancies…</span><span *ngIf="!loading() && !error()">{{filtered().length}} role(s) found</span></div>
<div class="jobs-error" role="alert" *ngIf="error()">Unable to load vacancies. Check the FastAPI service and try again. <button type="button" (click)="load()">Retry</button></div>
<div class="job-grid" *ngIf="!loading() && !error()"><article class="job-card" *ngFor="let job of filtered(); trackBy: trackJob"><span class="job-chip">{{job.employmentType || 'Open position'}}</span><h2><a [routerLink]="['/jobs',job.id]">{{job.title}}</a></h2><p>{{job.company}}</p><p class="job-meta">{{job.location}} <span *ngIf="job.workplace">· {{job.workplace}}</span></p><p class="job-summary">{{job.description | slice:0:160}}{{job.description.length>160?'…':''}}</p><a class="job-link" [routerLink]="['/jobs',job.id]">View details →</a></article></div>
<div class="jobs-empty" *ngIf="!loading() && !error() && filtered().length===0">No vacancies match your filters. Try a different keyword or location.</div></section>`})
export class JobsComponent implements OnInit {
 private service=inject(PublicVacanciesService);private destroy=inject(DestroyRef);
 jobs=signal<PublicVacancy[]>([]);loading=signal(true);error=signal(false);query=signal('');location=signal('');type=signal('');
 types=computed(()=>[...new Set(this.jobs().map(j=>j.employmentType).filter(Boolean))].sort());
 filtered=computed(()=>{const q=this.query().trim().toLowerCase(),loc=this.location().trim().toLowerCase(),type=this.type();return this.jobs().filter(j=>(!q||[j.title,j.company,j.description,...j.skills].join(' ').toLowerCase().includes(q))&&(!loc||[j.location,j.workplace].join(' ').toLowerCase().includes(loc))&&(!type||j.employmentType===type));});
 ngOnInit(){this.load();} load(){this.loading.set(true);this.error.set(false);this.service.list().pipe(takeUntilDestroyed(this.destroy)).subscribe({next:jobs=>{this.jobs.set(jobs);this.loading.set(false);},error:()=>{this.error.set(true);this.loading.set(false);}});}
 clear(){this.query.set('');this.location.set('');this.type.set('');}trackJob(_i:number,j:PublicVacancy){return j.id;}
}
