
import { inject } from '@angular/core';

import {
  CanActivateFn,
  Router
} from '@angular/router';

import {
  catchError,
  map,
  of
} from 'rxjs';

import { AuthService } from './auth.service';

export const roleGuard: CanActivateFn = (route) => {

  const auth = inject(AuthService);
  const router = inject(Router);

  const allowedRoles = route.data['roles'] as string[] | undefined;

  const verifyAccess = () => {

    const user = auth.user();

    // User is not authenticated.
    if (!user) {
      return router.createUrlTree(['/login']);
    }

    // User account is not active.
    if (user.status?.toLowerCase() !== 'active') {
      return router.createUrlTree(['/forbidden']);
    }

    // Missing or empty role configuration.
    if (!allowedRoles?.length) {
      return router.createUrlTree(['/forbidden']);
    }

    // Check user role.
    const userRole = user.role?.toLowerCase();

    const hasPermission = allowedRoles.some(
      role => role.toLowerCase() === userRole
    );

    return hasPermission
      ? true
      : router.createUrlTree(['/forbidden']);
  };

  // Already authenticated: verify immediately.
  if (auth.user()) {
    return verifyAccess();
  }

  // Restore session before checking permissions.
  return auth.restore().pipe(

    map(() => verifyAccess()),

    catchError(() => {
      auth.logout();

      return of(
        router.createUrlTree(['/login'])
      );
    })

  );
};
