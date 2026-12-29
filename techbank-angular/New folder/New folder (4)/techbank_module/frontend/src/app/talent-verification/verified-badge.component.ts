import {Component,inject,OnInit} from '@angular/core';
import {CommonModule} from '@angular/common';
import {HttpClient} from '@angular/common/http';
@Component({selector:'app-verified-badge',standalone:true,imports:[CommonModule],template:`<section *ngIf="status" style="border:1px solid #c5dbe6;border-radius:12px;padding:20px;max-width:480px"><div *ngIf="status.verified"><strong>✓ TechBank Verified Professional</strong><p>Badge valid until {{status.badge?.expires_at|date:'mediumDate'}}</p><small>Technical, English, remote readiness and interview assessments reviewed by TechBank staff.</small></div><p *ngIf="!status.verified">Verification not yet approved or badge not active.</p></section>`})
export class VerifiedBadgeComponent implements OnInit {
 private http=inject(HttpClient);status?:{verified:boolean;badge:{expires_at:string}|null};
 ngOnInit(){this.http.get<typeof this.status>('/api/verification/my-badge').subscribe(v=>this.status=v);}
}
