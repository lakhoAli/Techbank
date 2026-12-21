import { CommonModule } from '@angular/common';
import { Component,OnInit,inject } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute,RouterLink } from '@angular/router';
import { RecruitmentService,CandidateEvaluation,Vacancy } from '../core/recruitment.service';
type Field={key:string;label:string;type?:string;required?:boolean};
@Component({standalone:true,imports:[CommonModule,FormsModule,RouterLink],templateUrl:'./crud.component.html',styleUrl:'./crud.component.css'})
export class CrudComponent implements OnInit {
 private route=inject(ActivatedRoute);private api=inject(RecruitmentService);
 kind='candidates';items:Record<string,any>[]=[];vacancies:Vacancy[]=[];fields:Field[]=[];form:Record<string,any>={};editing:number|null=null;search='';busy=false;error='';message='';evaluation:CandidateEvaluation|null=null;selectedCandidate:number|null=null;selectedVacancy:number|null=null;uploadId:number|null=null;
 configs:Record<string,Field[]>={
 candidates:[{key:'name',label:'Full name',required:true},{key:'email',label:'Email',type:'email'},{key:'phone',label:'Phone'},{key:'location',label:'Location'},{key:'current_title',label:'Current title'},{key:'years_experience',label:'Years experience',type:'number'},{key:'skills',label:'Skills (comma separated)'},{key:'notes',label:'Notes'}],
 clients:[{key:'name',label:'Company name',required:true},{key:'industry',label:'Industry'},{key:'location',label:'Location'},{key:'website',label:'Website'},{key:'contact_name',label:'Contact name'},{key:'contact_email',label:'Contact email',type:'email'},{key:'contact_phone',label:'Contact phone'},{key:'notes',label:'Notes'}],
 vacancies:[{key:'client_id',label:'Client',type:'client',required:true},{key:'title',label:'Job title',required:true},{key:'description',label:'Description',type:'textarea'},{key:'location',label:'Location'},{key:'country',label:'Country'},{key:'work_type',label:'Work type',type:'work'},{key:'salary_min',label:'Minimum salary',type:'number'},{key:'salary_max',label:'Maximum salary',type:'number'},{key:'required_skills',label:'Required skills (comma separated)'},{key:'nice_skills',label:'Nice-to-have skills (comma separated)'}]};
 ngOnInit(){this.kind=this.route.snapshot.data['kind']||'candidates';this.fields=this.configs[this.kind];this.reset();this.load();if(this.kind==='vacancies'||this.kind==='candidates')this.api.list<Vacancy>('vacancies').subscribe({next:rows=>this.vacancies=rows,error:()=>{}});if(this.kind==='vacancies')this.api.list<Record<string,any>>('clients').subscribe({next:rows=>this.clients=rows,error:()=>{}})}
 clients:Record<string,any>[]=[];
 reset(){this.editing=null;this.form={};for(const f of this.fields)this.form[f.key]=f.type==='number'?null:'';if(this.kind==='vacancies')this.form['work_type']='onsite'}
 load(){this.busy=true;this.error='';this.api.list<Record<string,any>>(this.kind,this.kind==='vacancies'?'':this.search).subscribe({next:rows=>{this.items=rows;this.busy=false},error:()=>{this.busy=false;this.error=`Could not load ${this.kind}. Check API access and FastAPI server.`}})}
 edit(row:Record<string,any>){this.editing=row['id'];this.form={...row};for(const key of ['skills','required_skills','nice_skills'])if(Array.isArray(this.form[key]))this.form[key]=this.form[key].join(', ');window.scrollTo({top:0,behavior:'smooth'})}
 save(){if(!String(this.form['name']??this.form['title']??'').trim())return;this.busy=true;this.error='';const body:Record<string,any>={};for(const f of this.fields){if(this.editing!==null&&f.key==='name')continue;if(this.editing!==null&&this.kind==='vacancies'&&['client_id','country'].includes(f.key))continue;let value=this.form[f.key];if(['skills','required_skills','nice_skills'].includes(f.key))value=String(value||'').split(',').map(s=>s.trim()).filter(Boolean);if(f.type==='number'||f.type==='client')value=value===''||value===null?null:Number(value);if(value!==null)body[f.key]=value;}
 const request=this.editing===null?this.api.create(this.kind,body):this.api.update(this.kind,this.editing,body);
 request.subscribe({next:()=>{this.busy=false;this.message='Saved successfully';this.reset();this.load()},error:(e)=>{this.busy=false;this.error=typeof e.error?.detail==='string'?e.error.detail:'Save failed. Check required fields and permissions.'}})}
 remove(row:Record<string,any>){if(!confirm(`Delete ${row['name']||row['title']}?`))return;this.api.remove(this.kind,row['id']).subscribe({next:()=>this.load(),error:()=>this.error='Delete failed.'})}
 evaluate(row:Record<string,any>){this.selectedCandidate=row['id'];this.evaluation=null;if(!this.selectedVacancy){this.error='Select a vacancy for evaluation first.';return}this.busy=true;this.api.evaluate(row['id'],this.selectedVacancy).subscribe({next:result=>{this.evaluation=result;this.busy=false},error:()=>{this.error='AI evaluation failed.';this.busy=false}})}
 upload(event:Event,row:Record<string,any>){const file=(event.target as HTMLInputElement).files?.[0];if(!file)return;this.api.uploadResume(row['id'],file).subscribe({next:()=>{this.message='Resume uploaded';this.load()},error:()=>this.error='Resume upload failed.'})}
}
