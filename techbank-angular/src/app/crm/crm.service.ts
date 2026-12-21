import { Injectable, inject } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';

export interface Client {id:number;name:string;industry:string;location:string;website:string;contact_name:string;contact_email:string;contact_phone:string;status:string;notes:string}
export interface Contact {id:number;client_id:number;name:string;title:string;email:string;phone:string;is_primary:boolean;notes:string}
export interface Opportunity {id:number;client_id:number;title:string;estimated_value:number;currency:string;stage:string;expected_close_date:string;owner:string;notes:string}
export interface Contract {id:number;client_id:number;reference:string;title:string;type:string;start_date:string;end_date:string;fee_type:string;fee_value:number;currency:string;status:string;notes:string}
export interface Activity {id:number;client_id:number;type:string;subject:string;description:string;occurred_at:string;created_by:string}
export type CrmEntity = 'contacts'|'opportunities'|'contracts'|'activities';

@Injectable({providedIn:'root'})
export class CrmService {
 private http=inject(HttpClient);
 private base='/api/recruitment';
 clients(search=''){return this.http.get<Client[]>(`${this.base}/clients`,{params:new HttpParams().set('search',search)})}
 clientUpdate(id:number,payload:Partial<Client>){return this.http.patch<Client>(`${this.base}/clients/${id}`,payload)}
 clientCreate(payload:Partial<Client>){return this.http.post<Client>(`${this.base}/clients`,payload)}
 clientDelete(id:number){return this.http.delete<void>(`${this.base}/clients/${id}`)}
 // Phase 1 CRM endpoints are proposed contracts, not present in the supplied FastAPI OpenAPI schema.
 list<T>(entity:CrmEntity,clientId:number){return this.http.get<T[]>(`${this.base}/clients/${clientId}/${entity}`)}
 create<T>(entity:CrmEntity,clientId:number,payload:unknown){return this.http.post<T>(`${this.base}/clients/${clientId}/${entity}`,payload)}
 update<T>(entity:CrmEntity,clientId:number,id:number,payload:unknown){return this.http.patch<T>(`${this.base}/clients/${clientId}/${entity}/${id}`,payload)}
 delete(entity:CrmEntity,clientId:number,id:number){return this.http.delete<void>(`${this.base}/clients/${clientId}/${entity}/${id}`)}
 overview(clientId:number){return this.http.get<Record<string,unknown>>(`${this.base}/clients/${clientId}/overview`)}
}
