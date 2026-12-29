
import { Injectable, inject } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable } from 'rxjs';

export interface Client {
  id: number;
  name: string;
  industry: string;
  location: string;
  website: string;
  contact_name: string;
  contact_email: string;
  contact_phone: string;
  status: string;
  notes: string;
}

export interface Contact {
  id: number;
  client_id: number;
  name: string;
  title: string;
  email: string;
  phone: string;
  is_primary: boolean;
  notes: string;
}

export interface Opportunity {
  id: number;
  client_id: number;
  title: string;
  estimated_value: number;
  currency: string;
  stage: string;
  expected_close_date: string;
  owner: string;
  notes: string;
}

export interface Contract {
  id: number;
  client_id: number;
  reference: string;
  title: string;
  type: string;
  start_date: string;
  end_date: string;
  fee_type: string;
  fee_value: number;
  currency: string;
  status: string;
  notes: string;
}

export interface Activity {
  id: number;
  client_id: number;
  type: string;
  subject: string;
  description: string;
  occurred_at: string;
  created_by: string;
}

export type CrmEntity =
  | 'contacts'
  | 'opportunities'
  | 'contracts'
  | 'activities';

export type CrmRecord =
  | Contact
  | Opportunity
  | Contract
  | Activity;

export interface ClientOverview {
  [key: string]: unknown;
}

@Injectable({
  providedIn: 'root'
})
export class CrmService {

  private readonly http = inject(HttpClient);
  private readonly base = '/api/recruitment';

  // -------------------------
  // Client operations
  // -------------------------

  clients(search = ''): Observable<Client[]> {
    let params = new HttpParams();

    const query = search.trim();

    if (query) {
      params = params.set('search', query);
    }

    return this.http.get<Client[]>(
      `${this.base}/clients`,
      { params }
    );
  }

  client(id: number): Observable<Client> {
    this.validateId(id, 'Client ID');

    return this.http.get<Client>(
      `${this.base}/clients/${id}`
    );
  }

  clientCreate(payload: Partial<Client>): Observable<Client> {
    return this.http.post<Client>(
      `${this.base}/clients`,
      payload
    );
  }

  clientUpdate(
    id: number,
    payload: Partial<Client>
  ): Observable<Client> {
    this.validateId(id, 'Client ID');

    return this.http.patch<Client>(
      `${this.base}/clients/${id}`,
      payload
    );
  }

  clientDelete(id: number): Observable<void> {
    this.validateId(id, 'Client ID');

    return this.http.delete<void>(
      `${this.base}/clients/${id}`
    );
  }

  // -------------------------
  // CRM entity operations
  // -------------------------

  list<T>(
    entity: CrmEntity,
    clientId: number
  ): Observable<T[]> {
    this.validateId(clientId, 'Client ID');

    return this.http.get<T[]>(
      `${this.base}/clients/${clientId}/${entity}`
    );
  }

  create<T>(
    entity: CrmEntity,
    clientId: number,
    payload: unknown
  ): Observable<T> {
    this.validateId(clientId, 'Client ID');

    return this.http.post<T>(
      `${this.base}/clients/${clientId}/${entity}`,
      payload
    );
  }

  update<T>(
    entity: CrmEntity,
    clientId: number,
    id: number,
    payload: unknown
  ): Observable<T> {
    this.validateId(clientId, 'Client ID');
    this.validateId(id, 'Record ID');

    return this.http.patch<T>(
      `${this.base}/clients/${clientId}/${entity}/${id}`,
      payload
    );
  }

  delete(
    entity: CrmEntity,
    clientId: number,
    id: number
  ): Observable<void> {
    this.validateId(clientId, 'Client ID');
    this.validateId(id, 'Record ID');

    return this.http.delete<void>(
      `${this.base}/clients/${clientId}/${entity}/${id}`
    );
  }

  // -------------------------
  // Client overview
  // -------------------------

  overview(clientId: number): Observable<ClientOverview> {
    this.validateId(clientId, 'Client ID');

    return this.http.get<ClientOverview>(
      `${this.base}/clients/${clientId}/overview`
    );
  }

  // -------------------------
  // ID validation
  // -------------------------

  private validateId(id: number, fieldName: string): void {
    if (!Number.isInteger(id) || id <= 0) {
      throw new Error(`${fieldName} must be a positive integer.`);
    }
  }
}
