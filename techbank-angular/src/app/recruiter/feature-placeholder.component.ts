import { Component, inject } from '@angular/core';
import { Router, RouterLink } from '@angular/router';
@Component({standalone:true,imports:[RouterLink],template:`<section class="portal"><h1>{{title}}</h1><p>This feature will connect to the corresponding FastAPI recruitment API. It is not implemented in this release.</p><a routerLink="/recruiter">← Back to recruiter dashboard</a></section>`})
export class FeaturePlaceholderComponent {private router=inject(Router);get title(){return this.router.url.split('/').pop() ?? 'Recruitment'}}
