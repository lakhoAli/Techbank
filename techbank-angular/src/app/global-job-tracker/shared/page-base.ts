import { inject, signal } from '@angular/core';
import { JobTrackerApiService } from '../services/job-tracker-api.service';
export abstract class PageBase {
 protected api=inject(JobTrackerApiService);
 loading=signal(false);error=signal('');data=signal<any[]>([]);
 protected load(path:string){this.loading.set(true);this.error.set('');this.api.get<any>(path).subscribe({next:res=>{this.data.set(Array.isArray(res)?res:(res?.items||[]));this.loading.set(false);},error:e=>{this.error.set(this.message(e));this.loading.set(false);}});}
 protected submit(path:string,payload:unknown,after:()=>void){this.error.set('');this.api.post(path,payload).subscribe({next:()=>after(),error:e=>this.error.set(this.message(e))});}
 protected message(e:any){const detail=e?.error?.detail;return typeof detail==='string'?detail:`Request failed (${e?.status||'network'})`;}
}
