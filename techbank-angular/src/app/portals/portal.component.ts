import { Component, inject } from '@angular/core';
import { Router } from '@angular/router';
import { AuthService } from '../core/auth.service';
@Component({standalone:true,template:`<section class="portal"><h1>{{auth.user()?.role==='candidate'?'Candidate Portal':'Recruiter Dashboard'}}</h1><p>Welcome, {{auth.user()?.name}}.</p><p>Authentication is connected to FastAPI. Business features can now be integrated using the existing API.</p><button class="primary" (click)="logout()">Sign out</button></section>`})
export class PortalComponent {auth=inject(AuthService);private router=inject(Router);logout(){this.auth.logout();void this.router.navigateByUrl('/login')}}
