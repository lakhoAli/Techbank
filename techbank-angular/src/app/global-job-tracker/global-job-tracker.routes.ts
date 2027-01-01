import { Routes } from '@angular/router';
import { GlobalJobTrackerComponent } from './global-job-tracker.component';
export const GLOBAL_JOB_TRACKER_ROUTES: Routes = [{path:'',component:GlobalJobTrackerComponent,children:[
 {path:'',pathMatch:'full',loadComponent:()=>import('./pages/overview.component').then(m=>m.OverviewPage)},
 {path:'jobs',loadComponent:()=>import('./pages/jobs.component').then(m=>m.JobsPage)},
 {path:'intelligence',loadComponent:()=>import('./pages/intelligence.component').then(m=>m.IntelligencePage)},
 {path:'contacts',loadComponent:()=>import('./pages/contacts.component').then(m=>m.ContactsPage)},
 {path:'candidates',loadComponent:()=>import('./pages/candidates.component').then(m=>m.CandidatesPage)},
 {path:'outreach',loadComponent:()=>import('./pages/outreach.component').then(m=>m.OutreachPage)},
 {path:'applications',loadComponent:()=>import('./pages/applications.component').then(m=>m.ApplicationsPage)},
 {path:'**',redirectTo:''}
]}];
