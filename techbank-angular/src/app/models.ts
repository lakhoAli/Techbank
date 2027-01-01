export interface Job {id:string;jobTitle:string;companyName?:string;jobDescription?:string;jobCategory?:string;employmentType?:string;experienceLevel?:string;location?:string;remote?:boolean;salaryMin?:number;salaryMax?:number;requiredSkills?:string;applicationUrl:string;publishedAt?:string;expiresAt?:string;status:string;}
export interface Candidate {id?:string;email:string;skills:string;yearsExperience:number|null;preferredLocation:string;remoteOnly:boolean;preferredCategory:string;preferredEmployment:string;minSalary:number|null;notificationsOptIn:boolean;whatsappNumber:string;whatsappOptIn:boolean;}
export interface Match {jobId:string;title:string;score:number;}
export interface ApprovalEvent {id:string;jobId:string;actor:string;action:string;reason?:string;createdAt:string;}
export type OutboxMetrics = Record<'ready'|'retry'|'leased'|'sent'|'dead',number>;
