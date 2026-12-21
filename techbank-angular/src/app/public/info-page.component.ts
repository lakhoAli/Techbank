import { Component, inject } from '@angular/core';
import { ActivatedRoute } from '@angular/router';
import { RouterLink } from '@angular/router';
@Component({standalone:true,imports:[RouterLink],template:`<section class="info-page"><span class="eyebrow">TECHBANK GLOBAL</span><h1>{{title}}</h1><p>{{description}}</p><div class="hero-actions"><a routerLink="/register" class="btn btn-primary">Get started</a><a routerLink="/contact" class="btn btn-outline">Contact us</a></div><p class="notice">This section is a Phase 7A public-page placeholder. Existing portal features remain available after sign-in.</p></section>`})
export class InfoPageComponent {private route=inject(ActivatedRoute); title=this.route.snapshot.data['title'] ?? ''; description=this.route.snapshot.data['description'] ?? '';}
