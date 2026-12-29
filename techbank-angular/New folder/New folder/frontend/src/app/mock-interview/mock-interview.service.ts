import { Injectable, inject } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable } from 'rxjs';

export interface Category { id: number; name: string; }
export interface Question { question_id: number; position: number; question: string; topic: string; difficulty: string; answer: string | null; feedback: {score: number|null; method: string}|null; }
export interface Session { id: string; status: string; started_at: string; duration_minutes: number; expired: boolean; questions: Question[]; }
export interface Progress { summary: {sessions:number; answered:number; unique_questions:number; completed:number}; recent: {id:string;status:string;started_at:string;questions:number;answered:number}[]; }
@Injectable({providedIn:'root'})
export class MockInterviewService {
  private http = inject(HttpClient);
  // Adjust to existing environment.apiUrl or proxy; existing auth interceptor must attach Bearer token.
  private base = '/api/interview';
  categories(): Observable<Category[]> { return this.http.get<Category[]>(`${this.base}/categories`); }
  questions(filters: {category_id?:number;difficulty?:string;search?:string;offset?:number}) {
    let params = new HttpParams();
    Object.entries(filters).forEach(([k,v]) => { if (v !== undefined && v !== '') params=params.set(k,String(v)); });
    return this.http.get<{total:number;items:{id:number;topic:string;difficulty:string;question:string}[]}>(`${this.base}/questions`,{params});
  }
  progress(): Observable<Progress> { return this.http.get<Progress>(`${this.base}/progress`); }
  start(input: {category_id?:number;difficulty?:string;question_count:number;duration_minutes:number}) { return this.http.post<{id:string}>(`${this.base}/sessions`,input); }
  session(id:string): Observable<Session> { return this.http.get<Session>(`${this.base}/sessions/${id}`); }
  answer(id:string,qid:number,answer:string) { return this.http.post(`${this.base}/sessions/${id}/questions/${qid}/answer`,{answer}); }
  complete(id:string) { return this.http.post(`${this.base}/sessions/${id}/complete`,{}); }
  results(id:string) { return this.http.get<{items:{position:number;question:string;answer:string|null;model_answer:string;feedback:{score:number|null;strengths:string;improvements:string;method:string}|null}[]}>(`${this.base}/sessions/${id}/results`); }
}
// Phase 2 methods are exposed by AdvancedInterviewService below.
@Injectable({providedIn:'root'})
export class AdvancedInterviewService {
 private http=inject(HttpClient); private base='/api/interview/advanced';
 createProfile(v:{target_role:string;job_description:string;resume_excerpt:string}) {return this.http.post<{id:string}>(`${this.base}/profiles`,v);}
 generate(profile_id:string){return this.http.post<{questions:{question:string;expected_answer_points:string[]}[]}>(`${this.base}/questions`,{profile_id});}
 followup(profile_id:string,question:string,candidate_answer:string){return this.http.post<{follow_up:string;reason:string}>(`${this.base}/follow-up`,{profile_id,question,candidate_answer});}
 coach(profile_id:string,question:string,candidate_answer:string){return this.http.post<{strengths:string[];weaknesses:string[];improved_answer:string;practice_actions:string[]}>(`${this.base}/coaching`,{profile_id,question,candidate_answer});}
 readiness(){return this.http.get<{sessions:number;answers_submitted:number;ai_graded_answers:number;average_ai_score:number|null;readiness_label:string;recommendations:string[]}>(`${this.base}/readiness`);}
}
