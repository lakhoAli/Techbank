import { Routes } from '@angular/router';
import { roleGuard } from './core/auth.guard';
import { PUBLIC_ROUTES } from './public/public.routes';

export const routes: Routes = [

  // ============================================================
  // AUTHENTICATION
  // ============================================================

  {
    path: 'login',
    title: 'Login | TechBank Global',
    loadComponent: () =>
      import('./auth/login.component')
        .then(m => m.LoginComponent)
  },
  {
    path: 'register',
    title: 'Register | TechBank Global',
    loadComponent: () =>
      import('./auth/register.component')
        .then(m => m.RegisterComponent)
  },

  // ============================================================
  // CANDIDATE PORTAL
  // ============================================================

  {
    path: 'candidate',
    canActivate: [roleGuard],
    data: { roles: ['candidate'] },
    title: 'Candidate Dashboard | TechBank Global',
    loadComponent: () =>
      import('./portals/candidate/candidate.component')
        .then(m => m.CandidateComponent)
  },

  // ============================================================
  // RECRUITER DASHBOARD
  // ============================================================

  {
    path: 'recruiter',
    canActivate: [roleGuard],
    data: { roles: ['recruiter', 'admin'] },
    title: 'Recruiter Dashboard | TechBank Global',
    loadComponent: () =>
      import('./recruiter/dashboard.component')
        .then(m => m.DashboardComponent)
  },

  // ============================================================
  // RECRUITMENT MANAGEMENT
  // ============================================================

  {
    path: 'recruiter/candidates',
    canActivate: [roleGuard],
    data: {
      roles: ['recruiter', 'admin'],
      kind: 'candidates'
    },
    title: 'Candidate Management | TechBank Global',
    loadComponent: () =>
      import('./recruiter/crud.component')
        .then(m => m.CrudComponent)
  },
  {
    path: 'recruiter/clients',
    canActivate: [roleGuard],
    data: {
      roles: ['recruiter', 'admin'],
      kind: 'clients'
    },
    title: 'Client Management | TechBank Global',
    loadComponent: () =>
      import('./recruiter/crud.component')
        .then(m => m.CrudComponent)
  },
  {
    path: 'recruiter/vacancies',
    canActivate: [roleGuard],
    data: {
      roles: ['recruiter', 'admin'],
      kind: 'vacancies'
    },
    title: 'Vacancy Management | TechBank Global',
    loadComponent: () =>
      import('./recruiter/crud.component')
        .then(m => m.CrudComponent)
  },
  {
    path: 'recruiter/pipeline',
    canActivate: [roleGuard],
    data: { roles: ['recruiter', 'admin'] },
    title: 'Recruitment Pipeline | TechBank Global',
    loadComponent: () =>
      import('./recruiter/pipeline.component')
        .then(m => m.PipelineComponent)
  },

  // ============================================================
  // ENGLISH COMMUNICATION ASSESSMENT
  // ============================================================

  {
    path: 'recruiter/english-assessment',
    canActivate: [roleGuard],
    data: { roles: ['recruiter', 'admin'] },
    title: 'English Assessment | TechBank Global',
    loadComponent: () =>
      import('./communication/english-assessment.component')
        .then(m => m.EnglishAssessmentComponent)
  },

  // ============================================================
  // CLIENT CRM
  // ============================================================

  {
    path: 'recruiter/crm',
    canActivate: [roleGuard],
    data: { roles: ['recruiter', 'admin'] },
    title: 'Client CRM | TechBank Global',
    loadComponent: () =>
      import('./crm/crm.component')
        .then(m => m.CrmComponent)
  },

  // ============================================================
  // STAFFING MANAGEMENT
  // ============================================================

  {
    path: 'recruiter/staffing',
    canActivate: [roleGuard],
    data: { roles: ['recruiter', 'admin'] },
    title: 'Staffing Management | TechBank Global',
    loadComponent: () =>
      import('./staffing/staffing.component')
        .then(m => m.StaffingComponent)
  },

  // ============================================================
  // CANDIDATE ONBOARDING
  // ============================================================

  {
    path: 'recruiter/onboarding',
    canActivate: [roleGuard],
    data: { roles: ['recruiter', 'admin'] },
    title: 'Candidate Onboarding | TechBank Global',
    loadComponent: () =>
      import('./onboarding/onboarding.component')
        .then(m => m.OnboardingComponent)
  },

  // ============================================================
  // TIMESHEETS AND ATTENDANCE
  // ============================================================

  {
    path: 'recruiter/timesheets',
    canActivate: [roleGuard],
    data: { roles: ['recruiter', 'admin'] },
    title: 'Timesheets & Attendance | TechBank Global',
    loadComponent: () =>
      import('./timesheets/timesheets.component')
        .then(m => m.TimesheetsComponent)
  },

  // ============================================================
  // BILLING AND INVOICING
  // ============================================================

  {
    path: 'recruiter/billing',
    canActivate: [roleGuard],
    data: { roles: ['recruiter', 'admin'] },
    title: 'Billing & Invoicing | TechBank Global',
    loadComponent: () =>
      import('./billing/billing.component')
        .then(m => m.BillingComponent)
  },

  // ============================================================
  // RECRUITMENT ANALYTICS
  // ============================================================

  {
    path: 'recruiter/analytics',
    canActivate: [roleGuard],
    data: { roles: ['recruiter', 'admin'] },
    title: 'Recruitment Analytics | TechBank Global',
    loadComponent: () =>
      import('./analytics/analytics.component')
        .then(m => m.AnalyticsComponent)
  },

  // ============================================================
  // GLOBAL STAFFING MARKETPLACE
  // ============================================================

  {
    path: 'recruiter/global-staffing',
    canActivate: [roleGuard],
    data: { roles: ['recruiter', 'admin'] },
    title: 'Global Staffing Marketplace | TechBank Global',
    loadComponent: () =>
      import('./global-staffing/marketplace/marketplace.component')
        .then(m => m.MarketplaceComponent)
  },

  // ============================================================
  // TECHNICAL SCREENING
  // ============================================================

  {
    path: 'recruiter/technical-screening',
    canActivate: [roleGuard],
    data: { roles: ['recruiter', 'admin'] },
    title: 'Technical Screening | TechBank Global',
    loadComponent: () =>
      import('./global-staffing/screening/screening-dashboard.component')
        .then(m => m.ScreeningDashboardComponent)
  },

  // ============================================================
  // ADMIN PORTAL
  // ============================================================

  {
    path: 'admin',
    canActivate: [roleGuard],
    data: { roles: ['admin'] },
    title: 'Admin Dashboard | TechBank Global',
    loadComponent: () =>
      import('./portals/admin/admin.component')
        .then(m => m.AdminComponent)
  },

  // ============================================================
  // COMMON PAGES
  // ============================================================

  {
    path: 'forbidden',
    title: 'Access Denied | TechBank Global',
    loadComponent: () =>
      import('./auth/forbidden.component')
        .then(m => m.ForbiddenComponent)
  },
  {
    path: 'home',
    title: 'Home | TechBank Global',
    loadComponent: () =>
      import('./auth/home.component')
        .then(m => m.HomeComponent)
  },

  // ============================================================
  // PUBLIC WEBSITE
  // Includes homepage, jobs, job details, job applications,
  // hire talent, about, verified talent, staffing and contact.
  // ============================================================

  ...PUBLIC_ROUTES,

  // ============================================================
  // FALLBACK
  // ============================================================

  {
    path: '**',
    redirectTo: ''
  }

];