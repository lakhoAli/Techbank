import { Routes } from '@angular/router';

import { PublicLayoutComponent } from './public-layout.component';
import { HomeComponent } from './home.component';
import { InfoPageComponent } from './info-page.component';
import { JobsComponent } from './jobs.component';
import { JobDetailsComponent } from './job-details.component';
import { JobApplyComponent } from './job-apply.component';

import { HireTalentPageComponent } from './hire-talent.component';
import { AboutPageComponent } from './about.component';
import { VerifiedTalentPageComponent } from './verified-talent.component';
import { StaffingSolutionsPageComponent } from './staffing-solutions.component';
import { ContactPageComponent } from './contact.component';

export const PUBLIC_ROUTES: Routes = [
  {
    path: '',
    component: PublicLayoutComponent,

    // Identifies routes that use the public website layout
    data: {
      publicLayout: true
    },

    children: [

      // ==========================================
      // PHASE 7A: PUBLIC HOMEPAGE
      // ==========================================

      {
        path: '',
        pathMatch: 'full',
        component: HomeComponent,
        title: 'TechBank Global | Pakistan Talent to the World'
      },

      // ==========================================
      // PHASE 7B: PUBLIC JOB SEARCH
      // ==========================================

      {
        path: 'jobs',
        component: JobsComponent,
        title: 'Find Jobs | TechBank Global'
      },

      // ==========================================
      // PHASE 7C: JOB APPLICATION
      // ==========================================

      {
        path: 'jobs/:id/apply',
        component: JobApplyComponent,
        title: 'Apply for Jobs | TechBank Global'
      },

      // ==========================================
      // PHASE 7B: JOB DETAILS
      // ==========================================

      {
        path: 'jobs/:id',
        component: JobDetailsComponent,
        title: 'Job Details | TechBank Global'
      },

      // ==========================================
      // PHASE 8: HIRE TALENT
      // ==========================================

      {
        path: 'hire-talent',
        component: HireTalentPageComponent,
        title: 'Hire Pakistani Remote Talent | TechBank Global'
      },

      // ==========================================
      // PHASE 8: GLOBAL STAFFING
      // ==========================================

      {
        path: 'staffing-solutions',
        component: StaffingSolutionsPageComponent,
        title: 'Global Staffing Solutions | TechBank Global'
      },

      // ==========================================
      // PHASE 8: VERIFIED TALENT
      // ==========================================

      {
        path: 'verified-talent',
        component: VerifiedTalentPageComponent,
        title: 'Verified Talent Screening | TechBank Global'
      },

      // ==========================================
      // AI CAREER SERVICES
      // ==========================================

      {
        path: 'ai-career',
        component: InfoPageComponent,
        title: 'AI Career Services | TechBank Global',
        data: {
          title: 'AI Career Services',
          description:
            'Prepare for international career opportunities with AI-assisted job matching, resume preparation, interview coaching, and career development tools.'
        }
      },

      // ==========================================
      // PHASE 8: ABOUT US
      // ==========================================

      {
        path: 'about',
        component: AboutPageComponent,
        title: 'About Us | TechBank Global'
      },

      // ==========================================
      // PHASE 8: CONTACT US
      // ==========================================

      {
        path: 'contact',
        component: ContactPageComponent,
        title: 'Contact Us | TechBank Global'
      }

    ]
  }
];