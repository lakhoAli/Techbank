// Merge into existing role-protected routes. Guards are placeholders from your app.
// Candidate route:
// { path:'voice-interview', canActivate:[candidateGuard], loadComponent:()=>import('./voice-interview/voice-interview.component').then(m=>m.VoiceInterviewComponent) }
// Recruiter route:
// { path:'interview-assessments', canActivate:[recruiterGuard], loadComponent:()=>import('./recruiter-assessments/recruiter-assessments.component').then(m=>m.RecruiterAssessmentsComponent) }
