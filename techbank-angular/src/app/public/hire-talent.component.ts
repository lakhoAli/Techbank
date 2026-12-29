import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';

@Component({
  selector: 'app-hire-talent-page',
  standalone: true,
  imports: [RouterLink],
  template: `
    <main class="p8-hire-page">

      <!-- HERO SECTION -->
      <section class="p8-hire-hero">
        <div class="p8-container p8-hire-hero-grid">

          <div class="p8-hire-hero-copy">

            <span class="p8-hire-eyebrow">
              FOR GLOBAL EMPLOYERS
            </span>

            <h1>
              Hire exceptional
              <span>Pakistani talent.</span>
            </h1>

            <p>
              Build capable remote teams with Pakistani
              professionals evaluated through structured
              recruitment, technical assessments,
              English communication screening,
              and remote-work readiness checks.
            </p>

            <div class="p8-hire-actions">

              <a
                routerLink="/contact"
                class="p8-hire-btn p8-hire-btn-primary"
              >
                Request Talent →
              </a>

              <a
                href="#hiring-process"
                class="p8-hire-btn p8-hire-btn-outline"
              >
                How Our Process Works
              </a>

            </div>

            <div class="p8-hire-hero-note">
              Human-led evaluation.
              Transparent recruitment.
              Employer-led hiring decisions.
            </div>

          </div>

          <div class="p8-hire-hero-visual">

            <div class="p8-hire-logo-card">

              <img
                src="assets/images/TechBankGlobal.png"
                alt="TechBank Global company logo"
                class="p8-hire-logo"
              >

              <div class="p8-hire-logo-caption">
                PAKISTAN TALENT TO THE WORLD
              </div>

              <div class="p8-hire-logo-tagline">
                Connecting businesses with
                professional remote talent.
              </div>

            </div>

          </div>

        </div>
      </section>

      <!-- EMPLOYER BENEFITS -->
      <section class="p8-hire-section">

        <div class="p8-container">

          <div class="p8-hire-section-heading">

            <span class="p8-hire-eyebrow">
              WHY TECHBANK GLOBAL
            </span>

            <h2>
              A more thoughtful way to hire remotely
            </h2>

            <p>
              We combine recruitment expertise,
              structured evaluation, and clear communication
              to help international businesses discover
              suitable Pakistani professionals.
            </p>

          </div>

          <div class="p8-hire-benefits-grid">

            <article class="p8-hire-benefit-card">

              <div class="p8-hire-benefit-icon">
                ✓
              </div>

              <h3>Structured Screening</h3>

              <p>
                Candidates can be evaluated against
                defined technical, communication,
                and remote-work requirements.
              </p>

            </article>

            <article class="p8-hire-benefit-card">

              <div class="p8-hire-benefit-icon">
                ◎
              </div>

              <h3>Relevant Shortlists</h3>

              <p>
                Receive candidate profiles aligned
                with your role requirements,
                experience expectations, and
                preferred working arrangements.
              </p>

            </article>

            <article class="p8-hire-benefit-card">

              <div class="p8-hire-benefit-icon">
                ◈
              </div>

              <h3>Human-Led Recruitment</h3>

              <p>
                Recruitment professionals support
                candidate discovery, screening,
                and communication throughout
                the hiring process.
              </p>

            </article>

            <article class="p8-hire-benefit-card">

              <div class="p8-hire-benefit-icon">
                ◷
              </div>

              <h3>Remote-Work Readiness</h3>

              <p>
                Discuss timezone overlap,
                collaboration expectations,
                communication practices,
                and remote working requirements.
              </p>

            </article>

          </div>

        </div>

      </section>

      <!-- HIRING PROCESS -->
      <section
        id="hiring-process"
        class="p8-hire-section p8-hire-soft"
      >

        <div class="p8-container">

          <div class="p8-hire-section-heading">

            <span class="p8-hire-eyebrow">
              OUR HIRING PROCESS
            </span>

            <h2>
              From requirements to the right connection
            </h2>

            <p>
              A simple, transparent process designed
              to help employers evaluate candidates
              and make informed hiring decisions.
            </p>

          </div>

          <div class="p8-hire-process-grid">

            <article class="p8-hire-process-card">

              <span class="p8-hire-process-number">
                01
              </span>

              <h3>Share Your Requirements</h3>

              <p>
                Tell us about your open positions,
                required technical skills,
                seniority, timezone expectations,
                and preferred engagement model.
              </p>

            </article>

            <article class="p8-hire-process-card">

              <span class="p8-hire-process-number">
                02
              </span>

              <h3>Review Relevant Talent</h3>

              <p>
                Our recruitment team identifies
                potentially suitable professionals
                and evaluates them against
                your requirements before
                presenting available profiles.
              </p>

            </article>

            <article class="p8-hire-process-card">

              <span class="p8-hire-process-number">
                03
              </span>

              <h3>Interview and Decide</h3>

              <p>
                Meet shortlisted candidates,
                conduct your own assessments,
                confirm suitability,
                and make the final hiring decision.
              </p>

            </article>

          </div>

          <div class="p8-hire-process-action">

            <a
              routerLink="/contact"
              class="p8-hire-btn p8-hire-btn-primary"
            >
              Start Your Hiring Request →
            </a>

          </div>

        </div>

      </section>

      <!-- TALENT CATEGORIES -->
      <section class="p8-hire-section">

        <div class="p8-container">

          <div class="p8-hire-section-heading">

            <span class="p8-hire-eyebrow">
              TALENT CATEGORIES
            </span>

            <h2>
              Expertise for modern businesses
            </h2>

            <p>
              Explore professional categories
              that employers can request.
              Candidate availability depends
              on the active talent pipeline.
            </p>

          </div>

          <div class="p8-hire-talent-grid">

            <article class="p8-hire-talent-card">
              <span>01</span>
              <h3>Software Engineering</h3>
              <p>
                Frontend, backend, full-stack,
                web, and application development.
              </p>
            </article>

            <article class="p8-hire-talent-card">
              <span>02</span>
              <h3>Quality Assurance</h3>
              <p>
                Manual testing, automation,
                API testing, and software quality.
              </p>
            </article>

            <article class="p8-hire-talent-card">
              <span>03</span>
              <h3>Cloud & DevOps</h3>
              <p>
                Cloud infrastructure,
                CI/CD pipelines, deployment,
                and platform operations.
              </p>
            </article>

            <article class="p8-hire-talent-card">
              <span>04</span>
              <h3>Data & Analytics</h3>
              <p>
                Data engineering,
                reporting, business intelligence,
                and analytical solutions.
              </p>
            </article>

            <article class="p8-hire-talent-card">
              <span>05</span>
              <h3>Product & Design</h3>
              <p>
                Product management,
                UI/UX design,
                and digital product delivery.
              </p>
            </article>

            <article class="p8-hire-talent-card">
              <span>06</span>
              <h3>Other Remote Roles</h3>
              <p>
                Discuss additional professional
                requirements based on your
                business and operational needs.
              </p>
            </article>

          </div>

        </div>

      </section>

      <!-- SCREENING SECTION -->
      <section class="p8-hire-section p8-hire-soft">

        <div class="p8-container p8-hire-screening-grid">

          <div class="p8-hire-screening-copy">

            <span class="p8-hire-eyebrow">
              TALENT EVALUATION
            </span>

            <h2>
              Screening built around
              your requirements
            </h2>

            <p>
              Our approach emphasizes structured
              evaluation and documented screening
              outcomes to help employers understand
              candidate capabilities.
            </p>

            <ul class="p8-hire-checklist">

              <li>
                Role-specific technical assessment
              </li>

              <li>
                English communication evaluation
              </li>

              <li>
                Remote-work readiness screening
              </li>

              <li>
                Relevant professional experience
              </li>

              <li>
                Clear screening scope and documentation
              </li>

            </ul>

            <p class="p8-hire-screening-note">
              Screening and verification claims
              must be supported by documented
              assessment records. Employers retain
              responsibility for final hiring decisions.
            </p>

            <a
              routerLink="/verified-talent"
              class="p8-hire-btn p8-hire-btn-primary"
            >
              Explore Our Screening Process →
            </a>

          </div>

          <div class="p8-hire-screening-visual">

            <div class="p8-hire-screening-card">

              <img
                src="assets/images/TechBankGlobal.png"
                alt="TechBank Global logo"
              >

              <span>
                OUR COMMITMENT
              </span>

              <h3>
                Human-led evaluation.<br>
                Global opportunity.
              </h3>

              <p>
                Supporting transparent recruitment
                and meaningful connections
                between international businesses
                and Pakistani professionals.
              </p>

              <a routerLink="/contact">
                Discuss Your Requirements →
              </a>

            </div>

          </div>

        </div>

      </section>

      <!-- FINAL CTA -->
      <section class="p8-hire-final-cta">

        <div class="p8-container">

          <span>
            LET'S BUILD YOUR TEAM
          </span>

          <h2>
            Your next great hire<br>
            could be in Pakistan.
          </h2>

          <p>
            Share your hiring needs and explore
            how TechBank Global can help
            connect your business with
            suitable remote professionals.
          </p>

          <div class="p8-hire-actions p8-hire-actions-center">

            <a
              routerLink="/contact"
              class="p8-hire-btn p8-hire-btn-light"
            >
              Request Talent →
            </a>

            <a
              routerLink="/verified-talent"
              class="p8-hire-btn p8-hire-btn-ghost"
            >
              Our Evaluation Process
            </a>

          </div>

        </div>

      </section>

    </main>
  `,
  styleUrls: ['./hire-talent-page.component.css']
})
export class HireTalentPageComponent {}