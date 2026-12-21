import {Component,inject,OnInit} from '@angular/core';
import {CommonModule} from '@angular/common';
import {FormsModule} from '@angular/forms';
import {HttpClient,HttpErrorResponse} from '@angular/common/http';
import {RouterLink} from '@angular/router';
interface Sheet{id:number;assignment_id:number;week_start:string;status:string;regular_hours:number;overtime_hours:number;billable_hours:number;total_hours:number}
interface Entry {id:number;work_date:string;regular_hours:number;overtime_hours:number;billable:number;notes:string}
interface Leave{id:number;assignment_id:number;start_date:string;end_date:string;leave_type:string;status:string;reason:string}
@Component({standalone:true,imports:[CommonModule,FormsModule,RouterLink],templateUrl:'./timesheets.component.html',styleUrl:'./timesheets.component.css'})
export class TimesheetsComponent implements OnInit {
 private http=inject(HttpClient);private base='/api/workforce';tab:'timesheets'|'leave'|'reports'='timesheets';error='';notice='';busy=false;
 sheets:Sheet[]=[];selected:Sheet|null=null;entries:Entry[]=[];leaves:Leave[]=[];report:Record<string,number>[]=[];
 createForm={assignment_id:0,week_start:''};entry={work_date:'',regular_hours:8,overtime_hours:0,billable:true,notes:''};leaveForm={assignment_id:0,start_date:'',end_date:'',leave_type:'Annual',reason:''};reportForm={start:'',end:''};reviewer='';reason='';
 ngOnInit(){this.refresh()}
 refresh(){this.error='';this.http.get<Sheet[]>(this.base+'/timesheets').subscribe({next:x=>this.sheets=x,error:e=>this.fail(e,'Could not load timesheets')});this.http.get<Leave[]>(this.base+'/leave').subscribe({next:x=>this.leaves=x,error:e=>this.fail(e,'Could not load leave requests')})}
 select(s:Sheet){this.selected=s;this.loadDetails()}
 loadDetails(){if(!this.selected)return;this.http.get<Sheet&{entries:Entry[]}>(this.base+'/timesheets/'+this.selected.id).subscribe({next:x=>{this.selected=x;this.entries=x.entries},error:e=>this.fail(e,'Could not load entries')})}
 create(){this.busy=true;this.http.post(this.base+'/timesheets',this.createForm).subscribe({next:()=>{this.busy=false;this.notice='Timesheet created';this.refresh()},error:e=>this.fail(e,'Could not create timesheet')})}
 saveEntry(){if(!this.selected)return;this.busy=true;this.http.put(this.base+`/timesheets/${this.selected.id}/entries`,this.entry).subscribe({next:()=>{this.busy=false;this.notice='Hours saved';this.loadDetails();this.refresh()},error:e=>this.fail(e,'Hours could not be saved')})}
 submit(){if(!this.selected||!confirm('Submit timesheet for review?'))return;this.http.post(this.base+`/timesheets/${this.selected.id}/submit`,{}).subscribe({next:()=>{this.notice='Submitted';this.loadDetails();this.refresh()},error:e=>this.fail(e,'Submission failed')})}
 review(decision:'Approved'|'Rejected'){if(!this.selected)return;this.http.post(this.base+`/timesheets/${this.selected.id}/review`,{decision,reviewer:this.reviewer,reason:this.reason}).subscribe({next:()=>{this.notice='Review saved';this.loadDetails();this.refresh()},error:e=>this.fail(e,'Review failed')})}
 requestLeave(){this.http.post(this.base+'/leave',this.leaveForm).subscribe({next:()=>{this.notice='Leave request created';this.refresh()},error:e=>this.fail(e,'Leave request failed')})}
 reviewLeave(item:Leave,decision:'Approved'|'Rejected'){this.http.post(this.base+`/leave/${item.id}/review`,{decision,reviewer:this.reviewer}).subscribe({next:()=>this.refresh(),error:e=>this.fail(e,'Leave review failed')})}
 loadReport(){if(!this.reportForm.start||!this.reportForm.end)return;this.http.get<Record<string,number>[]>(this.base+'/reports/attendance',{params:this.reportForm}).subscribe({next:x=>this.report=x,error:e=>this.fail(e,'Report unavailable')})}
 private fail(e:HttpErrorResponse,fallback:string){this.busy=false;this.error=typeof e.error?.detail==='string'?e.error.detail:fallback}
}
