import { Injectable, signal } from '@angular/core';
import { HttpClient, HttpHeaders } from '@angular/common/http';
import { Observable } from 'rxjs';
import { Job, Candidate, Match, ApprovalEvent, OutboxMetrics } from '../models';
@Injectable({providedIn:'root'}) export class ApiService {
  private readonly base='/api';
  readonly adminUser=signal(''); private adminPassword='';
  constructor(private http:HttpClient){}
  login(user:string,password:string):void {this.adminUser.set(user.trim());this.adminPassword=password;}
  logout():void {this.adminUser.set('');this.adminPassword='';}
  private options(){return {headers:new HttpHeaders({Authorization:'Basic '+btoa(this.adminUser()+':'+this.adminPassword)})};}
  jobs():Observable<Job[]>{return this.http.get<Job[]>(this.base+'/jobs');}
  job(id:string):Observable<Job>{return this.http.get<Job>(this.base+'/jobs/'+encodeURIComponent(id));}
  review():Observable<Job[]>{return this.http.get<Job[]>(this.base+'/admin/jobs/review',this.options());}
  action(id:string,action:'approve'|'publish'|'unpublish'):Observable<Job>{return this.http.post<Job>(this.base+'/admin/jobs/'+encodeURIComponent(id)+'/'+action,{},this.options());}
  reject(id:string,reason:string):Observable<Job>{return this.http.post<Job>(this.base+'/admin/jobs/'+encodeURIComponent(id)+'/reject',{reason},this.options());}
  history(id:string):Observable<ApprovalEvent[]>{return this.http.get<ApprovalEvent[]>(this.base+'/admin/jobs/'+encodeURIComponent(id)+'/history',this.options());}
  createJob(job:Partial<Job>):Observable<Job>{return this.http.post<Job>(this.base+'/admin/jobs',job,this.options());}
  createCandidate(candidate:Candidate):Observable<Candidate>{return this.http.post<Candidate>(this.base+'/candidates',candidate,this.options());}
  matches(id:string):Observable<Match[]>{return this.http.get<Match[]>(this.base+'/candidates/'+encodeURIComponent(id)+'/matches',this.options());}
  metrics():Observable<OutboxMetrics>{return this.http.get<OutboxMetrics>(this.base+'/admin/whatsapp/outbox/metrics',this.options());}
  reconciliation():Observable<Record<string,unknown>[]>{return this.http.get<Record<string,unknown>[]>(this.base+'/admin/whatsapp/outbox/reconciliation',this.options());}
  queueWhatsApp(candidateId:string,jobId:string):Observable<unknown>{return this.http.post(this.base+'/admin/whatsapp/queue',{}, {...this.options(),params:{candidateId,jobId}});}
}
