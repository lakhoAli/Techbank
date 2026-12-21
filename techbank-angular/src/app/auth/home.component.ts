import { Component,inject,OnInit } from '@angular/core';
import { Router } from '@angular/router';
import { AuthService } from '../core/auth.service';
@Component({standalone:true,template:'<p>Opening your workspace…</p>'})
export class HomeComponent implements OnInit{
 private auth=inject(AuthService);private router=inject(Router);
 ngOnInit(){const go=()=>{const user=this.auth.user();void this.router.navigateByUrl(!user?'/login':user.status!=='Active'?'/forbidden':user.role==='candidate'?'/candidate':'/recruiter')};if(this.auth.user())go();else this.auth.restore().subscribe(()=>go())}
}
