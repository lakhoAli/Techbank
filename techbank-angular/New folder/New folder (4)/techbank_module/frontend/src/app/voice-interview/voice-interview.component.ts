import {Component,inject,OnDestroy} from '@angular/core';
import {CommonModule} from '@angular/common';
import {FormsModule} from '@angular/forms';
import {HttpClient,HttpParams} from '@angular/common/http';
@Component({selector:'app-voice-interview',standalone:true,imports:[CommonModule,FormsModule],template:`
<section style="max-width:760px;margin:2rem auto;padding:1.5rem;font-family:system-ui">
<h1>Voice Mock Interview</h1><p>Practice speaking with AI-generated questions. Recording requires microphone permission and HTTPS (or localhost).</p>
<p><button (click)="createSession()" [disabled]="busy">Create voice interview session</button></p><label>Interview session ID <input [(ngModel)]="sessionId" style="width:100%"></label>
<label>Target role <input [(ngModel)]="role" style="width:100%"></label>
<p><button (click)="question()" [disabled]="busy||!sessionId||!role">Ask AI interviewer</button></p>
<h2 *ngIf="prompt">{{prompt}}</h2>
<button (click)="start()" [disabled]="recording||!prompt">Start recording</button>
<button (click)="stop()" [disabled]="!recording">Stop and transcribe</button>
<button (click)="feedback()" [disabled]="!turnId||busy">Communication coaching</button>
<p aria-live="polite">{{status}}</p><p *ngIf="transcript"><b>Transcript:</b> {{transcript}}</p>
<div *ngIf="coaching"><h3>Technical feedback</h3><p>{{coaching.technical_feedback}}</p><h3>Strengths</h3><ul><li *ngFor="let x of coaching.strengths">{{x}}</li></ul><h3>Clarity</h3><p>{{coaching.clarity}}</p><h3>Structure</h3><p>{{coaching.structure}}</p><h3>Improvements</h3><ul><li *ngFor="let x of coaching.improvements">{{x}}</li></ul><h3>Suggested response</h3><p>{{coaching.suggested_response}}</p></div>
<button (click)="loadTranscript()" [disabled]="!sessionId">View session transcript</button>
<ul><li *ngFor="let t of history"><b>{{t.question}}</b><p>{{t.transcript}}</p></li></ul>
<small>Communication feedback is based on transcript text, not pronunciation or accent. Audio is sent to the configured speech provider but is not stored by this module.</small>
</section>`})
export class VoiceInterviewComponent implements OnDestroy {
 private http=inject(HttpClient);sessionId='';role='';prompt='';transcript='';turnId='';status='';busy=false;recording=false;
 coaching?:{technical_feedback:string;strengths:string[];clarity:string;structure:string;improvements:string[];suggested_response:string};history:{question:string;transcript:string}[]=[];
 private recorder?:MediaRecorder;private stream?:MediaStream;private chunks:Blob[]=[];
 createSession(){this.busy=true;this.http.post<{id:string}>('/api/interview/sessions',{question_count:5,duration_minutes:30}).subscribe({next:v=>{this.sessionId=v.id;this.busy=false;this.status='Session created';},error:e=>{this.busy=false;this.status=e.error?.detail||'Could not create session';}});}
 question(){this.busy=true;this.http.post<{question:string}>('/api/interview/voice/question',{session_id:this.sessionId,target_role:this.role,previous_answer:this.transcript}).subscribe({next:v=>{this.prompt=v.question;this.busy=false;},error:e=>{this.status=e.error?.detail||'AI question failed';this.busy=false;}});}
 async start(){try{if(!navigator.mediaDevices?.getUserMedia||typeof MediaRecorder==='undefined')throw new Error('Recording unsupported');this.stream=await navigator.mediaDevices.getUserMedia({audio:true});this.chunks=[];this.recorder=new MediaRecorder(this.stream);this.recorder.ondataavailable=e=>{if(e.data.size)this.chunks.push(e.data);};this.recorder.onstop=()=>this.upload();this.recorder.start();this.recording=true;this.status='Recording…';}catch(e){this.status='Microphone permission denied or unavailable';}}
 stop(){if(!this.recorder||!this.recording)return;this.recorder.stop();this.recording=false;this.stream?.getTracks().forEach(t=>t.stop());this.status='Transcribing…';}
 private upload(){const blob=new Blob(this.chunks,{type:this.recorder?.mimeType||'audio/webm'});if(blob.size>5000000){this.status='Recording exceeds 5 MB; use a shorter answer';return;}const form=new FormData();form.append('file',blob,'answer.webm');const params=new HttpParams().set('session_id',this.sessionId).set('question',this.prompt);this.busy=true;this.http.post<{turn_id:string;transcript:string}>('/api/interview/voice/transcribe',form,{params}).subscribe({next:v=>{this.turnId=v.turn_id;this.transcript=v.transcript;this.status='Transcript saved. Requesting AI feedback…';this.busy=false;this.feedback();},error:e=>{this.status=e.error?.detail||'Transcription failed';this.busy=false;}});}
 feedback(){this.busy=true;this.http.post<any>(`/api/interview/voice/turns/${this.turnId}/feedback`,{}).subscribe({next:v=>{this.coaching=v;this.busy=false;this.status='AI evaluation complete';},error:e=>{this.status=e.error?.detail||'Feedback failed';this.busy=false;}});}
 loadTranscript(){this.http.get<{question:string;transcript:string}[]>(`/api/interview/voice/sessions/${this.sessionId}/transcript`).subscribe({next:v=>this.history=v,error:()=>this.status='Could not load transcript'});}
 ngOnDestroy(){if(this.recorder?.state==='recording')this.recorder.stop();this.stream?.getTracks().forEach(t=>t.stop());}
}
