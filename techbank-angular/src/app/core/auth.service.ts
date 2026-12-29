
import {
  Injectable,
  inject,
  signal
} from '@angular/core';

import {
  HttpClient
} from '@angular/common/http';

import {
  PLATFORM_ID
} from '@angular/core';

import {
  isPlatformBrowser
} from '@angular/common';

import {
  Observable,
  of,
  tap,
  map,
  catchError,
  finalize,
  shareReplay,
  throwError
} from 'rxjs';

export interface User {
  id: number;
  name: string;
  email: string;
  role: 'candidate' | 'recruiter' | 'admin';
  status: string;
  candidate_id?: number | null;
  created_at?: string;
}

export interface TokenResponse {
  token: string;
  user: User;
}

export interface RegisterRequest {
  name: string;
  email: string;
  password: string;
  role: 'candidate' | 'recruiter';
}

@Injectable({
  providedIn: 'root'
})
export class AuthService {

  private readonly http = inject(HttpClient);
  private readonly platformId = inject(PLATFORM_ID);

  private readonly isBrowser = isPlatformBrowser(this.platformId);

  private readonly TOKEN_KEY = 'techbank_token';

  readonly user = signal<User | null>(null);

  private token: string | null = null;

  private restoreRequest: Observable<boolean> | null = null;

  constructor() {
    this.token = this.readStoredToken();
  }

  // ---------------------------------------
  // Token management
  // ---------------------------------------

  private readStoredToken(): string | null {
    if (!this.isBrowser) {
      return null;
    }

    try {
      return sessionStorage.getItem(this.TOKEN_KEY);
    } catch {
      return null;
    }
  }

  private saveToken(token: string): void {
    this.token = token;

    if (!this.isBrowser) {
      return;
    }

    try {
      sessionStorage.setItem(this.TOKEN_KEY, token);
    } catch {
      // Token remains in memory for this application session.
    }
  }

  getToken(): string | null {
    return this.token;
  }

  // ---------------------------------------
  // User validation
  // ---------------------------------------

  private isActive(user: User): boolean {
    return user.status?.trim().toLowerCase() === 'active';
  }

  private isValidUser(user: User): boolean {
    return !!(
      user &&
      Number.isInteger(user.id) &&
      user.name &&
      user.email &&
      ['candidate', 'recruiter', 'admin'].includes(user.role)
    );
  }

  // ---------------------------------------
  // Login
  // ---------------------------------------

  login(
    email: string,
    password: string
  ): Observable<TokenResponse> {

    return this.http.post<TokenResponse>(
      '/api/auth/login',
      {
        email: email.trim().toLowerCase(),
        password
      }
    ).pipe(

      map(result => {

        if (
          !result?.token ||
          typeof result.token !== 'string' ||
          !this.isValidUser(result.user)
        ) {
          throw new Error('Invalid authentication response.');
        }

        return result;
      }),

      tap(result => {
        this.saveToken(result.token);
        this.user.set(result.user);
      })

    );
  }

  // ---------------------------------------
  // Registration
  // ---------------------------------------

  register(
    input: RegisterRequest
  ): Observable<unknown> {

    return this.http.post<unknown>(
      '/api/auth/register',
      {
        ...input,
        name: input.name.trim(),
        email: input.email.trim().toLowerCase()
      }
    );
  }

  // ---------------------------------------
  // Restore existing session
  // ---------------------------------------

  restore(): Observable<boolean> {

    if (this.user()) {
      return of(true);
    }

    if (!this.token) {
      return of(false);
    }

    // Reuse an ongoing restoration request.
    if (this.restoreRequest) {
      return this.restoreRequest;
    }

    const request = this.http.get<User>(
      '/api/auth/me'
    ).pipe(

      map(user => {

        if (
          !this.isValidUser(user) ||
          !this.isActive(user)
        ) {
          this.logout();
          return false;
        }

        this.user.set(user);

        return true;
      }),

      catchError(() => {
        this.logout();
        return of(false);
      }),

      finalize(() => {
        this.restoreRequest = null;
      }),

      shareReplay({
        bufferSize: 1,
        refCount: false
      })

    );

    this.restoreRequest = request;

    return request;
  }

  // ---------------------------------------
  // Logout
  // ---------------------------------------

  logout(): void {

    this.token = null;

    this.user.set(null);

    this.restoreRequest = null;

    if (!this.isBrowser) {
      return;
    }

    try {
      sessionStorage.removeItem(this.TOKEN_KEY);
    } catch {
      // Continue logout even if browser storage is unavailable.
    }
  }
}
