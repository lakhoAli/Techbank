import { Routes } from '@angular/router';
import { roleGuard } from './core/auth.guard';
import { PUBLIC_ROUTES } from './public/public.routes';

export const routes: Routes = [

  // Authentication
  {
    path: 'login',
    loadComponent: () =>
      import('./auth/login.component')
        .then(m => m.LoginComponent)
  },
  {
    path: 'register',
    loadComponent: () =>
      import('./auth/register.component')
        .then(m => m.RegisterComponent)
  },

  // Candidate portal
  {
    path: 'candidate',
    canActivate: [roleGuard],
    data: { roles: ['candidate'] },
    loadComponent: () =>
      import('./portals/candidate/candidate.component')

        .then(m => m.CandidateComponent)
  },

  // Recruiter portal
  {
    path: 'recruiter',
    canActivate: [roleGuard],
    data: { roles: ['recruiter', 'admin'] },
    loadComponent: () =>
      import('./recruiter/dashboard.component')
        .then(m => m.DashboardComponent)
  },
  {
    path: 'recruiter/candidates',
    canActivate: [roleGuard],
    data: { roles: ['recruiter', 'admin'], kind: 'candidates' },
    loadComponent: () =>
      import('./recruiter/crud.component')
        .then(m => m.CrudComponent)
  },
  {
    path: 'recruiter/clients',
    canActivate: [roleGuard],
    data: { roles: ['recruiter', 'admin'], kind: 'clients' },
    loadComponent: () =>
      import('./recruiter/crud.component')
        .then(m => m.CrudComponent)
  },
  {
    path: 'recruiter/vacancies',
    canActivate: [roleGuard],
    data: { roles: ['recruiter', 'admin'], kind: 'vacancies' },
    loadComponent: () =>
      import('./recruiter/crud.component')
        .then(m => m.CrudComponent)
  },
  {
    path: 'recruiter/pipeline',
    canActivate: [roleGuard],
    data: { roles: ['recruiter', 'admin'] },
    loadComponent: () =>
      import('./recruiter/pipeline.component')
        .then(m => m.PipelineComponent)
  },

  // Admin portal
  {
    path: 'admin',
    canActivate: [roleGuard],
    data: { roles: ['admin'] },
    loadComponent: () =>
     import('./portals/admin/admin.component')
        .then(m => m.AdminComponent)
  },

  // Common routes
  {
    path: 'forbidden',
    loadComponent: () =>
      import('./auth/forbidden.component')
        .then(m => m.ForbiddenComponent)
  },
  {
    path: 'home',
    loadComponent: () =>
      import('./auth/home.component')
        .then(m => m.HomeComponent)
  },
  {
  path: 'recruiter/english-assessment',
  canActivate: [roleGuard],
  data: {
    roles: ['recruiter', 'admin']
  },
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
  loadComponent: () =>
    import('./global-staffing/screening/screening-dashboard.component')
      .then(m => m.ScreeningDashboardComponent)
},

  // Phase 7A: Public website
  ...PUBLIC_ROUTES,

  // Unknown routes return to public homepage
  {
    path: '**',
    redirectTo: ''
  }
];