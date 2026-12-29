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
    <div class="p8-public-layout">

      <!-- ACCESSIBILITY -->
      <a
        class="p8-skip-link"
        href="#main-content"
      >
        Skip to main content
      </a>

      <!-- PUBLIC HEADER -->
      <tb-public-header></tb-public-header>

      <!-- MAIN CONTENT -->
      <main
        id="main-content"
        class="p8-public-main"
        tabindex="-1"
      >
        <router-outlet></router-outlet>
      </main>

      <!-- PUBLIC FOOTER -->
      <tb-public-footer></tb-public-footer>

    </div>
  `,

  styleUrls: ['./public-layout.component.css']
})
export class PublicLayoutComponent {}