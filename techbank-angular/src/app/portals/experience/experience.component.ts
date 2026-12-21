import {CommonModule} from '@angular/common';
import {Component,Input,OnInit,inject} from '@angular/core';
import {FormsModule} from '@angular/forms';
import {HttpClient} from '@angular/common/http';

type Offer={id:string;company:string;role:string;salary:number;currency:string;bonus:number;remote:string;benefits:string;notes:string};
@Component({selector:'app-experience',standalone:true,imports:[CommonModule,FormsModule],templateUrl:'./experience.component.html',styleUrl:'./experience.component.css'})
export class ExperienceComponent implements OnInit{
 @Input() section:'pricing'|'offers'|'notifications'='pricing';
 private http=inject(HttpClient);error='';notice='';busy=false;
 offers:Offer[]=[];form:Offer={id:'',company:'',role:'',salary:0,currency:'USD',bonus:0,remote:'Hybrid',benefits:'',notes:''};
 notifications:{id:string;title:string;detail:string;time:string;read:boolean}[]=[];
 searches:{id:number;name:string;keywords:string}[]=[];
 ngOnInit(){if(this.section==='offers')this.loadOffers();if(this.section==='notifications')this.refresh()}
 loadOffers(){try{const raw=localStorage.getItem('techbank_offer_comparison_v1');this.offers=raw?JSON.parse(raw):[];if(!Array.isArray(this.offers))this.offers=[]}catch{this.offers=[]}}
 saveOffer(){if(!this.form.company.trim()||!this.form.role.trim()||!Number.isFinite(this.form.salary)||this.form.salary<0)return;const offer={...this.form,id:this.form.id||String(Date.now())};this.offers=[...this.offers.filter(x=>x.id!==offer.id),offer];localStorage.setItem('techbank_offer_comparison_v1',JSON.stringify(this.offers));this.form={id:'',company:'',role:'',salary:0,currency:'USD',bonus:0,remote:'Hybrid',benefits:'',notes:''};this.notice='Offer saved on this device'}
 edit(offer:Offer){this.form={...offer}}
 remove(id:string){this.offers=this.offers.filter(x=>x.id!==id);localStorage.setItem('techbank_offer_comparison_v1',JSON.stringify(this.offers))}
 annual(offer:Offer){return Number(offer.salary||0)*12+Number(offer.bonus||0)}
 refresh(){this.busy=true;this.error='';this.http.get<unknown>('/api/new-jobs').subscribe({next:result=>{const data=result as Record<string,unknown>;const rows=Array.isArray(result)?result:Array.isArray(data?.['jobs'])?data['jobs'] as unknown[]:[];this.notifications=rows.slice(0,25).map((x,i)=>{const j=x as Record<string,unknown>;return {id:String(j['id']??i),title:String(j['title']??'New job'),detail:String(j['company']??j['location']??''),time:String(j['posted_date']??''),read:false}});this.busy=false},error:()=>{this.error='Could not load new jobs';this.busy=false}});this.http.get<{id:number;name:string;keywords:string}[]>('/api/saved-searches').subscribe({next:x=>this.searches=x,error:()=>{}})}
 markSeen(){this.http.post('/api/new-jobs/seen',{}).subscribe({next:()=>{this.notifications=[];this.notice='Jobs marked as seen'},error:()=>this.error='Unable to mark jobs seen'})}
 runRefresh(){this.busy=true;this.http.post('/api/refresh',{}).subscribe({next:()=>{this.notice='Saved-search refresh requested';this.refresh()},error:()=>{this.busy=false;this.error='Refresh failed'}})}
 testAlerts(){if(!confirm('Send a test alert through configured channels? This may send real email or Telegram messages.'))return;this.http.post('/api/alerts/test',{}).subscribe({next:()=>this.notice='Test alert request sent',error:()=>this.error='Test alert failed or no channels configured'})}
}
