import { CommonModule } from '@angular/common';
import { Component, EventEmitter, Input, OnInit, Output, inject } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';

interface SavedSearch {id:number;name:string;keywords:string;location:string;country:string;remote_only:boolean;work_types:string[];sources:string[];fan_out:boolean}
interface SearchForm {name:string;keywords:string;location:string;country:string;remote_only:boolean;fan_out:boolean;work_types:string[];sources:string[]}
@Component({selector:'app-career-tools',standalone:true,imports:[CommonModule,FormsModule],templateUrl:'./career-tools.component.html',styleUrl:'./career-tools.component.css'})
export class CareerToolsComponent implements OnInit {
 @Input() section:'searches'|'gaps'|'backup'='searches';
 @Output() searchRequested=new EventEmitter<SearchForm>();
 private http=inject(HttpClient);
 searches:SavedSearch[]=[];gapData:unknown=null;busy=false;error='';notice='';
 form:SearchForm={name:'',keywords:'',location:'',country:'',remote_only:false,fan_out:true,work_types:[],sources:[]};
 ngOnInit(){this.reload()}
 reload(){this.error='';this.notice='';if(this.section==='searches')this.loadSearches();if(this.section==='gaps')this.loadGaps()}
 loadSearches(){this.busy=true;this.http.get<SavedSearch[]>('/api/saved-searches').subscribe({next:items=>{this.searches=items;this.busy=false},error:e=>this.fail(e,'Unable to load saved searches')})}
 save(){if(!this.form.name.trim())return;this.busy=true;this.error='';this.http.post<SavedSearch>('/api/saved-searches',this.form).subscribe({next:()=>{this.notice='Search saved';this.form={name:'',keywords:'',location:'',country:'',remote_only:false,fan_out:true,work_types:[],sources:[]};this.loadSearches()},error:e=>this.fail(e,'Could not save search')})}
 run(item:SavedSearch){this.searchRequested.emit({...item});this.notice='Search filters applied. Search results will load in the Jobs screen.'}
 remove(item:SavedSearch){if(!confirm(`Delete saved search "${item.name}"?`))return;this.http.delete(`/api/saved-searches/${item.id}`).subscribe({next:()=>{this.notice='Search removed';this.loadSearches()},error:e=>this.fail(e,'Delete failed')})}
 loadGaps(){this.busy=true;this.http.get<unknown>('/api/career-gaps').subscribe({next:data=>{this.gapData=data;this.busy=false},error:e=>this.fail(e,'Could not load career gaps')})}
 get gapItems():{name:string;count:number}[]{const d=this.gapData;if(!d||typeof d!=='object')return [];const obj=d as Record<string,unknown>;const candidate=obj['skills']??obj['missing_skills']??obj['gaps']??d;
  if(Array.isArray(candidate))return candidate.map(item=>{if(typeof item==='string')return {name:item,count:1};if(item&&typeof item==='object'){const x=item as Record<string,unknown>;return {name:String(x['skill']??x['name']??''),count:Number(x['count']??x['frequency']??1)}}return {name:'',count:0}}).filter(x=>x.name&&Number.isFinite(x.count));
  if(candidate&&typeof candidate==='object')return Object.entries(candidate as Record<string,unknown>).filter(([,v])=>typeof v==='number').map(([name,count])=>({name,count:count as number}));return []}
 get maxGap(){return Math.max(1,...this.gapItems.map(x=>x.count))}
 width(n:number){return Math.max(0,Math.min(100,n/this.maxGap*100))}
 exportBackup(){this.busy=true;this.http.get('/api/backup',{responseType:'blob'}).subscribe({next:blob=>{this.busy=false;this.download(blob,'techbank-backup.json')},error:e=>this.fail(e,'Backup download failed')})}
 exportTracker(){this.busy=true;this.http.get('/api/tracker/export',{responseType:'blob'}).subscribe({next:blob=>{this.busy=false;this.download(blob,'techbank-tracker-export')},error:e=>this.fail(e,'Tracker export failed')})}
 restore(event:Event){const input=event.target as HTMLInputElement;const file=input.files?.[0];if(!file)return;if(file.size>10_000_000){this.error='Backup file exceeds 10 MB';input.value='';return}if(!confirm('Restore this backup? Existing data may be updated. Use a test account first.')){input.value='';return}this.busy=true;this.error='';file.text().then(text=>{let payload:unknown;try{payload=JSON.parse(text)}catch{throw new Error('Invalid JSON backup')}if(!payload||typeof payload!=='object'||Array.isArray(payload))throw new Error('Backup must contain a JSON object');return this.http.post('/api/backup/restore',payload).toPromise()}).then(()=>{this.notice='Restore request completed';this.busy=false;input.value=''}).catch((e:unknown)=>{this.busy=false;this.error=e instanceof Error?e.message:'Restore failed';input.value=''})}
 private download(blob:Blob,name:string){const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)}
 private fail(e:HttpErrorResponse,message:string){this.busy=false;this.error=typeof e.error?.detail==='string'?e.error.detail:message}
}
