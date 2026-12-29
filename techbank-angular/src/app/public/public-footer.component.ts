import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';

@Component({
  selector: 'tb-public-footer',
  standalone: true,
  imports: [RouterLink],
  template: `
    <footer class="p8-footer">

      <div class="p8-footer-container">

        <!-- MAIN FOOTER -->
        <div class="p8-footer-main">

          <!-- BRAND -->
          <div class="p8-footer-brand">

            <a
              routerLink="/"
              class="p8-footer-logo"
              aria-label="TechBank Global Home"
            >

              <div class="p8-footer-logo-image">
                <img
                  src="assets/images/TechBankGlobal.png"
                  alt="TechBank Global company logo"
                >
              </div>

              <div class="p8-footer-logo-text">
                <strong>
                  TechBank <span>Global</span>
                </strong>

                <small>
                  PAKISTAN TALENT TO THE WORLD
                </small>
              </div>

            </a>

            <p class="p8-footer-description">
              TechBank Global (Private) Limited connects
              international businesses with skilled Pakistani
              remote professionals through structured recruitment,
              technical evaluation, communication assessment,
              and remote-work readiness screening.
            </p>

            <div class="p8-footer-brand-tagline">
              <span class="p8-footer-tagline-icon">
                ✦
              </span>

              Pakistan Talent to the World
            </div>

          </div>

          <!-- EXPLORE -->
          <nav
            class="p8-footer-links"
            aria-label="Explore TechBank Global"
          >

            <h3>Explore</h3>

            <a routerLink="/jobs">
              Find Jobs
            </a>

            <a routerLink="/ai-career">
              AI Career Services
            </a>

            <a routerLink="/about">
              About Us
            </a>

            <a routerLink="/verified-talent">
              Verified Talent
            </a>

          </nav>

          <!-- BUSINESS -->
          <nav
            class="p8-footer-links"
            aria-label="Business Services"
          >

            <h3>For Business</h3>

            <a routerLink="/hire-talent">
              Hire Talent
            </a>

            <a routerLink="/staffing-solutions">
              Staffing Solutions
            </a>

            <a routerLink="/contact">
              Contact Us
            </a>

            <a routerLink="/verified-talent">
              Our Screening Process
            </a>

          </nav>

          <!-- ACCOUNT -->
          <div class="p8-footer-account">

            <h3>Your Account</h3>

            <div class="p8-footer-account-links">

              <a routerLink="/login">
                Log In
              </a>

              <a routerLink="/register">
                Create an Account
              </a>

            </div>

            <div class="p8-footer-account-card">

              <span>
                READY FOR YOUR NEXT OPPORTUNITY?
              </span>

              <p>
                Explore global career opportunities
                or connect with us about
                your hiring requirements.
              </p>

              <a routerLink="/contact">
                Start a Conversation →
              </a>

            </div>

          </div>

        </div>

        <!-- FOOTER DIVIDER -->
        <div class="p8-footer-divider"></div>

        <!-- FOOTER BOTTOM -->
        <div class="p8-footer-bottom">

          <p>
            © {{ year }} TechBank Global (Private) Limited.
            All rights reserved.
          </p>

          <div class="p8-footer-bottom-links">

            <a routerLink="/about">
              About
            </a>

            <a routerLink="/contact">
              Contact
            </a>

            <a routerLink="/jobs">
              Careers
            </a>

          </div>

        </div>

      </div>

    </footer>
  `,
  styleUrls: ['./public-footer.component.css']
})
export class PublicFooterComponent {

  readonly year = new Date().getFullYear();

}