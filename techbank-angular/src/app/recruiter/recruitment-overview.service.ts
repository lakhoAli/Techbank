import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
export type OverviewResponse = Record<string, unknown>;
@Injectable({providedIn:'root'})
export class RecruitmentOverviewService {
 private readonly http=inject(HttpClient);
 getOverview(){return this.http.get<OverviewResponse>('/api/recruitment/overview');}
}
