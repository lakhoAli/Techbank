import { Component,inject,OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { finalize } from 'rxjs';
import { MarketplaceService,TalentProfile,Shortlist } from './marketplace.service';
@Component({selector:'app-global-talent-marketplace',standalone:true,imports:[CommonModule,FormsModule],templateUrl:'./marketplace.component.html',styleUrls:['./marketplace.component.css']})
export class MarketplaceComponent implements OnInit {
  private readonly api=inject(MarketplaceService);
  query='';skill='';minExperience=0;items:TalentProfile[]=[];shortlisted:Shortlist[]=[];selected:TalentProfile|null=null;
  total=0;offset=0;readonly pageSize=12;loading=false;busy=false;error='';message='';
  ngOnInit():void{this.search();this.loadShortlists();}
  private handleError(err:any):void{this.error=err?.status===403?'Your employer account is not verified or you do not have permission.':err?.status===503?'Backend authentication is not configured.':(typeof err?.error?.detail==='string'?err.error.detail:'Request failed. Please retry.');}
  search(reset=true):void{if(reset)this.offset=0;this.error='';this.loading=true;this.api.search({q:this.query,skill:this.skill,min_experience:this.minExperience,limit:this.pageSize,offset:this.offset}).pipe(finalize(()=>this.loading=false)).subscribe({next:r=>{this.items=r.items;this.total=r.total;},error:e=>this.handleError(e)});}
  page(step:number):void{this.offset=Math.max(0,this.offset+step*this.pageSize);this.search(false);}
  select(item:TalentProfile):void{this.selected=item;}
  loadShortlists():void{this.api.shortlists().subscribe({next:r=>this.shortlisted=r,error:()=>{ /* Staff search may not have employer shortlist permission */ }});}
  isShortlisted(id:string):boolean{return this.shortlisted.some(s=>s.talent_id===id);}
  add(id:string):void{this.busy=true;this.error='';this.api.shortlist(id).pipe(finalize(()=>this.busy=false)).subscribe({next:()=>{this.message='Candidate added to your shortlist.';this.loadShortlists();},error:e=>this.handleError(e)});}
  remove(item:Shortlist):void{this.busy=true;this.error='';this.api.remove(item.id).pipe(finalize(()=>this.busy=false)).subscribe({next:()=>{this.message='Removed from shortlist.';this.loadShortlists();},error:e=>this.handleError(e)});}
}
