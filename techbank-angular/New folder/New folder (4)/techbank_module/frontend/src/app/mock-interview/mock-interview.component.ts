import { Component, OnInit, OnDestroy, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { MockInterviewService, AdvancedInterviewService, Category, Session, Progress } from './mock-interview.service';
import { Subscription, interval } from 'rxjs';

@Component({
  selector:'app-mock-interview', standalone:true, imports:[CommonModule,FormsModule],
  templateUrl:'./mock-interview.component.html', styleUrl:'./mock-interview.component.css'
})
export class MockInterviewComponent implements OnInit, OnDestroy {
  private api=inject(MockInterviewService);
  private advanced=inject(AdvancedInterviewService);
  role='';jobDescription='';resumeExcerpt='';profileId='';advancedQuestion='';advancedAnswer='';advancedQuestions:{question:string;expected_answer_points:string[]}[]=[];followupText='';coaching?:{strengths:string[];weaknesses:string[];improved_answer:string;practice_actions:string[]};readiness?:{sessions:number;answers_submitted:number;ai_graded_answers:number;average_ai_score:number|null;readiness_label:string;recommendations:string[]};
  private clock?:Subscription;
  categories:Category[]=[];
  progress?:Progress;
  session?:Session;
  results?:{items:{position:number;question:string;answer:string|null;model_answer:string;feedback:{score:number|null;strengths:string;improvements:string;method:string}|null}[]};
  questionBank:{id:number;topic:string;difficulty:string;question:string}[]=[];
  questionTotal=0; search=''; offset=0;
  categoryId?:number; difficulty=''; count=5; duration=20;
  current=0; draft=''; remaining=0; busy=false; error=''; notice='';
  ngOnInit(){ this.refresh(); this.api.categories().subscribe({next:v=>this.categories=v,error:()=>this.error='Could not load categories.'}); this.loadQuestions(); this.clock=interval(1000).subscribe(()=>this.tick()); }
  ngOnDestroy(){this.clock?.unsubscribe();}
  refresh(){this.api.progress().subscribe({next:p=>this.progress=p,error:()=>this.error='Could not load progress.'});}
  loadQuestions(){this.api.questions({category_id:this.categoryId,difficulty:this.difficulty,search:this.search,offset:this.offset}).subscribe({next:v=>{this.questionBank=v.items;this.questionTotal=v.total;},error:()=>this.error='Could not load questions.'});}
  searchQuestions(){this.offset=0;this.loadQuestions();}
  start(){this.busy=true;this.error='';this.results=undefined;
    this.api.start({category_id:this.categoryId,difficulty:this.difficulty||undefined,question_count:Number(this.count),duration_minutes:Number(this.duration)}).subscribe({next:r=>{this.busy=false;this.open(r.id);},error:e=>{this.busy=false;this.error=e.error?.detail||'Unable to start interview.';}});
  }
  open(id:string){this.api.session(id).subscribe({next:s=>{this.session=s;this.current=0;this.draft=s.questions[0]?.answer||'';this.tick();if(s.status==='completed'||s.expired)this.showResults();},error:()=>this.error='Could not open interview.'});}
  tick(){if(!this.session)return;const deadline=new Date(this.session.started_at).getTime()+this.session.duration_minutes*60000;this.remaining=Math.max(0,Math.ceil((deadline-Date.now())/1000));}
  get active(){return this.session?.questions[this.current];}
  get editable(){return this.session?.status==='active'&&!this.session.expired&&this.remaining>0;}
  go(i:number){if(!this.session||i<0||i>=this.session.questions.length)return;this.current=i;this.draft=this.active?.answer||'';this.notice='';}
  save(){if(!this.session||!this.active||!this.editable||!this.draft.trim())return;
    this.busy=true;const q=this.active;this.api.answer(this.session.id,q.question_id,this.draft.trim()).subscribe({next:()=>{q.answer=this.draft.trim();this.busy=false;this.notice='Answer saved';this.refresh();},error:e=>{this.busy=false;this.error=e.error?.detail||'Could not save answer.';}});
  }
  finish(){if(!this.session)return;this.busy=true;this.api.complete(this.session.id).subscribe({next:()=>{this.busy=false;if(this.session)this.session.status='completed';this.showResults();this.refresh();},error:()=>{this.busy=false;this.error='Could not finish interview.';}});}
  showResults(){if(!this.session)return;this.api.results(this.session.id).subscribe({next:r=>this.results=r,error:()=>this.error='Results are not available yet.'});}
  back(){this.session=undefined;this.results=undefined;this.refresh();}
  createProfile(){this.busy=true;this.advanced.createProfile({target_role:this.role,job_description:this.jobDescription,resume_excerpt:this.resumeExcerpt}).subscribe({next:v=>{this.profileId=v.id;this.busy=false;this.notice='Preparation profile saved';},error:e=>{this.busy=false;this.error=e.error?.detail||'Could not create profile';}});}
  generateQuestions(){if(!this.profileId)return;this.busy=true;this.advanced.generate(this.profileId).subscribe({next:v=>{this.advancedQuestions=v.questions;this.busy=false;},error:e=>{this.busy=false;this.error=e.error?.detail||'AI unavailable';}});}
  followUp(){if(!this.profileId||!this.advancedQuestion||!this.advancedAnswer)return;this.busy=true;this.advanced.followup(this.profileId,this.advancedQuestion,this.advancedAnswer).subscribe({next:v=>{this.followupText=v.follow_up;this.busy=false;},error:e=>{this.busy=false;this.error=e.error?.detail||'AI unavailable';}});}
  getCoaching(){if(!this.profileId||!this.advancedQuestion||!this.advancedAnswer)return;this.busy=true;this.advanced.coach(this.profileId,this.advancedQuestion,this.advancedAnswer).subscribe({next:v=>{this.coaching=v;this.busy=false;},error:e=>{this.busy=false;this.error=e.error?.detail||'AI unavailable';}});}
  loadReadiness(){this.advanced.readiness().subscribe({next:v=>this.readiness=v,error:()=>this.error='Could not load readiness report';});}

}
