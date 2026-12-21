import { Component, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
@Component({standalone:true,imports:[FormsModule,RouterLink],template:`
<section class="p8-hero p8-contact"><div class="p8-container"><div class="p8-eyebrow">LET'S CONNECT</div><h1>Let's build what's next, together.</h1><p>Hiring remote talent, exploring a staffing partnership, or looking for your next international role? Tell us what you're looking for.</p></div><div class="p8-hero-art" aria-hidden="true"><span class="p8-orbit p8-orbit-one"></span><span class="p8-orbit p8-orbit-two"></span></div></section>
<section class="p8-section"><div class="p8-container p8-contact-grid"><div><p class="p8-eyebrow">YOUR NEXT STEP</p><h2>Start a conversation</h2><p>Use the form to prepare an inquiry. Until a verified backend contact endpoint is configured, this form downloads your message as a text file; it does not send or store your information.</p><div class="p8-contact-note"><b>For candidates</b><p>Explore live vacancies and register through the candidate portal.</p><a routerLink="/jobs">Find jobs →</a></div><div class="p8-contact-note"><b>For employers</b><p>Share role requirements, hiring timelines and remote-work expectations.</p><a routerLink="/hire-talent">How we hire →</a></div></div>
<form class="p8-form" (ngSubmit)="download()" #inquiry="ngForm"><h2>Prepare an inquiry</h2><label for="p8-name">Your name</label><input id="p8-name" name="name" required maxlength="100" [(ngModel)]="name" />
<label for="p8-email">Business email</label><input id="p8-email" name="email" type="email" required email maxlength="200" [(ngModel)]="email" />
<label for="p8-kind">I am interested in</label><select id="p8-kind" name="kind" [(ngModel)]="kind"><option>Hiring talent</option><option>Global staffing</option><option>Career opportunities</option><option>Other inquiry</option></select>
<label for="p8-message">How can we help?</label><textarea id="p8-message" name="message" required minlength="10" maxlength="3000" rows="6" [(ngModel)]="message"></textarea>
<button class="p8-btn" type="submit" [disabled]="!inquiry.valid">Download inquiry</button><p class="p8-form-note" role="status" aria-live="polite">{{status() || 'No message will be sent automatically.'}}</p></form></div></section>`})
export class ContactPageComponent {
 name='';email='';kind='Hiring talent';message='';status=signal('');
 download(){const content=`TechBank Global inquiry\nName: ${this.name}\nEmail: ${this.email}\nTopic: ${this.kind}\n\n${this.message}\n`;
 const url=URL.createObjectURL(new Blob([content],{type:'text/plain;charset=utf-8'}));const a=document.createElement('a');a.href=url;a.download='techbank-inquiry.txt';a.click();URL.revokeObjectURL(url);this.status.set('Inquiry downloaded. Send it using your preferred contact channel.');}
}
