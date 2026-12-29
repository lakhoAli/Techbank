
import {
  HttpErrorResponse,
  HttpInterceptorFn
} from '@angular/common/http';

import { inject } from '@angular/core';
import { Router } from '@angular/router';

import {
  catchError,
  throwError
} from 'rxjs';

import { AuthService } from './auth.service';

let authenticationRedirectInProgress = false;

export const apiErrorInterceptor: HttpInterceptorFn = (
  request,
  next
) => {

  const auth = inject(AuthService);
  const router = inject(Router);

  return next(request).pipe(

    catchError((error: unknown) => {

      if (!(error instanceof HttpErrorResponse)) {
        return throwError(() => error);
      }

      const requestUrl = new URL(
        request.url,
        globalThis.location?.origin ?? 'http://localhost'
      );

      const isApiRequest =
        requestUrl.pathname.startsWith('/api/');

      if (!isApiRequest) {
        return throwError(() => error);
      }

      const isLoginOrRegister =
        requestUrl.pathname.endsWith('/auth/login') ||
        requestUrl.pathname.endsWith('/auth/register');

      // Unauthorized: session expired or invalid token.
      if (
        error.status === 401 &&
        !isLoginOrRegister &&
        !authenticationRedirectInProgress
      ) {

        authenticationRedirectInProgress = true;

        auth.logout();

        void router.navigateByUrl('/login').finally(() => {
          authenticationRedirectInProgress = false;
        });
      }

      // Forbidden: authenticated but insufficient permission.
      if (
        error.status === 403 &&
        !authenticationRedirectInProgress
      ) {

        authenticationRedirectInProgress = true;

        void router.navigateByUrl('/forbidden').finally(() => {
          authenticationRedirectInProgress = false;
        });
      }

      return throwError(() => error);

    })

  );
};
