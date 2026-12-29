import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';

@Component({
  selector: 'app-verified-talent-page',
  standalone: true,
  imports: [RouterLink],
  template: `
    <div class="p8-verified-page">

      <!-- HERO -->
      <section class="p8-verified-hero">

        <div class="p8-container p8-verified-hero-grid">

          <div class="p8-verified-hero-copy">

            <span class="p8-verified-eyebrow">
              OUR SCREENING APPROACH
            </span>

            <h1>
              A clearer standard
              for <span>remote talent.</span>
            </h1>

            <p>
              TechBank Global's verified talent
              service is designed to evaluate
              job-related technical skills,
              English communication,
              and remote-work readiness
              before candidates are considered
              for international opportunities.
            </p>

            <div class="p8-verified-actions">

              <a
                routerLink="/contact"
                class="p8-verified-btn p8-verified-btn-primary"
              >
                Discuss Your Requirements →
              </a>

              <a
                href="#screening-process"
                class="p8-verified-btn p8-verified-btn-outline"
              >
                Explore Our Process
              </a>

            </div>

            <div class="p8-verified-hero-note">
              Human-led evaluation.
              Documented screening.
              Employer-led decisions.
            </div>

          </div>

          <div class="p8-verified-hero-visual">

            <div class="p8-verified-logo-card">

              <img
                src="assets/images/TechBankGlobal.png"
                alt="TechBank Global company logo"
                class="p8-verified-logo"
              >

              <span>
                PAKISTAN TALENT TO THE WORLD
              </span>

              <p>
                Connecting professional talent
                with global opportunities.
              </p>

            </div>

          </div>

        </div>

      </section>

      <!-- SCREENING AREAS -->
      <section class="p8-verified-section">

        <div class="p8-container">

          <div class="p8-verified-section-heading">

            <span class="p8-verified-eyebrow">
              CORE EVALUATION AREAS
            </span>

            <h2>
              Evaluating more than a resume
            </h2>

            <p>
              Our screening approach considers
              practical capabilities,
              professional communication,
              and readiness for distributed work.
            </p>

          </div>

          <div class="p8-verified-areas-grid">

            <!-- TECHNICAL -->
            <article class="p8-verified-area-card">

              <div class="p8-verified-area-icon">
                ✓
              </div>

              <h3>Technical Evaluation</h3>

              <p>
                Review relevant professional
                experience, technical knowledge,
                and practical skills aligned
                with employer requirements.
              </p>

              <ul>
                <li>Role-specific technical discussion</li>
                <li>Practical exercises where applicable</li>
                <li>Experience and project review</li>
                <li>Defined assessment criteria</li>
              </ul>

            </article>

            <!-- COMMUNICATION -->
            <article class="p8-verified-area-card">

              <div class="p8-verified-area-icon">
                ◎
              </div>

              <h3>English Communication</h3>

              <p>
                Assess the clarity and effectiveness
                of communication needed for
                international collaboration.
              </p>

              <ul>
                <li>Spoken English communication</li>
                <li>Written communication clarity</li>
                <li>Professional interaction</li>
                <li>Collaboration readiness</li>
              </ul>

            </article>

            <!-- REMOTE WORK -->
            <article class="p8-verified-area-card">

              <div class="p8-verified-area-icon">
                ◈
              </div>

              <h3>Remote-Work Readiness</h3>

              <p>
                Review the candidate's preparedness
                for remote work and collaboration
                across international teams.
              </p>

              <ul>
                <li>Connectivity and workspace readiness</li>
                <li>Timezone availability</li>
                <li>Remote collaboration practices</li>
                <li>Independent working capabilities</li>
              </ul>

            </article>

          </div>

        </div>

      </section>

      <!-- SCREENING PROCESS -->
      <section
        id="screening-process"
        class="p8-verified-section p8-verified-soft"
      >

        <div class="p8-container">

          <div class="p8-verified-section-heading">

            <span class="p8-verified-eyebrow">
              OUR PROCESS
            </span>

            <h2>
              A structured screening journey
            </h2>

            <p>
              A transparent approach designed
              to help employers understand
              candidate capabilities
              before making hiring decisions.
            </p>

          </div>

          <div class="p8-verified-process-grid">

            <article class="p8-verified-process-card">

              <span class="p8-verified-process-number">
                01
              </span>

              <h3>Candidate Profile Review</h3>

              <p>
                Review professional experience,
                qualifications, relevant skills,
                and alignment with role requirements.
              </p>

            </article>

            <article class="p8-verified-process-card">

              <span class="p8-verified-process-number">
                02
              </span>

              <h3>Technical Assessment</h3>

              <p>
                Evaluate relevant technical knowledge
                through structured discussions,
                practical exercises,
                or role-specific assessment methods.
              </p>

            </article>

            <article class="p8-verified-process-card">

              <span class="p8-verified-process-number">
                03
              </span>

              <h3>Communication & Remote Readiness</h3>

              <p>
                Assess communication effectiveness,
                availability, collaboration expectations,
                and remote-work preparedness.
              </p>

            </article>

            <article class="p8-verified-process-card">

              <span class="p8-verified-process-number">
                04
              </span>

              <h3>Documented Shortlisting</h3>

              <p>
                Present relevant candidate information
                and available assessment outcomes
                to support employer evaluation.
              </p>

            </article>

          </div>

          <div class="p8-verified-process-action">

            <a
              routerLink="/hire-talent"
              class="p8-verified-btn p8-verified-btn-primary"
            >
              Explore Talent Recruitment →
            </a>

          </div>

        </div>

      </section>

      <!-- WHAT VERIFIED MEANS -->
      <section class="p8-verified-section">

        <div class="p8-container p8-verified-trust-grid">

          <div class="p8-verified-trust-copy">

            <span class="p8-verified-eyebrow">
              TRANSPARENT VERIFICATION
            </span>

            <h2>
              What does verified
              talent mean?
            </h2>

            <p>
              Within TechBank Global,
              verification refers to an
              internal candidate assessment
              process based on defined
              evaluation criteria.
            </p>

            <p>
              It is not an external certification,
              independent professional accreditation,
              or a guarantee of future performance.
            </p>

            <ul class="p8-verified-checklist">

              <li>Defined screening scope</li>
              <li>Role-relevant assessment criteria</li>
              <li>Human-led candidate evaluation</li>
              <li>Documented assessment outcomes</li>
              <li>Transparent communication with employers</li>

            </ul>

            <p class="p8-verified-disclaimer">
              A candidate should only be described
              as verified when the applicable
              assessments have been completed
              and supported by documented records.
              Employers retain final interview
              and hiring authority.
            </p>

            <a
              routerLink="/contact"
              class="p8-verified-btn p8-verified-btn-primary"
            >
              Discuss Screening Requirements →
            </a>

          </div>

          <div class="p8-verified-trust-visual">

            <div class="p8-verified-highlight-card">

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
                and informed hiring decisions
                through structured assessment.
              </p>

              <a routerLink="/contact">
                Start a Conversation →
              </a>

            </div>

          </div>

        </div>

      </section>

      <!-- EMPLOYER BENEFITS -->
      <section class="p8-verified-section p8-verified-soft">

        <div class="p8-container">

          <div class="p8-verified-section-heading">

            <span class="p8-verified-eyebrow">
              FOR GLOBAL EMPLOYERS
            </span>

            <h2>
              Better visibility into candidate readiness
            </h2>

            <p>
              Structured screening can help
              employers review relevant information
              and make more informed
              hiring decisions.
            </p>

          </div>

          <div class="p8-verified-benefits-grid">

            <article class="p8-verified-benefit-card">

              <h3>Role Alignment</h3>

              <p>
                Review candidates against
                technical and professional
                requirements relevant
                to the position.
              </p>

            </article>

            <article class="p8-verified-benefit-card">

              <h3>Communication Visibility</h3>

              <p>
                Understand available information
                about communication skills
                and collaboration readiness.
              </p>

            </article>

            <article class="p8-verified-benefit-card">

              <h3>Remote Collaboration</h3>

              <p>
                Consider timezone expectations,
                working arrangements,
                and distributed-team readiness.
              </p>

            </article>

            <article class="p8-verified-benefit-card">

              <h3>Employer Control</h3>

              <p>
                Conduct independent interviews,
                confirm suitability,
                and retain responsibility
                for the final hiring decision.
              </p>

            </article>

          </div>

        </div>

      </section>

      <!-- FINAL CTA -->
      <section class="p8-verified-final-cta">

        <div class="p8-container">

          <span>
            PAKISTAN TALENT TO THE WORLD
          </span>

          <h2>
            Better screening.<br>
            Stronger connections.
          </h2>

          <p>
            Explore how TechBank Global's
            structured evaluation approach
            can support your international
            recruitment requirements.
          </p>

          <div class="p8-verified-actions p8-verified-actions-center">

            <a
              routerLink="/contact"
              class="p8-verified-btn p8-verified-btn-light"
            >
              Discuss Your Requirements →
            </a>

            <a
              routerLink="/hire-talent"
              class="p8-verified-btn p8-verified-btn-ghost"
            >
              Explore Hiring Solutions
            </a>

          </div>

        </div>

      </section>

    </div>
  `,
  styleUrls: ['./verified-talent-page.component.css']
})
export class VerifiedTalentPageComponent {}