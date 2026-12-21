export type CriterionKey = 'clarity' | 'comprehension' | 'writing' | 'professionalism' | 'interaction';
export interface Criterion { key: CriterionKey; label: string; description: string; }
export interface AssessmentRecord {
  schemaVersion: 1;
  assessmentId: string;
  candidateReference: string;
  assessorName: string;
  assessedAt: string;
  scenario: string;
  candidateResponse: string;
  scores: Record<CriterionKey, number>;
  total: number;
  percentage: number;
  recommendation: 'Strong' | 'Developing' | 'Further review';
  notes: string;
  assessmentType: 'human-reviewed';
  verificationStatus: 'draft-local-only';
}
export const CRITERIA: Criterion[] = [
  {key:'clarity',label:'Clarity and organization',description:'Clear, logical explanation with relevant examples.'},
  {key:'comprehension',label:'Understanding',description:'Accurately addresses the question and clarifies ambiguity.'},
  {key:'writing',label:'Written English',description:'Grammar, vocabulary, and readable professional writing.'},
  {key:'professionalism',label:'Professional tone',description:'Appropriate, respectful language for client communication.'},
  {key:'interaction',label:'Collaboration readiness',description:'Communicates next steps, risks, and updates for remote work.'}
];
export const SCENARIOS = [
  {name:'Client status update',prompt:'Write a short update to a UK client: the API integration is one day late due to an unexpected dependency. Explain the issue, the next action, and when you will update them.'},
  {name:'Clarifying requirements',prompt:'An international client says: “Make the dashboard faster.” Write a professional reply asking the most important clarifying questions before work starts.'},
  {name:'Remote-team handover',prompt:'Write an asynchronous handover for a teammate in another timezone. Describe what is finished, what is blocked, and what they should do next.'}
];
export function recommendation(total:number): AssessmentRecord['recommendation'] {
  return total >= 20 ? 'Strong' : total >= 15 ? 'Developing' : 'Further review';
}
