import { CommonModule } from '@angular/common';
import { Component, OnInit, inject } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { HttpErrorResponse } from '@angular/common/http';
import { CrmService, Client, Contact, Opportunity, Contract, Activity, CrmEntity } from './crm.service';

type Tab = 'overview'|'details'|CrmEntity;
type Row = Record<string,unknown>;
type Field = {key:string;label:string;type?:'text'|'email'|'number'|'date'|'textarea'|'checkbox'|'select';options?:string[];required?:boolean};
@Component({standalone:true,selector:'app-crm',imports:[CommonModule,FormsModule,RouterLink],templateUrl:'./crm.component.html',styleUrl:'./crm.component.css'})
export class CrmComponent implements OnInit {
 private api=inject(CrmService);
 clients:Client[]=[];selected:Client|null=null;tab:Tab='overview';search='';busy=false;error='';notice='';
 rows:Row[]=[];form:Row={};editId:number|null=null;showForm=false;summary:Record<string,unknown>|null=null;
 tabs:Tab[]=['overview','details','contacts','opportunities','contracts','activities'];
 fields:Record<CrmEntity,Field[]>={
  contacts:[{key:'name',label:'Contact name',required:true},{key:'title',label:'Job title'},{key:'email',label:'Email',type:'email'},{key:'phone',label:'Phone'},{key:'is_primary',label:'Primary contact',type:'checkbox'},{key:'notes',label:'Notes',type:'textarea'}],
  opportunities:[{key:'title',label:'Opportunity name',required:true},{key:'estimated_value',label:'Estimated value',type:'number'},{key:'currency',label:'Currency'},{key:'stage',label:'Stage',type:'select',options:['Lead','Qualified','Proposal','Negotiation','Won','Lost']},{key:'expected_close_date',label:'Expected close',type:'date'},{key:'owner',label:'Account manager'},{key:'notes',label:'Notes',type:'textarea'}],
  contracts:[{key:'reference',label:'Contract reference',required:true},{key:'title',label:'Contract title',required:true},{key:'type',label:'Contract type',type:'select',options:['Permanent placement','Contract staffing','Staff augmentation','Other']},{key:'start_date',label:'Start date',type:'date'},{key:'end_date',label:'End date',type:'date'},{key:'fee_type',label:'Fee type',type:'select',options:['Fixed','Percentage','Hourly','Monthly']},{key:'fee_value',label:'Fee amount/rate',type:'number'},{key:'currency',label:'Currency'},{key:'status',label:'Status',type:'select',options:['Draft','Active','Expired','Terminated']},{key:'notes',label:'Notes',type:'textarea'}],
  activities:[{key:'type',label:'Activity type',type:'select',options:['Call','Email','Meeting','Note','Follow-up']},{key:'subject',label:'Subject',required:true},{key:'description',label:'Description',type:'textarea'},{key:'occurred_at',label:'Activity date',type:'date'}]
 };
 ngOnInit(){this.loadClients()}
 loadClients(){this.busy=true;this.error='';this.api.clients(this.search).subscribe({next:items=>{this.clients=items;this.busy=false;if(this.selected){this.selected=items.find(x=>x.id===this.selected?.id)??null}},error:e=>this.fail(e,'Could not load clients')})}
 choose(client:Client){this.selected=client;this.tab='overview';this.rows=[];this.summary=null;this.showForm=false;this.error='';this.loadTab()}
 setTab(tab:Tab){this.tab=tab;this.showForm=false;this.error='';this.loadTab()}
 loadTab(){if(!this.selected)return;if(this.tab==='overview'){this.api.overview(this.selected.id).subscribe({next:x=>this.summary=x,error:e=>{this.summary=null;if(e.status!==404)this.fail(e,'Unable to load client overview')}});return}
  if(this.tab==='details')return;
  this.busy=true;this.api.list<Row>(this.tab,this.selected.id).subscribe({next:rows=>{this.rows=rows;this.busy=false},error:e=>this.fail(e,'This CRM endpoint is not available yet. Implement the documented FastAPI contract.')})}
 get entity():CrmEntity|null{return this.tab==='contacts'||this.tab==='opportunities'||this.tab==='contracts'||this.tab==='activities'?this.tab:null}
 get currentFields():Field[]{return this.entity?this.fields[this.entity]:[]}
 openCreate(){this.editId=null;this.form={currency:'USD',stage:'Lead',status:'Draft',type:'Call',is_primary:false};this.showForm=true}
 openEdit(row:Row){this.editId=Number(row['id']);this.form={...row};this.showForm=true}
 save(){if(!this.selected||!this.entity)return;for(const field of this.currentFields)if(field.required&&!String(this.form[field.key]??'').trim()){this.error=`${field.label} is required`;return}
  const payload:Row={};for(const f of this.currentFields){let v=this.form[f.key];if(f.type==='number')v=v===''||v==null?0:Number(v);if(v!==undefined)payload[f.key]=v}
  this.busy=true;this.error='';const request=this.editId===null?this.api.create<Row>(this.entity,this.selected.id,payload):this.api.update<Row>(this.entity,this.selected.id,this.editId,payload);
  request.subscribe({next:()=>{this.notice='Saved successfully';this.showForm=false;this.loadTab()},error:e=>this.fail(e,'Save failed')})}
 remove(row:Row){if(!this.selected||!this.entity||!confirm('Delete this record?'))return;this.api.delete(this.entity,this.selected.id,Number(row['id'])).subscribe({next:()=>{this.notice='Deleted';this.loadTab()},error:e=>this.fail(e,'Delete failed')})}
 saveDetails(){if(!this.selected)return;this.busy=true;const client=this.selected;this.api.clientUpdate(client.id,{industry:client.industry,location:client.location,website:client.website,contact_name:client.contact_name,contact_email:client.contact_email,contact_phone:client.contact_phone,status:client.status,notes:client.notes}).subscribe({next:()=>{this.notice='Client updated';this.loadClients()},error:e=>this.fail(e,'Could not update client')})}
 format(value:unknown){if(value==null||value==='')return '—';if(Array.isArray(value))return value.join(', ');if(typeof value==='object')return JSON.stringify(value);return String(value)}
 keys(row:Row){return Object.keys(row).filter(k=>k!=='id'&&k!=='client_id').slice(0,4)}
 private fail(e:HttpErrorResponse,fallback:string){this.busy=false;this.error=typeof e.error?.detail==='string'?e.error.detail:e.status===404?'API endpoint not available. Backend CRM extension required.':fallback}
}
