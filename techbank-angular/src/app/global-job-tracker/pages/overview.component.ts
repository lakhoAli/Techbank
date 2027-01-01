import { Component } from '@angular/core';
import { CommonModule } from '@angular/common';

import { RouterLink } from '@angular/router';


@Component({standalone:true,imports:[CommonModule, RouterLink],template:`<section class="hero"><div><span class="eyebrow">COMMAND CENTER / V5</span><h2>Discover opportunities.<br><em>Connect the right talent.</em></h2><p>One workspace for global vacancies, hiring intelligence, recruiter outreach and candidate matching.</p><a routerLink="jobs" class="button">Explore jobs →</a></div><div class="hero-art"><div class="orbit">✦</div><div class="hero-stat"><span>PHASES</span><strong>01 / 02 / 03</strong><small>Collection · Intelligence · Matching</small></div></div></section><section class="card-grid"><a routerLink="jobs" class="feature"><span>01 · DISCOVER</span><h3>Job explorer ↗</h3><p>Search vacancies across your configured sources with advanced filters.</p></a><a routerLink="intelligence" class="feature"><span>02 · QUALIFY</span><h3>Hiring intelligence ↗</h3><p>Track hiring growth, signals and explainable lead scores.</p></a><a routerLink="candidates" class="feature"><span>03 · MATCH</span><h3>Talent matching ↗</h3><p>Rank candidates against real jobs with transparent scoring.</p></a></section><p class="hint">Live data comes from your FastAPI backend. This frontend does not fabricate dashboard metrics.</p>`})
export class OverviewPage {}
