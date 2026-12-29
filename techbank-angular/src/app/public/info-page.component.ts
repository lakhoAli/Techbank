import { Component, inject } from '@angular/core';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { toSignal } from '@angular/core/rxjs-interop';
import { map } from 'rxjs';

@Component({
  selector: 'app-info-page',
  standalone: true,
  imports: [RouterLink],
  template: `
    <main class="p8-info-page">

      <!-- HERO SECTION -->
      <section class="p8-info-hero">
        <div class="p8-container p8-info-hero-grid">

          <div class="p8-info-hero-copy">

            <span class="p8-info-eyebrow">
              TECHBANK GLOBAL
            </span>

            <h1>{{ pageData().title }}</h1>

            <p>
              {{ pageData().description }}
            </p>

            <div class="p8-info-actions">

              <a
                routerLink="/register"
                class="p8-info-btn p8-info-btn-primary"
              >
                Get Started →
              </a>

              <a
                routerLink="/contact"
                class="p8-info-btn p8-info-btn-outline"
              >
                Contact Us
              </a>

            </div>

            <div class="p8-info-hero-note">
              Pakistan talent.
              Global possibilities.
            </div>

          </div>

          <div class="p8-info-hero-visual">

            <div class="p8-info-logo-card">

              <img
                src="assets/images/TechBankGlobal.png"
                alt="TechBank Global company logo"
                class="p8-info-logo"
              >

              <span class="p8-info-logo-caption">
                PAKISTAN TALENT TO THE WORLD
              </span>

              <p>
                Connecting people.
                Creating opportunities.
              </p>

            </div>

          </div>

        </div>
      </section>

      <!-- INTRO SECTION -->
      <section class="p8-info-section">

        <div class="p8-container">

          <div class="p8-info-section-heading">

            <span class="p8-info-eyebrow">
              EXPLORE TECHBANK GLOBAL
            </span>

            <h2>
              Connecting talent with opportunity
            </h2>

            <p>
              We help Pakistani professionals pursue
              international career opportunities
              while supporting global businesses
              with remote talent solutions.
            </p>

          </div>

          <!-- FEATURE CARDS -->
          <div class="p8-info-feature-grid">

            <!-- CAREERS -->
            <article class="p8-info-feature-card">

              <div class="p8-info-feature-icon">

                <svg viewBox="0 0 24 24" aria-hidden="true">
                  <rect x="3" y="7" width="18" height="14" rx="2"/>
                  <path d="M8 7V5a2 2 0 012-2h4a2 2 0 012 2v2"/>
                  <path d="M3 12h18"/>
                </svg>

              </div>

              <h3>Career Opportunities</h3>

              <p>
                Explore international remote roles,
                discover career opportunities,
                and connect with businesses
                seeking Pakistani professionals.
              </p>

              <a routerLink="/jobs">
                Explore Jobs →
              </a>

            </article>

            <!-- VERIFIED TALENT -->
            <article class="p8-info-feature-card">

              <div class="p8-info-feature-icon">

                <svg viewBox="0 0 24 24" aria-hidden="true">
                  <path d="M12 22s8-4 8-11V5l-8-3-8 3v6c0 7 8 11 8 11z"/>
                  <path d="M9 12l2 2 4-4"/>
                </svg>

              </div>

              <h3>Evaluated Professionals</h3>

              <p>
                Learn about structured technical
                evaluation, English communication
                assessment, and remote-work
                readiness screening.
              </p>

              <a routerLink="/verified-talent">
                Explore Our Screening Process →
              </a>

            </article>

            <!-- AI CAREER -->
            <article class="p8-info-feature-card">

              <div class="p8-info-feature-icon">

                <svg viewBox="0 0 24 24" aria-hidden="true">
                  <path d="M12 3l1.9 5.8L20 11l-6.1 2.2L12 19l-1.9-5.8L4 11l6.1-2.2L12 3z"/>
                  <path d="M19 14l1.2 3.2L23 18.5l-2.8 1.2L19 22l-1.2-2.3-2.8-1.2 2.8-1.3L19 14z"/>
                </svg>

              </div>

              <h3>Career Development</h3>

              <p>
                Explore AI-assisted career tools
                for resume preparation,
                job matching, and
                interview readiness.
              </p>

              <a routerLink="/ai-career">
                Explore AI Career Tools →
              </a>

            </article>

          </div>

        </div>

      </section>

      <!-- EMPLOYER SECTION -->
      <section class="p8-info-section p8-info-soft">

        <div class="p8-container p8-info-employer-grid">

          <div class="p8-info-employer-copy">

            <span class="p8-info-eyebrow">
              FOR GLOBAL EMPLOYERS
            </span>

            <h2>
              Build remote teams
              with Pakistani professionals
            </h2>

            <p>
              TechBank Global aims to connect
              international businesses with
              skilled Pakistani professionals
              through structured recruitment
              and transparent screening.
            </p>

            <ul class="p8-info-checklist">

              <li>Role-specific technical evaluation</li>
              <li>English communication assessment</li>
              <li>Remote-work readiness screening</li>
              <li>Relevant candidate shortlisting</li>
              <li>Employer-led hiring decisions</li>

            </ul>

            <a
              routerLink="/hire-talent"
              class="p8-info-btn p8-info-btn-primary"
            >
              Explore Hiring Solutions →
            </a>

          </div>

          <div class="p8-info-employer-visual">

            <div class="p8-info-employer-card">

              <img
                src="assets/images/TechBankGlobal.png"
                alt="TechBank Global logo"
              >

              <span>
                PAKISTAN TALENT TO THE WORLD
              </span>

              <h3>
                Human-led evaluation.<br>
                Global opportunity.
              </h3>

              <p>
                Supporting meaningful connections
                between international employers
                and Pakistani remote professionals.
              </p>

              <a routerLink="/contact">
                Start a Conversation →
              </a>

            </div>

          </div>

        </div>

      </section>

      <!-- HOW WE WORK -->
      <section class="p8-info-section">

        <div class="p8-container">

          <div class="p8-info-section-heading">

            <span class="p8-info-eyebrow">
              OUR APPROACH
            </span>

            <h2>
              A transparent approach to global opportunity
            </h2>

            <p>
              We emphasize structured processes,
              professional communication,
              and informed hiring decisions.
            </p>

          </div>

          <div class="p8-info-process-grid">

            <article class="p8-info-process-card">

              <span class="p8-info-process-number">
                01
              </span>

              <h3>Understand Requirements</h3>

              <p>
                Identify role expectations,
                technical requirements,
                experience levels,
                and remote-working preferences.
              </p>

            </article>

            <article class="p8-info-process-card">

              <span class="p8-info-process-number">
                02
              </span>

              <h3>Evaluate Relevant Talent</h3>

              <p>
                Review professional capabilities
                through defined screening
                and assessment criteria.
              </p>

            </article>

            <article class="p8-info-process-card">

              <span class="p8-info-process-number">
                03
              </span>

              <h3>Connect and Decide</h3>

              <p>
                Introduce suitable professionals
                while employers retain
                responsibility for final
                hiring decisions.
              </p>

            </article>

          </div>

        </div>

      </section>

      <!-- FINAL CTA -->
      <section class="p8-info-final-cta">

        <div class="p8-container">

          <span>
            YOUR NEXT OPPORTUNITY STARTS HERE
          </span>

          <h2>
            Let's build a global future together.
          </h2>

          <p>
            Whether you're an employer seeking
            remote professionals or a candidate
            exploring international opportunities,
            TechBank Global is here to connect.
          </p>

          <div class="p8-info-actions p8-info-actions-center">

            <a
              routerLink="/register"
              class="p8-info-btn p8-info-btn-light"
            >
              Get Started →
            </a>

            <a
              routerLink="/contact"
              class="p8-info-btn p8-info-btn-ghost"
            >
              Contact Us
            </a>

          </div>

        </div>

      </section>

      <!-- PHASE NOTICE -->
      <section class="p8-info-phase-notice">

        <div class="p8-container">

          <p>
            <strong>Phase 7A Notice:</strong>
            This page currently provides public information.
            Existing portal features remain available
            after sign-in.
          </p>

        </div>

      </section>

    </main>
  `,
  styleUrls: ['./info-page.component.css']
})
export class InfoPageComponent {

  private readonly route = inject(ActivatedRoute);

  readonly pageData = toSignal(
    this.route.data.pipe(
      map(data => ({
        title: data['title'] || 'Global Opportunities',
        description:
          data['description'] ||
          'Connecting Pakistani professionals with international opportunities.'
      }))
    ),
    {
      initialValue: {
        title: this.route.snapshot.data['title'] || 'Global Opportunities',
        description:
          this.route.snapshot.data['description'] ||
          'Connecting Pakistani professionals with international opportunities.'
      }
    }
  );
}