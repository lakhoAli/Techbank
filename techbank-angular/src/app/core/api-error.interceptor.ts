import { HttpErrorResponse, HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { Router } from '@angular/router';
import { catchError, throwError } from 'rxjs';
import { AuthService } from './auth.service';
export const apiErrorInterceptor:HttpInterceptorFn=(request,next)=>{
 const auth=inject(AuthService),router=inject(Router);
 return next(request).pipe(catchError((error:unknown)=>{
  if(error instanceof HttpErrorResponse && request.url.startsWith('/api/') && error.status===401 && !request.url.endsWith('/auth/login') && !request.url.endsWith('/auth/register')){
   auth.logout();void router.navigateByUrl('/login');
  }
  return throwError(()=>error);
 }));
};
