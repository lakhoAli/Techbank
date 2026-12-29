import { Routes } from '@angular/router';

import { PublicLayoutComponent } from './public-layout.component';

export const PUBLIC_ROUTES: Routes = [
  {
    path: '',
    component: PublicLayoutComponent,

    data: {
      publicLayout: true
    },

    children: [

      // ==========================================
      // HOME
      // ==========================================

      {
        path: '',
        pathMatch: 'full',
        title: 'TechBank Global | Pakistan Talent to the World',

        loadComponent: () =>
          import('./home.component')
            .then(m => m.HomeComponent)
      },

      // ==========================================
      // JOB SEARCH
      // ==========================================

      {
        path: 'jobs',
        title: 'Find Jobs | TechBank Global',

        loadComponent: () =>
          import('./jobs.component')
            .then(m => m.JobsComponent)
      },

      // ==========================================
      // JOB APPLICATION
      // ==========================================

      {
        path: 'jobs/:id/apply',
        title: 'Apply for Jobs | TechBank Global',

        loadComponent: () =>
          import('./job-apply.component')
            .then(m => m.JobApplyComponent)
      },

      // ==========================================
      // JOB DETAILS
      // ==========================================

      {
        path: 'jobs/:id',
        title: 'Job Details | TechBank Global',

        loadComponent: () =>
          import('./job-details.component')
            .then(m => m.JobDetailsComponent)
      },

      // ==========================================
      // HIRE TALENT
      // ==========================================

      {
        path: 'hire-talent',
        title: 'Hire Pakistani Remote Talent | TechBank Global',

        loadComponent: () =>
          import('./hire-talent.component')
            .then(m => m.HireTalentPageComponent)
      },

      // ==========================================
      // GLOBAL STAFFING
      // ==========================================

      {
        path: 'staffing-solutions',
        title: 'Global Staffing Solutions | TechBank Global',

        loadComponent: () =>
          import('./staffing-solutions.component')
            .then(m => m.StaffingSolutionsPageComponent)
      },

      // ==========================================
      // VERIFIED TALENT
      // ==========================================

      {
        path: 'verified-talent',
        title: 'Verified Talent Screening | TechBank Global',

        loadComponent: () =>
          import('./verified-talent.component')
            .then(m => m.VerifiedTalentPageComponent)
      },

      // ==========================================
      // AI CAREER SERVICES
      // ==========================================

      {
        path: 'ai-career',
        title: 'AI Career Services | TechBank Global',

        data: {
          title: 'AI Career Services',

          description:
            'Prepare for international career opportunities with AI-assisted job matching, resume preparation, interview coaching, and career development tools.'
        },

        loadComponent: () =>
          import('./info-page.component')
            .then(m => m.InfoPageComponent)
      },

      // ==========================================
      // ABOUT
      // ==========================================

      {
        path: 'about',
        title: 'About Us | TechBank Global',

        loadComponent: () =>
          import('./about.component')
            .then(m => m.AboutPageComponent)
      },

      // ==========================================
      // CONTACT
      // ==========================================

      {
        path: 'contact',
        title: 'Contact Us | TechBank Global',

        loadComponent: () =>
          import('./contact.component')
            .then(m => m.ContactPageComponent)
      }

    ]
  }
];