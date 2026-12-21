import { Injectable, inject } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable } from 'rxjs';
export interface TalentProfile { talent_id:string;title:string;skills:string[];experience_years:number;timezone:string;availability:string;summary:string;verification:string; }
export interface TalentSearch {items:TalentProfile[];total:number;}
export interface Shortlist {id:string;talent_id:string;title:string;status:string;created_at:string;}
export interface ProfileInput {title:string;skills:string[];experience_years:number;timezone:string;availability:string;summary:string;}
@Injectable({providedIn:'root'})
export class MarketplaceService {
  private readonly http=inject(HttpClient); private readonly base='/api/marketplace';
  search(filters:{q?:string;skill?:string;min_experience?:number;limit?:number;offset?:number}):Observable<TalentSearch> {
    let params=new HttpParams(); Object.entries(filters).forEach(([k,v])=>{if(v!==undefined && v!==null && String(v).trim()!=='')params=params.set(k,String(v));});
    return this.http.get<TalentSearch>(`${this.base}/talent`,{params});
  }
  detail(id:string):Observable<TalentProfile>{return this.http.get<TalentProfile>(`${this.base}/talent/${encodeURIComponent(id)}`);}
  shortlists():Observable<Shortlist[]>{return this.http.get<Shortlist[]>(`${this.base}/shortlists`);}
  shortlist(id:string):Observable<{id:string;talent_id:string;status:string}>{return this.http.post<{id:string;talent_id:string;status:string}>(`${this.base}/shortlists/${encodeURIComponent(id)}`,{});}
  remove(id:string):Observable<void>{return this.http.delete<void>(`${this.base}/shortlists/${encodeURIComponent(id)}`);}
  saveProfile(id:string,profile:ProfileInput):Observable<{saved:boolean;visible_to_employers:boolean}>{return this.http.put<{saved:boolean;visible_to_employers:boolean}>(`${this.base}/profiles/${encodeURIComponent(id)}`,profile);}
  registerEmployer(employer_id:string,company_name:string):Observable<unknown>{return this.http.post(`${this.base}/employers`,{employer_id,company_name});}
  verifyEmployer(id:string,verified:boolean):Observable<unknown>{return this.http.patch(`${this.base}/employers/${encodeURIComponent(id)}/verification`,{verified});}
}
