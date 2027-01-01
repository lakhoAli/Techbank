import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';

@Component({
  selector: 'app-home',
  standalone: true,
  imports: [RouterLink],
  template: `
    <main class="p8-home">

      <!-- HERO SECTION -->
      <section class="p8-home-hero">
        <div class="p8-container p8-home-hero-grid">

          <div class="p8-home-hero-copy">

            <span class="p8-home-eyebrow">
              PAKISTAN TALENT TO THE WORLD
            </span>

            <h1>
              Connecting Pakistani talent
              with <span>global opportunities.</span>
            </h1>

            <p>
              TechBank Global (Private) Limited connects
              international businesses with skilled Pakistani
              remote professionals through human-led recruitment,
              structured technical evaluation, English communication
              assessment, and remote-work readiness screening.
            </p>

            <div class="p8-home-actions">

              <a
                routerLink="/jobs"
                class="p8-home-btn p8-home-btn-primary"
              >
                Explore Jobs →
              </a>

              <a
                routerLink="/hire-talent"
                class="p8-home-btn p8-home-btn-outline"
              >
                Hire Talent
              </a>

            </div>

            <div class="p8-home-hero-note">
              Human-led recruitment.
              Structured evaluation.
              Global connections.
            </div>

          </div>

          <div class="p8-home-hero-visual">

            <div class="p8-home-logo-card">

              <img
                src="assets/images/TechBankGlobal.png"
                alt="TechBank Global company logo"
                class="p8-home-logo"
              >

              <span class="p8-home-logo-caption">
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

      <!-- SERVICES -->
      <section class="p8-home-section">

        <div class="p8-container">

          <div class="p8-home-section-heading">

            <span class="p8-home-eyebrow">
              WHAT WE DO
            </span>

            <h2>
              Connecting talent, businesses,
              and opportunities
            </h2>

            <p>
              We support international employers
              seeking remote professionals and
              Pakistani candidates pursuing
              global career opportunities.
            </p>

          </div>

          <div class="p8-home-services-grid">

            <!-- JOB SEEKERS -->
            <article class="p8-home-service-card">

              <div class="p8-home-service-icon">
                <svg viewBox="0 0 24 24" aria-hidden="true">
                  <rect x="3" y="7" width="18" height="14" rx="2"/>
                  <path d="M8 7V5a2 2 0 012-2h4a2 2 0 012 2v2"/>
                  <path d="M3 12h18"/>
                </svg>
              </div>

              <h3>International Career Opportunities</h3>

              <p>
                Explore available remote positions
                and discover opportunities to work
                with international businesses.
              </p>

              <a routerLink="/jobs">
                Explore Jobs →
              </a>

            </article>

            <!-- EMPLOYERS -->
            <article class="p8-home-service-card">

              <div class="p8-home-service-icon">
                <svg viewBox="0 0 24 24" aria-hidden="true">
                  <circle cx="12" cy="12" r="9"/>
                  <path d="M3 12h18"/>
                  <path d="M12 3a15 15 0 010 18"/>
                  <path d="M12 3a15 15 0 000 18"/>
                </svg>
              </div>

              <h3>Remote Talent Recruitment</h3>

              <p>
                Discover Pakistani professionals
                through structured recruitment,
                candidate screening,
                and relevant shortlisting.
              </p>

              <a routerLink="/hire-talent">
                Hire Talent →
              </a>

            </article>

            <!-- AI TOOLS -->
            <article class="p8-home-service-card">

              <div class="p8-home-service-icon">
                <svg viewBox="0 0 24 24" aria-hidden="true">
                  <path d="M12 3l1.9 5.8L20 11l-6.1 2.2L12 19l-1.9-5.8L4 11l6.1-2.2L12 3z"/>
                  <path d="M19 14l1.2 3.2L23 18.5l-2.8 1.2L19 22l-1.2-2.3-2.8-1.2 2.8-1.3L19 14z"/>
                </svg>
              </div>

              <h3>AI Career Assistance</h3>

              <p>
                Explore career preparation tools
                for resume improvement,
                job matching,
                and interview readiness.
              </p>

              <a routerLink="/ai-career">
                Explore AI Tools →
              </a>

            </article>

          </div>

        </div>
      </section>

      <!-- HOW IT WORKS -->
      <section class="p8-home-section p8-home-soft">

        <div class="p8-container">

          <div class="p8-home-section-heading">

            <span class="p8-home-eyebrow">
              OUR APPROACH
            </span>

            <h2>
              A structured approach to global hiring
            </h2>

            <p>
              Connecting employers and professionals
              through a clear, human-led recruitment process.
            </p>

          </div>

          <div class="p8-home-process-grid">

            <article class="p8-home-process-card">

              <span class="p8-home-process-number">
                01
              </span>

              <h3>Understand Requirements</h3>

              <p>
                Employers share role requirements,
                technical expectations,
                experience levels,
                and remote-working preferences.
              </p>

            </article>

            <article class="p8-home-process-card">

              <span class="p8-home-process-number">
                02
              </span>

              <h3>Evaluate Relevant Talent</h3>

              <p>
                Our recruitment process considers
                technical capabilities,
                communication skills,
                and remote-work readiness.
              </p>

            </article>

            <article class="p8-home-process-card">

              <span class="p8-home-process-number">
                03
              </span>

              <h3>Connect and Collaborate</h3>

              <p>
                Employers review suitable profiles,
                conduct interviews,
                and make their own
                final hiring decisions.
              </p>

            </article>

          </div>

          <div class="p8-home-center-action">
            <a
              routerLink="/verified-talent"
              class="p8-home-btn p8-home-btn-primary"
            >
              Explore Our Screening Process →
            </a>
          </div>

        </div>

      </section>

      <!-- TALENT CATEGORIES -->
      <section class="p8-home-section">

        <div class="p8-container">

          <div class="p8-home-section-heading">

            <span class="p8-home-eyebrow">
              PROFESSIONAL EXPERTISE
            </span>

            <h2>
              Talent for today's digital businesses
            </h2>

            <p>
              Explore professional categories
              that employers can request.
              Availability depends on
              the current talent pipeline.
            </p>

          </div>

          <div class="p8-home-talent-grid">

            <article class="p8-home-talent-card">
              <span>01</span>
              <h3>Software Engineering</h3>
              <p>
                Frontend, backend,
                full-stack, and application development.
              </p>
            </article>

            <article class="p8-home-talent-card">
              <span>02</span>
              <h3>Quality Assurance</h3>
              <p>
                Manual testing,
                automation, and software quality.
              </p>
            </article>

            <article class="p8-home-talent-card">
              <span>03</span>
              <h3>Cloud & DevOps</h3>
              <p>
                Cloud platforms,
                infrastructure, and CI/CD automation.
              </p>
            </article>

            <article class="p8-home-talent-card">
              <span>04</span>
              <h3>Data & Analytics</h3>
              <p>
                Data engineering,
                business intelligence, and reporting.
              </p>
            </article>

            <article class="p8-home-talent-card">
              <span>05</span>
              <h3>Product & Design</h3>
              <p>
                Product management,
                UI/UX design, and digital experiences.
              </p>
            </article>

            <article class="p8-home-talent-card">
              <span>06</span>
              <h3>Other Remote Roles</h3>
              <p>
                Additional professional roles
                based on business requirements.
              </p>
            </article>

          </div>

        </div>

      </section>

      <!-- EMPLOYER SECTION -->
      <section class="p8-home-section p8-home-soft">

        <div class="p8-container p8-home-employer-grid">

          <div class="p8-home-employer-copy">

            <span class="p8-home-eyebrow">
              FOR GLOBAL EMPLOYERS
            </span>

            <h2>
              Build remote teams
              with Pakistani professionals
            </h2>

            <p>
              TechBank Global supports employers
              seeking skilled remote professionals
              through structured candidate evaluation
              and transparent recruitment.
            </p>

            <ul class="p8-home-checklist">

              <li>
                Role-specific technical evaluation
              </li>

              <li>
                English communication assessment
              </li>

              <li>
                Remote-work readiness screening
              </li>

              <li>
                Relevant candidate shortlisting
              </li>

              <li>
                Employer-led hiring decisions
              </li>

            </ul>

            <a
              routerLink="/hire-talent"
              class="p8-home-btn p8-home-btn-primary"
            >
              Explore Hiring Solutions →
            </a>

          </div>

          <div class="p8-home-employer-visual">

            <div class="p8-home-employer-card">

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
                Helping international businesses
                discover skilled Pakistani
                remote professionals.
              </p>

              <a routerLink="/contact">
                Start a Conversation →
              </a>

            </div>

          </div>

        </div>

      </section>

      <!-- AI CAREER SECTION -->
      <section class="p8-home-section">

        <div class="p8-container p8-home-ai-grid">

          <div>

            <span class="p8-home-eyebrow">
              CAREER DEVELOPMENT
            </span>

            <h2>
              Prepare for international
              career opportunities
            </h2>

            <p>
              Explore AI-assisted career tools
              designed to support job matching,
              resume preparation,
              and interview readiness.
            </p>

            <div class="p8-home-ai-features">

              <div>✓ Resume improvement support</div>
              <div>✓ Job matching assistance</div>
              <div>✓ Interview preparation</div>
              <div>✓ Career development guidance</div>

            </div>

            <a
              routerLink="/ai-career"
              class="p8-home-btn p8-home-btn-primary"
            >
              Explore AI Career Tools →
            </a>

          </div>

          <div class="p8-home-ai-card">

            <div class="p8-home-ai-symbol">
              ✦
            </div>

            <h3>
              Prepare with confidence
            </h3>

            <p>
              Build stronger applications,
              improve interview preparation,
              and explore opportunities
              aligned with your skills.
            </p>

            <a routerLink="/ai-career">
              Discover Career Tools →
            </a>

          </div>

        </div>

      </section>

      <!-- FINAL CTA -->
      <section class="p8-home-final-cta">

        <div class="p8-container">

          <span>
            READY FOR WHAT'S NEXT?
          </span>

          <h2>
            Pakistan talent.<br>
            Global possibilities.
          </h2>

          <p>
            Whether you're looking for
            international career opportunities
            or building a remote team,
            TechBank Global is here
            to help you make the connection.
          </p>

          <div class="p8-home-actions p8-home-actions-center">

            <a
              routerLink="/register"
              class="p8-home-btn p8-home-btn-light"
            >
              Create an Account →
            </a>

            <a
              routerLink="/contact"
              class="p8-home-btn p8-home-btn-ghost"
            >
              Contact Us
            </a>

          </div>

        </div>

      </section>

    </main>
  `,
  styleUrls: ['./home.component.css']
})
export class HomeComponent {}