import { Injectable, InjectionToken, inject } from '@angular/core';
import { HttpClient, HttpHeaders } from '@angular/common/http';
export const GJT_API_BASE_URL = new InjectionToken<string>('GJT_API_BASE_URL', {providedIn:'root',factory:()=>''});
@Injectable({providedIn:'root'})
export class JobTrackerApiService {
 private http = inject(HttpClient);
 private base = inject(GJT_API_BASE_URL);
 private token = '';
 setToken(value:string){this.token=value.trim();}
 private options(){return {headers:this.token?new HttpHeaders({Authorization:`Bearer ${this.token}`}):new HttpHeaders()};}
 get<T>(path:string){return this.http.get<T>(this.base+path,this.options());}
 post<T=unknown>(path:string,body:unknown={}){return this.http.post<T>(this.base+path,body,this.options());}
}
