import { CommonModule } from '@angular/common';
import { Component, OnInit, inject } from '@angular/core';
import { Router, RouterLink } from '@angular/router';
import { HttpErrorResponse } from '@angular/common/http';
import { AuthService } from '../core/auth.service';
import { RecruitmentOverviewService, OverviewResponse } from './recruitment-overview.service';

type Stat={label:string;value:string};
type Stage={name:string;count:number};
@Component({selector:'app-recruiter-dashboard',standalone:true,imports:[CommonModule,RouterLink],templateUrl:'./dashboard.component.html',styleUrl:'./dashboard.component.css'})
export class DashboardComponent implements OnInit {
 readonly auth=inject(AuthService);
 private readonly api=inject(RecruitmentOverviewService);
 private readonly router=inject(Router);
 loading=true;error='';raw:OverviewResponse|null=null;
 stats:Stat[]=[];stages:Stage[]=[];details:{label:string;value:string}[]=[];
 ngOnInit(){this.refresh()}
 refresh(){this.loading=true;this.error='';this.api.getOverview().subscribe({next:data=>{this.raw=data;this.mapOverview(data);this.loading=false},error:(e:HttpErrorResponse)=>{this.loading=false;this.error=e.status===401?'Session expired. Please sign in again.':e.status===403?'Your account cannot access recruitment statistics.':'Could not load recruitment overview. Verify that FastAPI is running on port 8000.';if(e.status===401){this.auth.logout()}}})}
 private mapOverview(data:OverviewResponse){
  // FastAPI's OpenAPI response schema is unspecified; only render actual returned values.
  const source=this.asRecord(data);
  const nested=this.asRecord(source['stats'] ?? source['summary'] ?? source['counts']);
  const fields={...source,...nested};
  const known:[string,string[]][]=[['Candidates',['total_candidates','candidates_count','candidate_count','candidates']],['Open roles',['open_vacancies','open_roles','active_jobs','total_vacancies','vacancies']],['Clients',['total_clients','clients_count','clients']],['Hires',['total_hires','hires_count','hired']]];
  this.stats=known.map(([label,keys])=>({label,value:this.pickNumber(fields,keys)})).filter(s=>s.value!=='—');
  const pipeline=source['pipeline']??source['pipeline_stats']??source['stages']??source['pipeline_counts'];
  const stages:Stage[]=[];
  if(Array.isArray(pipeline))for(const item of pipeline){const row=this.asRecord(item);const name=row['stage']??row['name'];const count=row['count']??row['total']??row['value'];if(typeof name==='string'&&typeof count==='number')stages.push({name,count});}
  else if(pipeline&&typeof pipeline==='object')for(const [name,count] of Object.entries(this.asRecord(pipeline))){if(typeof count==='number')stages.push({name,count});}
  this.stages=stages;
  this.details=Object.entries(fields).filter(([key,value])=>typeof value==='number'&&!known.some(([,keys])=>keys.includes(key))).slice(0,12).map(([label,value])=>({label:label.replace(/_/g,' '),value:String(value)}));
 }
 private asRecord(value:unknown):OverviewResponse{return value!==null&&typeof value==='object'&&!Array.isArray(value)?value as OverviewResponse:{}}
 private pickNumber(source:OverviewResponse,keys:string[]):string{for(const key of keys){const value=source[key];if(typeof value==='number')return value.toLocaleString();}return '—'}
 barWidth(stage:Stage):number{const max=Math.max(1,...this.stages.map(s=>s.count));return Math.max(0,Math.min(100,stage.count/max*100))}
 logout(){this.auth.logout();void this.router.navigateByUrl('/login')}
}
