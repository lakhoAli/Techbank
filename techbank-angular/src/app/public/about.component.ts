import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';

@Component({
  selector: 'app-about-page',
  standalone: true,
  imports: [RouterLink],
  template: `
    <main class="p8-about-page">

      <!-- HERO -->
      <section class="p8-about-hero">
        <div class="p8-container p8-about-hero-grid">

          <div class="p8-about-copy">
            <span class="p8-about-eyebrow">
              ABOUT TECHBANK GLOBAL
            </span>

            <h1>
              Pakistan talent.<br>
              <span>Global possibilities.</span>
            </h1>

            <p class="p8-about-lead">
              TechBank Global (Private) Limited connects
              international businesses with skilled Pakistani
              remote professionals through structured recruitment,
              technical evaluation, and human-led screening.
            </p>

            <div class="p8-about-actions">
              <a routerLink="/verified-talent"
                 class="p8-about-btn p8-about-btn-primary">
                Explore Verified Talent
                <span aria-hidden="true">→</span>
              </a>

              <a routerLink="/jobs"
                 class="p8-about-btn p8-about-btn-outline">
                Explore Opportunities
              </a>
            </div>
          </div>

          <div class="p8-about-visual">
            <div class="p8-about-logo-card">
              <img
                src="assets/images/TechBankGlobal.png"
                alt="TechBank Global company logo"
                class="p8-about-logo"
              >

              <div class="p8-about-logo-caption">
                PAKISTAN TALENT TO THE WORLD
              </div>
            </div>
          </div>

        </div>
      </section>

      <!-- MISSION AND VISION -->
      <section class="p8-about-section">
        <div class="p8-container">

          <div class="p8-about-section-heading">
            <span class="p8-about-eyebrow">WHO WE ARE</span>
            <h2>Connecting talent with opportunity</h2>
            <p>
              We believe skilled professionals should have access
              to meaningful international opportunities regardless
              of geographical boundaries.
            </p>
          </div>

          <div class="p8-about-cards">

            <article class="p8-about-card">
              <div class="p8-about-card-icon">◎</div>
              <h3>Our Mission</h3>
              <p>
                Build a credible bridge between Pakistani
                professionals and international businesses
                through transparent and structured recruitment.
              </p>
            </article>

            <article class="p8-about-card">
              <div class="p8-about-card-icon">◈</div>
              <h3>Our Vision</h3>
              <p>
                Help create a future where Pakistani professionals
                can contribute their skills to businesses
                around the world.
              </p>
            </article>

            <article class="p8-about-card">
              <div class="p8-about-card-icon">✓</div>
              <h3>Our Values</h3>
              <p>
                Integrity, transparency, professional excellence,
                fair opportunity, and respect for both
                employers and candidates.
              </p>
            </article>

          </div>
        </div>
      </section>

      <!-- RECRUITMENT PROCESS -->
      <section class="p8-about-section p8-about-soft">
        <div class="p8-container">

          <div class="p8-about-section-heading">
            <span class="p8-about-eyebrow">OUR APPROACH</span>
            <h2>A thoughtful approach to global hiring</h2>
            <p>
              Combining human expertise with structured
              assessments and technology-assisted workflows.
            </p>
          </div>

          <div class="p8-about-steps">

            <article class="p8-about-step">
              <span class="p8-about-step-number">01</span>
              <h3>Talent Discovery</h3>
              <p>
                Identify Pakistani professionals whose
                experience and capabilities align with
                international business requirements.
              </p>
            </article>

            <article class="p8-about-step">
              <span class="p8-about-step-number">02</span>
              <h3>Structured Evaluation</h3>
              <p>
                Assess relevant technical capabilities,
                English communication, and readiness
                for remote collaboration.
              </p>
            </article>

            <article class="p8-about-step">
              <span class="p8-about-step-number">03</span>
              <h3>Employer Connection</h3>
              <p>
                Introduce suitable professionals to employers,
                who retain responsibility for final
                hiring decisions.
              </p>
            </article>

          </div>
        </div>
      </section>

      <!-- TRUST SECTION -->
      <section class="p8-about-section">
        <div class="p8-container p8-about-trust">

          <div>
            <span class="p8-about-eyebrow">
              WHY TECHBANK GLOBAL
            </span>

            <h2>Trust starts with transparency</h2>

            <p>
              Our approach emphasizes clearly defined
              screening criteria, professional communication,
              and documented assessment outcomes.
            </p>

            <ul class="p8-about-checklist">
              <li>Human-led candidate evaluation</li>
              <li>Technical capability assessment</li>
              <li>English communication assessment</li>
              <li>Remote-work readiness screening</li>
              <li>Transparent screening scope</li>
            </ul>

            <p class="p8-about-disclaimer">
              Assessment completion and verification claims
              are made only when supported by documented records.
            </p>
          </div>

          <aside class="p8-about-trust-card">
            <img
              src="assets/images/TechBankGlobal.png"
              alt="TechBank Global"
            >

            <span>OUR COMMITMENT</span>

            <h3>
              Human-led evaluation.<br>
              Global opportunity.
            </h3>

            <p>
              Helping businesses discover professional talent
              while supporting Pakistani professionals
              in accessing international opportunities.
            </p>

            <a routerLink="/contact">
              Start a Conversation →
            </a>
          </aside>

        </div>
      </section>

      <!-- FINAL CTA -->
      <section class="p8-about-final-cta">
        <div class="p8-container">
          <span>LET'S CONNECT</span>

          <h2>
            Great opportunities begin<br>
            with the right connection.
          </h2>

          <p>
            Whether you're looking for remote professionals
            or exploring international career opportunities,
            TechBank Global is here to connect.
          </p>

          <div class="p8-about-actions p8-about-actions-center">
            <a routerLink="/contact"
               class="p8-about-btn p8-about-btn-light">
              Contact Us →
            </a>

            <a routerLink="/jobs"
               class="p8-about-btn p8-about-btn-ghost">
              Explore Jobs
            </a>
          </div>
        </div>
      </section>

    </main>
  `,
  styleUrls: ['./about-page.component.css']
})
export class AboutPageComponent {}
