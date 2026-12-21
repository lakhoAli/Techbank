import { CommonModule } from '@angular/common';
import { Component, Input, Output, EventEmitter } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { HttpClient } from '@angular/common/http';

interface MatchAnalysis {match_score:number;matching_skills?:string[];missing_skills?:string[];score_breakdown?:Record<string,number>;reasons_for_recommendation?:string[];recommendation?:string;analysis_mode?:string}
interface OptimizedResume {professional_summary?:string;core_competencies?:string[];technical_skills?:string[];key_achievements?:string[];project_highlights?:string[]}
interface ResumeReport {ats_match_percentage?:number;before_summary?:string;after_summary?:string;added_keywords?:string[];missing_skills?:string[];suggested_improvements?:string[];optimized_resume?:OptimizedResume;analysis_mode?:string}
interface InterviewQuestion {question:string;suggested_answer?:string}
interface InterviewPrep {technical_questions?:InterviewQuestion[];system_design_questions?:InterviewQuestion[];behavioral_questions?:InterviewQuestion[];architecture_leadership_questions?:InterviewQuestion[];analysis_mode?:string}
interface CoverLetter {content:string;tone?:string}
interface Job {id:string;title:string;company:string;location:string}
@Component({selector:'app-career-insights',standalone:true,imports:[CommonModule,FormsModule],templateUrl:'./insights.component.html',styleUrl:'./insights.component.css'})
export class InsightsComponent {
 @Input() set jobId(value:string){if(value && value!==this.selectedJob){this.selectedJob=value;this.loadJob()}}
 @Output() selectJobs=new EventEmitter<void>();
 selectedJob='';job:Job|null=null;active:'match'|'resume'|'interview'|'letter'='match';busy=false;error='';message='';tone='formal';
 match:MatchAnalysis|null=null;resume:ResumeReport|null=null;interview:InterviewPrep|null=null;letter:CoverLetter|null=null;
 constructor(private http:HttpClient){}
 private url(action:string){return `/api/jobs/${encodeURIComponent(this.selectedJob)}/${action}`}
 loadJob(){this.http.get<Job>(`/api/jobs/${encodeURIComponent(this.selectedJob)}`).subscribe({next:job=>this.job=job,error:()=>{this.job=null}})}
 run(action:'match'|'resume'|'interview'|'letter'|'pack'){
  if(!this.selectedJob)return;this.busy=true;this.error='';this.message='';
  const endpoint=action==='letter'?'cover-letter':action;
  const body=action==='letter'?{tone:this.tone}:action==='pack'?{}:{refresh:false};
  this.http.post<unknown>(this.url(endpoint),body).subscribe({next:result=>{
   this.busy=false;
   if(action==='match'){this.match=result as MatchAnalysis;this.active='match'}
   else if(action==='resume'){this.resume=result as ResumeReport;this.active='resume'}
   else if(action==='interview'){this.interview=result as InterviewPrep;this.active='interview'}
   else if(action==='letter'){this.letter=result as CoverLetter;this.active='letter'}
   else {const data=result as Record<string,unknown>;this.match=(data['match']??data['match_analysis']??null) as MatchAnalysis|null;this.resume=(data['resume']??data['resume_report']??null) as ResumeReport|null;this.interview=(data['interview']??data['interview_prep']??null) as InterviewPrep|null;this.letter=(data['cover_letter']??null) as CoverLetter|null;this.message='AI pack generated. Open each tab to review results. Some results may require individual generation if the pack uses a different response shape.'}
  },error:(e)=>{this.busy=false;this.error=typeof e.error?.detail==='string'?e.error.detail:'Could not generate analysis. Please try again.'}})
 }
 get questions(){if(!this.interview)return [];return [{title:'Technical',items:this.interview.technical_questions??[]},{title:'System design',items:this.interview.system_design_questions??[]},{title:'Behavioral',items:this.interview.behavioral_questions??[]},{title:'Architecture & leadership',items:this.interview.architecture_leadership_questions??[]}]}
 breakdown(){return Object.entries(this.match?.score_breakdown??{}).filter(([,v])=>typeof v==='number'&&Number.isFinite(v))}
 breakdownMax(){return Math.max(1,...this.breakdown().map(([,value])=>Math.abs(value)))}
 breakdownWidth(value:number){return Math.min(100,Math.abs(value)/this.breakdownMax()*100)}
 skillsTotal(){return (this.match?.matching_skills?.length??0)+(this.match?.missing_skills?.length??0)}
 matchedPercentage(){const total=this.skillsTotal();return total?Math.round((this.match?.matching_skills?.length??0)/total*100):0}
 formatMetric(name:string){return name.replace(/_/g,' ').replace(/\b\w/g,c=>c.toUpperCase())}
 barWidth(value:number){return Math.max(0,Math.min(100,value))}
 saveResumeVersion(){const label=prompt('Name this resume version','v1');if(!label?.trim())return;this.http.post(this.url('resume/versions'),{label:label.trim()}).subscribe({next:()=>this.message='Resume version saved',error:()=>this.error='Could not save resume version.'})}
 exportResume(format:'pdf'|'docx'){this.busy=true;this.http.post(this.url('resume/export')+`?format=${format}`,{}, {responseType:'blob'}).subscribe({next:blob=>{this.busy=false;const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download=`techbank-tailored-resume.${format}`;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)},error:()=>{this.busy=false;this.error='Resume export failed.'}})}
}
