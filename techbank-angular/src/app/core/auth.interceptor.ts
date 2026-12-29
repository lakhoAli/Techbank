
import {
  HttpInterceptorFn
} from '@angular/common/http';

import { inject } from '@angular/core';

import { AuthService } from './auth.service';

export const authInterceptor: HttpInterceptorFn = (
  request,
  next
) => {

  const auth = inject(AuthService);
  const token = auth.getToken();

  if (!token) {
    return next(request);
  }

  const requestUrl = new URL(
    request.url,
    globalThis.location?.origin ?? 'http://localhost'
  );

  const isApiRequest =
    requestUrl.origin === (globalThis.location?.origin ?? requestUrl.origin) &&
    requestUrl.pathname.startsWith('/api/');

  // Never attach tokens to external URLs.
  if (!isApiRequest) {
    return next(request);
  }

  // Avoid overwriting an explicitly configured Authorization header.
  if (request.headers.has('Authorization')) {
    return next(request);
  }

  const authenticatedRequest = request.clone({
    setHeaders: {
      Authorization: `Bearer ${token}`
    }
  });

  return next(authenticatedRequest);
};
