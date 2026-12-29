import { Routes } from '@angular/router';
export const MOCK_INTERVIEW_ROUTES: Routes = [
  {path:'',loadComponent:()=>import('./mock-interview.component').then(m=>m.MockInterviewComponent)}
];
// In your existing authenticated candidate routes:
// { path: 'mock-interview', canActivate: [candidateGuard], loadChildren: () => import('./mock-interview/mock-interview.routes').then(m => m.MOCK_INTERVIEW_ROUTES) }
// Ensure provideHttpClient(withInterceptors([existingAuthInterceptor])) is configured.
