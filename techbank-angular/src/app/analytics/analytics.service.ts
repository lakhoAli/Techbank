import {Injectable,inject} from '@angular/core';
import {HttpClient,HttpParams} from '@angular/common/http';
export interface Overview {metrics:Record<string,number|null>;note:string}
export interface Funnel {available:boolean;stages:{stage:string;count:number}[];reason?:string}
export interface HireTime {available:boolean;average_days:number|null;sample_size:number;caveat?:string;reason?:string}
export interface Utilization {available:boolean;assignments:{assignment_id:number;worked_hours:number;billable_hours:number;billable_share_percent:number|null}[];caveat?:string;reason?:string}
export interface Revenue {available:boolean;currencies:{currency:string;invoiced:string;received:string;outstanding:string;invoice_count:number}[];reason?:string;note?:string}
export interface ClientRevenue {available:boolean;clients:{client_id:number;currency:string;invoiced_revenue:string;profit:null;margin_percent:null}[];reason?:string}
export interface RecruiterPerformance {available:boolean;recruiters:unknown[];reason?:string}
@Injectable({providedIn:'root'})
export class AnalyticsService {
 private http=inject(HttpClient);private base='/api/analytics';
 overview(){return this.http.get<Overview>(this.base+'/overview')}
 funnel(){return this.http.get<Funnel>(this.base+'/funnel')}
 timeToHire(){return this.http.get<HireTime>(this.base+'/time-to-hire')}
 recruiterPerformance(){return this.http.get<RecruiterPerformance>(this.base+'/recruiter-performance')}
 utilization(start:string,end:string){return this.http.get<Utilization>(this.base+'/utilization',{params:new HttpParams().set('start',start).set('end',end)})}
 revenue(){return this.http.get<Revenue>(this.base+'/revenue')}
 clientProfitability(){return this.http.get<ClientRevenue>(this.base+'/client-profitability')}
}
