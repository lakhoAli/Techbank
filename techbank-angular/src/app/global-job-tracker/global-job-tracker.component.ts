import { Component, inject, ViewEncapsulation } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { JobTrackerApiService } from './services/job-tracker-api.service';

@Component({
 selector: 'app-global-job-tracker', standalone: true, encapsulation: ViewEncapsulation.None,
 imports: [CommonModule, FormsModule, RouterLink, RouterLinkActive, RouterOutlet],
 templateUrl: './global-job-tracker.component.html',
 styleUrls: ['./global-job-tracker.component.scss']
})
export class GlobalJobTrackerComponent {
 private api = inject(JobTrackerApiService);
 tokenDraft = '';
 nav = [
  {path:'',title:'Overview',icon:'◫'}, {path:'jobs',title:'Jobs',icon:'▣'},
  {path:'intelligence',title:'Intelligence',icon:'◈'}, {path:'contacts',title:'Contacts',icon:'◎'},
  {path:'candidates',title:'Candidates',icon:'♧'}, {path:'outreach',title:'Outreach',icon:'✉'},
  {path:'applications',title:'Applications',icon:'▤'}
 ];
 saveToken(){this.api.setToken(this.tokenDraft);this.tokenDraft='';}
 clearToken(){this.api.setToken('');this.tokenDraft='';}
}
