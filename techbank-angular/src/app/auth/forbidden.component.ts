import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';
@Component({standalone:true,imports:[RouterLink],template:`<section class="auth-card"><h1>Access denied</h1><p>Your account does not have permission to open this page.</p><a routerLink="/login">Sign in with another account</a></section>`})
export class ForbiddenComponent {}
