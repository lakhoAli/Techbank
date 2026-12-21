import { Injectable, inject } from '@angular/core';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Observable, catchError, map, throwError } from 'rxjs';

export type ApplicationOutcome = {kind:'submitted'; reference?:string} | {kind:'duplicate'};
export type ApplicationFailure = 'unauthorized'|'duplicate'|'validation'|'unavailable'|'unknown';
export function classifyApplicationError(e: HttpErrorResponse): ApplicationFailure {
  if(e.status===401 || e.status===403) return 'unauthorized';
  if(e.status===409) return 'duplicate';
  if(e.status===400 || e.status===422) return 'validation';
  if(e.status===0 || e.status>=500) return 'unavailable';
  return 'unknown';
}
@Injectable({providedIn:'root'})
export class JobApplicationService {
  private http=inject(HttpClient);
  // Adjust multipart field names after checking the real FastAPI OpenAPI requestBody.
  submit(jobId:string, resume:File, coverLetter:string): Observable<ApplicationOutcome> {
    const body=new FormData();
    body.append('vacancy_id',jobId);
    body.append('resume',resume,resume.name);
    if(coverLetter.trim()) body.append('cover_letter',coverLetter.trim());
    return this.http.post<unknown>('/api/portal/apply',body).pipe(
      map(raw=>{const r=raw && typeof raw==='object' ? raw as Record<string,unknown> : {};
        if(r['already_applied']===true || r['duplicate']===true) return {kind:'duplicate'} as ApplicationOutcome;
        return {kind:'submitted',reference:String(r['application_id']??r['id']??'') || undefined} as ApplicationOutcome;
      }),
      catchError((e:HttpErrorResponse)=>throwError(()=>classifyApplicationError(e)))
    );
  }
  checkSession():Observable<boolean> {
    return this.http.get<unknown>('/api/auth/me').pipe(map(()=>true),catchError((e:HttpErrorResponse)=>{
      if(e.status===401 || e.status===403) return [false];
      return throwError(()=>e);
    }));
  }
}
