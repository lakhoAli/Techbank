import { Injectable, inject, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable, tap, catchError, of, map } from 'rxjs';
export interface User {id:number;name:string;email:string;role:'candidate'|'recruiter'|'admin';status:string;candidate_id?:number|null;created_at?:string}
export interface TokenResponse {token:string;user:User}
export interface RegisterRequest {name:string;email:string;password:string;role:'candidate'|'recruiter'}
@Injectable({providedIn:'root'})
export class AuthService {
 private http=inject(HttpClient);
 readonly user=signal<User|null>(null);
 private token:string|null=null;
 constructor(){this.token=sessionStorage.getItem('techbank_token')}
 getToken(){return this.token}
 login(email:string,password:string){return this.http.post<TokenResponse>('/api/auth/login',{email,password}).pipe(tap(result=>{this.token=result.token;sessionStorage.setItem('techbank_token',result.token);this.user.set(result.user)}))}
 register(input:RegisterRequest){return this.http.post<unknown>('/api/auth/register',input)}
 restore():Observable<boolean>{if(!this.token)return of(false);return this.http.get<User>('/api/auth/me').pipe(map(user=>{if(user.status!=='Active'){this.logout();return false}this.user.set(user);return true}),catchError(()=>{this.logout();return of(false)}))}
 logout(){this.token=null;sessionStorage.removeItem('techbank_token');this.user.set(null)}
}
