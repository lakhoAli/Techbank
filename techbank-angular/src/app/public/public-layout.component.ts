import { Component } from '@angular/core';
import { RouterOutlet } from '@angular/router';

import { PublicHeaderComponent } from './public-header.component';
import { PublicFooterComponent } from './public-footer.component';

@Component({
  selector: 'app-public-layout',
  standalone: true,

  imports: [
    RouterOutlet,
    PublicHeaderComponent,
    PublicFooterComponent
  ],

  template: `

    <!-- Accessibility: Skip Navigation -->
    <a
      class="skip-link"
      href="#main-content">
      Skip to content
    </a>

    <!-- =====================================
         PUBLIC WEBSITE HEADER
         ===================================== -->

    <tb-public-header></tb-public-header>

    <!-- =====================================
         PUBLIC WEBSITE CONTENT
         ===================================== -->

    <main
      id="main-content"
      class="public-main"
      tabindex="-1">

      <router-outlet></router-outlet>

    </main>

    <!-- =====================================
         PUBLIC WEBSITE FOOTER
         ===================================== -->

    <tb-public-footer></tb-public-footer>

  `
})
export class PublicLayoutComponent {}
