import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { map } from 'rxjs';
import { AuthService } from './auth.service';
export const roleGuard:CanActivateFn=(route)=>{
 const auth=inject(AuthService),router=inject(Router);
 const allowed=route.data['roles'] as string[];
 const verify=()=>{
  const user=auth.user();
  if(!user)return router.createUrlTree(['/login']);
  if(user.status!=='Active')return router.createUrlTree(['/forbidden']);
  return allowed.includes(user.role)?true:router.createUrlTree(['/forbidden']);
 };
 return auth.user()?verify():auth.restore().pipe(map(()=>verify()));
};
