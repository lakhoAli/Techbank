// Merge these routes into PUBLIC_ROUTES.children, replacing ONLY matching InfoPageComponent placeholders.
// Import the standalone page components below into public.routes.ts.
import { HireTalentPageComponent } from './hire-talent.component';
import { AboutPageComponent } from './about.component';
import { VerifiedTalentPageComponent } from './verified-talent.component';
import { StaffingSolutionsPageComponent } from './staffing-solutions.component';
import { ContactPageComponent } from './contact.component';

export const PHASE8_PAGE_ROUTES = [
 {path:'hire-talent',component:HireTalentPageComponent,title:'Hire Pakistani Remote Talent | TechBank Global'},
 {path:'about',component:AboutPageComponent,title:'About TechBank Global | Pakistan Talent to the World'},
 {path:'verified-talent',component:VerifiedTalentPageComponent,title:'Verified Talent Screening | TechBank Global'},
 {path:'staffing-solutions',component:StaffingSolutionsPageComponent,title:'Global Staffing Solutions | TechBank Global'},
 {path:'contact',component:ContactPageComponent,title:'Contact TechBank Global'}
];
