import { Injectable,inject } from '@angular/core';
import { HttpClient,HttpParams } from '@angular/common/http';
export interface Candidate {id:number;name:string;email:string;phone:string;location:string;current_title:string;years_experience:number|null;skills:string[];status:string;notes:string}
export interface Client {id:number;name:string;industry:string;location:string;contact_name:string;contact_email:string;status:string}
export interface Vacancy {id:number;client_id:number;client_name:string;title:string;description:string;location:string;country:string;work_type:string;required_skills:string[];nice_skills:string[];status:string}
export interface PipelineEntry {id:number;candidate_id:number;vacancy_id:number;candidate_name:string;vacancy_title:string;client_name:string;stage:string;match_score:number|null;interview_date:string|null;notes:string}
export interface CandidateEvaluation {match_score:number;matched_skills:string[];missing_skills:string[];recommendation:string;verdict:string;resume_score:number;matching_jobs:number;interview_readiness:number}
@Injectable({providedIn:'root'}) export class RecruitmentService {
 private http=inject(HttpClient);private base='/api/recruitment';
 list<T>(kind:string,query=''){return this.http.get<T[]>(`${this.base}/${kind}`,{params:query?new HttpParams().set('search',query):undefined})}
 create<T>(kind:string,body:unknown){return this.http.post<T>(`${this.base}/${kind}`,body)}
 update<T>(kind:string,id:number,body:unknown){return this.http.patch<T>(`${this.base}/${kind}/${id}`,body)}
 remove(kind:string,id:number){return this.http.delete<void>(`${this.base}/${kind}/${id}`)}
 evaluate(candidateId:number,vacancyId:number){return this.http.post<CandidateEvaluation>(`${this.base}/candidates/${candidateId}/evaluate/${vacancyId}`,{})}
 uploadResume(id:number,file:File){const body=new FormData();body.append('file',file);return this.http.post<unknown>(`${this.base}/candidates/${id}/resume`,body)}
}
