import { CommonModule } from '@angular/common';
import { Component, Input, OnChanges, SimpleChanges, inject } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { finalize } from 'rxjs';

type Mode = 'interviewer' | 'jd';
interface Message {role:'assistant'|'candidate';text:string;time:Date}
interface Assessment {question:string;answer:string;feedback:string;relevance:number;clarity:number;examples:number;depth:number;createdAt:Date}
@Component({selector:'app-interview-chat',standalone:true,imports:[CommonModule,FormsModule],templateUrl:'./interview-chat.component.html',styleUrl:'./interview-chat.component.css'})
export class InterviewChatComponent implements OnChanges {
 @Input() jobId='';
 private http=inject(HttpClient);
 mode:Mode='interviewer';draft='';busy=false;error='';messages:Message[]=[];
 assessments:Assessment[]=[];feedbackBusy=false;feedbackError='';feedbackText='';feedbackAnswer='';feedbackQuestion='';
 relevance=0;clarity=0;examples=0;depth=0;
 ngOnChanges(changes:SimpleChanges){if(changes['jobId'])this.reset()}
 setMode(value:Mode){if(this.busy||this.feedbackBusy)return;this.mode=value;this.reset()}
 reset(){this.messages=[];this.draft='';this.error='';this.feedbackError='';this.feedbackText='';this.feedbackAnswer='';this.feedbackQuestion='';this.assessments=[];this.relevance=0;this.clarity=0;this.examples=0;this.depth=0}
 send(){const text=this.draft.trim();if(!this.jobId||!text||this.busy)return;
  this.messages.push({role:'candidate',text,time:new Date()});this.draft='';this.error='';this.busy=true;
  this.http.post<unknown>(`/api/jobs/${encodeURIComponent(this.jobId)}/chat`,{message:text,mode:this.mode})
   .pipe(finalize(()=>this.busy=false)).subscribe({next:response=>{
     const answer=this.readAnswer(response);
     if(answer)this.messages.push({role:'assistant',text:answer,time:new Date()});
     else this.error='The server responded, but no readable reply was found. Check the /chat response format.';
   },error:(e:HttpErrorResponse)=>{this.error=this.describeError(e)}})
 }
 private readAnswer(response:unknown):string {
  if(typeof response==='string')return response;
  if(!response||typeof response!=='object'||Array.isArray(response))return '';
  const obj=response as Record<string,unknown>;
  for(const key of ['reply','response','answer','message','content','assistant_message','assistant_response']){
   const value=obj[key];if(typeof value==='string'&&value.trim())return value;
   if(value&&typeof value==='object'&&!Array.isArray(value)){
    const nested=value as Record<string,unknown>;if(typeof nested['content']==='string')return nested['content'];
   }
  }
  return '';
 }
 private describeError(e:HttpErrorResponse):string {return typeof e.error?.detail==='string'?e.error.detail:e.status===401?'Please sign in again.':e.status===0?'Cannot reach FastAPI. Make sure it is running on port 8000.':'The interview assistant could not respond. Please retry.'}
 onKeydown(event:KeyboardEvent){if(event.key==='Enter'&&!event.shiftKey){event.preventDefault();this.send()}}
 get lastQuestion(){return [...this.messages].reverse().find(m=>m.role==='assistant')?.text||''}
 get lastAnswer(){return [...this.messages].reverse().find(m=>m.role==='candidate')?.text||''}
 prepareFeedback(){this.feedbackQuestion=this.lastQuestion;this.feedbackAnswer=this.lastAnswer;this.feedbackText='';this.feedbackError=''}
 requestFeedback(){if(!this.jobId||!this.feedbackAnswer.trim()||this.feedbackBusy)return;
  this.feedbackBusy=true;this.feedbackError='';this.feedbackText='';
  const prompt=`You are a supportive mock interview coach. Evaluate ONLY this practice answer for the selected job. Interview question/context: ${this.feedbackQuestion || '(not provided)'}\nCandidate practice answer: ${this.feedbackAnswer}\nGive concise constructive feedback in sections: Strengths, Improvements, Suggested stronger answer. Do not invent the candidate's experience, do not claim to have assessed speaking or nonverbal communication, and do not make a hiring decision. This is coaching, not a hiring score.`;
  this.http.post<unknown>(`/api/jobs/${encodeURIComponent(this.jobId)}/chat`,{message:prompt,mode:'interviewer'})
   .pipe(finalize(()=>this.feedbackBusy=false)).subscribe({next:result=>{this.feedbackText=this.readAnswer(result);if(!this.feedbackText)this.feedbackError='The API did not return readable coaching feedback.'},error:e=>this.feedbackError=this.describeError(e)});
 }
 get selfScore(){return this.relevance+this.clarity+this.examples+this.depth}
 get averageScore(){if(!this.assessments.length)return 0;return this.assessments.reduce((sum,a)=>sum+a.relevance+a.clarity+a.examples+a.depth,0)/this.assessments.length}
 saveAssessment(){if(!this.feedbackAnswer.trim())return;this.assessments.push({question:this.feedbackQuestion,answer:this.feedbackAnswer,feedback:this.feedbackText,relevance:this.relevance,clarity:this.clarity,examples:this.examples,depth:this.depth,createdAt:new Date()});this.feedbackText='';this.feedbackAnswer='';this.feedbackQuestion='';this.relevance=this.clarity=this.examples=this.depth=0}
 downloadReport(){const report={job_id:this.jobId,assessment_type:'candidate_self_assessment_with_optional_ai_coaching',scale:'four criteria each 0-5, maximum 20',assessments:this.assessments,average_self_score:this.averageScore};const blob=new Blob([JSON.stringify(report,null,2)],{type:'application/json'});const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download='techbank-interview-practice-report.json';a.click();URL.revokeObjectURL(url)}
}
