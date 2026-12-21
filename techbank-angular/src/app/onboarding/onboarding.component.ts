import {Component,OnInit,inject} from '@angular/core';
import {CommonModule} from '@angular/common';
import {FormsModule} from '@angular/forms';
import {HttpClient,HttpErrorResponse} from '@angular/common/http';
import {RouterLink} from '@angular/router';
import {AuthService} from '../core/auth.service';
interface RecordItem{id:number;candidate_id:number;job_title:string;client_name:string;offer_status:string;verification_status:string;joining_status:string;joining_date:string|null}
interface Task{id:number;title:string;status:string;due_date:string|null}
interface DocumentItem{id:number;original_name:string;review_status:string;size:number}
@Component({standalone:true,imports:[CommonModule,FormsModule,RouterLink],templateUrl:'./onboarding.component.html',styleUrl:'./onboarding.component.css'})
export class OnboardingComponent implements OnInit {
 private http=inject(HttpClient);auth=inject(AuthService);base='/api/onboarding';records:RecordItem[]=[];selected:RecordItem|null=null;tasks:Task[]=[];documents:DocumentItem[]=[];events:Record<string,unknown>[]=[];error='';notice='';busy=false;
 form={candidate_id:0,job_title:'',client_name:'',joining_date:'',notes:''};task={title:'',due_date:''};
 get recruiter(){return ['recruiter','admin'].includes(this.auth.user()?.role||'')}
 ngOnInit(){this.refresh()}
 refresh(){this.error='';const endpoint=this.recruiter?'/records':'/my';this.http.get<RecordItem[]>(this.base+endpoint).subscribe({next:items=>{this.records=items;if(this.selected)this.selected=items.find(x=>x.id===this.selected?.id)||null},error:e=>this.fail(e,'Unable to load onboarding records')})}
 choose(item:RecordItem){this.selected=item;this.tasks=[];this.documents=[];this.events=[];this.loadDetails()}
 loadDetails(){if(!this.selected)return;const id=this.selected.id;const prefix=this.recruiter?`/records/${id}`:`/my/${id}`;this.http.get<Task[]>(this.base+prefix+'/tasks').subscribe({next:x=>this.tasks=x,error:e=>this.fail(e,'Checklist unavailable')});this.http.get<DocumentItem[]>(this.base+prefix+'/documents').subscribe({next:x=>this.documents=x,error:e=>this.fail(e,'Documents unavailable')});if(this.recruiter)this.http.get<Record<string,unknown>[]>(this.base+prefix+'/events').subscribe({next:x=>this.events=x,error:()=>{}})}
 create(){if(!this.form.candidate_id||!this.form.job_title.trim())return;this.busy=true;this.http.post(this.base+'/records',{...this.form,joining_date:this.form.joining_date||null}).subscribe({next:()=>{this.busy=false;this.notice='Onboarding created';this.refresh()},error:e=>this.fail(e,'Unable to create onboarding')})}
 update(fields:Record<string,unknown>){if(!this.selected)return;this.http.patch(this.base+'/records/'+this.selected.id,fields).subscribe({next:()=>{this.notice='Updated';this.refresh();this.loadDetails()},error:e=>this.fail(e,'Update failed')})}
 decide(decision:'Accepted'|'Declined'){if(!this.selected||!confirm(`Confirm offer ${decision.toLowerCase()}?`))return;this.http.post(this.base+`/records/${this.selected.id}/offer`,{decision}).subscribe({next:()=>{this.notice='Offer decision recorded';this.refresh()},error:e=>this.fail(e,'Could not record decision')})}
 addTask(){if(!this.selected||!this.task.title.trim())return;this.http.post(this.base+`/records/${this.selected.id}/tasks`,{title:this.task.title,due_date:this.task.due_date||null}).subscribe({next:()=>{this.task={title:'',due_date:''};this.loadDetails()},error:e=>this.fail(e,'Unable to add task')})}
 updateTask(item:Task,status:string){if(!this.selected)return;this.http.patch(this.base+`/records/${this.selected.id}/tasks/${item.id}`,{status}).subscribe({next:()=>this.loadDetails(),error:e=>this.fail(e,'Task update failed')})}
 upload(event:Event){const file=(event.target as HTMLInputElement).files?.[0];if(!file||!this.selected)return;if(file.size>5*1024*1024){this.error='Maximum file size is 5 MB';return}const data=new FormData();data.append('file',file);const prefix=this.recruiter?`/records/${this.selected.id}`:`/my/${this.selected.id}`;this.busy=true;this.http.post(this.base+prefix+'/documents',data).subscribe({next:()=>{this.busy=false;this.notice='Document uploaded';this.loadDetails()},error:e=>this.fail(e,'Document upload failed')})}
 review(doc:DocumentItem,status:string){if(!this.selected)return;this.http.patch(this.base+`/records/${this.selected.id}/documents/${doc.id}`,{status}).subscribe({next:()=>this.loadDetails(),error:e=>this.fail(e,'Document review failed')})}
 download(doc:DocumentItem){if(!this.selected||!this.recruiter)return;this.http.get(this.base+`/records/${this.selected.id}/documents/${doc.id}/download`,{responseType:'blob'}).subscribe({next:blob=>{const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download=doc.original_name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)},error:e=>this.fail(e,'Download failed')})}
 private fail(e:HttpErrorResponse,message:string){this.busy=false;this.error=typeof e.error?.detail==='string'?e.error.detail:message}
}
