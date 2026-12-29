import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';

@Component({
  selector: 'app-staffing-solutions-page',
  standalone: true,
  imports: [RouterLink],
  template: `
    <div class="p8-staffing-page">

      <!-- HERO -->
      <section class="p8-staffing-hero">
        <div class="p8-container p8-staffing-hero-grid">

          <div class="p8-staffing-hero-copy">

            <span class="p8-staffing-eyebrow">
              GLOBAL STAFFING SOLUTIONS
            </span>

            <h1>
              Build flexible
              <span>international teams.</span>
            </h1>

            <p>
              TechBank Global (Private) Limited helps
              international businesses explore remote
              staffing opportunities with skilled
              Pakistani professionals.

              From candidate sourcing and structured
              evaluation to onboarding coordination
              and workforce support, we aim to make
              international staffing more accessible.
            </p>

            <div class="p8-staffing-actions">

              <a
                routerLink="/contact"
                class="p8-staffing-btn p8-staffing-btn-primary"
              >
                Discuss Staffing Requirements →
              </a>

              <a
                href="#staffing-process"
                class="p8-staffing-btn p8-staffing-btn-outline"
              >
                How It Works
              </a>

            </div>

            <div class="p8-staffing-hero-note">
              Flexible engagement models.
              Human-led recruitment.
              Global collaboration.
            </div>

          </div>

          <div class="p8-staffing-hero-visual">

            <div class="p8-staffing-logo-card">

              <img
                src="assets/images/TechBankGlobal.png"
                alt="TechBank Global company logo"
                class="p8-staffing-logo"
              >

              <span>
                PAKISTAN TALENT TO THE WORLD
              </span>

              <p>
                Connecting businesses
                with professional remote talent.
              </p>

            </div>

          </div>

        </div>
      </section>

      <!-- SERVICES -->
      <section class="p8-staffing-section">

        <div class="p8-container">

          <div class="p8-staffing-section-heading">

            <span class="p8-staffing-eyebrow">
              WHAT WE SUPPORT
            </span>

            <h2>
              Staffing solutions for modern businesses
            </h2>

            <p>
              Explore flexible staffing services
              designed around business requirements,
              workforce needs, and international
              collaboration.
            </p>

          </div>

          <div class="p8-staffing-services-grid">

            <article class="p8-staffing-service-card">

              <div class="p8-staffing-service-icon">
                ◎
              </div>

              <h3>Talent Sourcing</h3>

              <p>
                Identify Pakistani professionals
                whose technical expertise,
                experience, and availability
                align with business requirements.
              </p>

            </article>

            <article class="p8-staffing-service-card">

              <div class="p8-staffing-service-icon">
                ✓
              </div>

              <h3>Candidate Evaluation</h3>

              <p>
                Support technical assessment,
                communication screening,
                and remote-work readiness
                evaluation where applicable.
              </p>

            </article>

            <article class="p8-staffing-service-card">

              <div class="p8-staffing-service-icon">
                ◈
              </div>

              <h3>Onboarding Coordination</h3>

              <p>
                Assist with joining requirements,
                documentation, onboarding
                checklists, and placement
                coordination as agreed.
              </p>

            </article>

            <article class="p8-staffing-service-card">

              <div class="p8-staffing-service-icon">
                ◷
              </div>

              <h3>Workforce Coordination</h3>

              <p>
                Discuss ongoing staffing support,
                engagement coordination,
                timesheet processes, and
                billing workflows where configured.
              </p>

            </article>

          </div>

        </div>
      </section>

      <!-- PROCESS -->
      <section
        id="staffing-process"
        class="p8-staffing-section p8-staffing-soft"
      >

        <div class="p8-container">

          <div class="p8-staffing-section-heading">

            <span class="p8-staffing-eyebrow">
              OUR APPROACH
            </span>

            <h2>
              A structured approach to remote staffing
            </h2>

            <p>
              From understanding workforce requirements
              to supporting agreed engagement processes.
            </p>

          </div>

          <div class="p8-staffing-process-grid">

            <article class="p8-staffing-process-card">

              <span class="p8-staffing-process-number">
                01
              </span>

              <h3>Understand Your Requirements</h3>

              <p>
                Share role descriptions,
                required skills, experience levels,
                working hours, engagement duration,
                and staffing expectations.
              </p>

            </article>

            <article class="p8-staffing-process-card">

              <span class="p8-staffing-process-number">
                02
              </span>

              <h3>Source and Coordinate</h3>

              <p>
                Identify relevant professionals,
                coordinate screening and interviews,
                and support onboarding arrangements
                where applicable.
              </p>

            </article>

            <article class="p8-staffing-process-card">

              <span class="p8-staffing-process-number">
                03
              </span>

              <h3>Support the Engagement</h3>

              <p>
                Coordinate agreed staffing activities,
                communication, timesheets,
                and billing processes according
                to the engagement agreement.
              </p>

            </article>

          </div>

          <div class="p8-staffing-center-action">

            <a
              routerLink="/contact"
              class="p8-staffing-btn p8-staffing-btn-primary"
            >
              Start a Staffing Conversation →
            </a>

          </div>

        </div>
      </section>

      <!-- ENGAGEMENT MODELS -->
      <section class="p8-staffing-section">

        <div class="p8-container">

          <div class="p8-staffing-section-heading">

            <span class="p8-staffing-eyebrow">
              ENGAGEMENT MODELS
            </span>

            <h2>
              Flexible options for your workforce needs
            </h2>

            <p>
              Discuss staffing arrangements
              based on your hiring strategy,
              project duration, and operational needs.
            </p>

          </div>

          <div class="p8-staffing-models-grid">

            <article class="p8-staffing-model-card">

              <span class="p8-staffing-model-label">
                MODEL 01
              </span>

              <h3>Permanent Recruitment</h3>

              <p>
                Explore long-term hiring
                arrangements for professionals
                who may join your organization
                directly.
              </p>

              <ul>
                <li>Role-based candidate sourcing</li>
                <li>Structured screening</li>
                <li>Interview coordination</li>
                <li>Employer-led hiring decisions</li>
              </ul>

            </article>

            <article class="p8-staffing-model-card">

              <span class="p8-staffing-model-label">
                MODEL 02
              </span>

              <h3>Contract Staffing</h3>

              <p>
                Discuss professionals for
                defined projects, temporary
                requirements, or fixed-duration
                engagements.
              </p>

              <ul>
                <li>Project-specific requirements</li>
                <li>Defined engagement duration</li>
                <li>Candidate shortlisting</li>
                <li>Agreed contractual terms</li>
              </ul>

            </article>

            <article class="p8-staffing-model-card">

              <span class="p8-staffing-model-label">
                MODEL 03
              </span>

              <h3>Ongoing Remote Staffing</h3>

              <p>
                Explore ongoing remote staffing
                arrangements for businesses
                requiring continuing professional
                support.
              </p>

              <ul>
                <li>Remote workforce coordination</li>
                <li>Defined working arrangements</li>
                <li>Timesheet workflows where available</li>
                <li>Agreed billing processes</li>
              </ul>

            </article>

          </div>

          <p class="p8-staffing-model-disclaimer">
            Engagement models are subject to service
            availability, contractual agreement,
            applicable legal requirements,
            and separately agreed commercial terms.
          </p>

        </div>
      </section>

      <!-- WORKFORCE COORDINATION -->
      <section class="p8-staffing-section p8-staffing-soft">

        <div class="p8-container p8-staffing-feature-grid">

          <div class="p8-staffing-feature-copy">

            <span class="p8-staffing-eyebrow">
              WORKFORCE COORDINATION
            </span>

            <h2>
              Supporting the staffing journey
              beyond recruitment
            </h2>

            <p>
              Depending on the engagement model,
              TechBank Global can discuss
              coordination processes that support
              remote workforce operations.
            </p>

            <ul class="p8-staffing-checklist">

              <li>Candidate onboarding coordination</li>
              <li>Joining documentation and checklists</li>
              <li>Remote collaboration expectations</li>
              <li>Timesheet processes where configured</li>
              <li>Billing coordination where agreed</li>

            </ul>

            <a
              routerLink="/contact"
              class="p8-staffing-btn p8-staffing-btn-primary"
            >
              Discuss Your Workforce Needs →
            </a>

          </div>

          <div class="p8-staffing-feature-visual">

            <div class="p8-staffing-highlight-card">

              <img
                src="assets/images/TechBankGlobal.png"
                alt="TechBank Global logo"
              >

              <span>
                PAKISTAN TALENT TO THE WORLD
              </span>

              <h3>
                Human-led recruitment.<br>
                Global collaboration.
              </h3>

              <p>
                Supporting international businesses
                as they explore flexible staffing
                opportunities with Pakistani talent.
              </p>

              <a routerLink="/contact">
                Start a Conversation →
              </a>

            </div>

          </div>

        </div>

      </section>

      <!-- FINAL CTA -->
      <section class="p8-staffing-final-cta">

        <div class="p8-container">

          <span>
            BUILD YOUR GLOBAL WORKFORCE
          </span>

          <h2>
            Flexible staffing.<br>
            Global possibilities.
          </h2>

          <p>
            Share your workforce requirements
            and explore how TechBank Global
            can support your international
            staffing objectives.
          </p>

          <div class="p8-staffing-actions p8-staffing-actions-center">

            <a
              routerLink="/contact"
              class="p8-staffing-btn p8-staffing-btn-light"
            >
              Talk About Staffing →
            </a>

            <a
              routerLink="/hire-talent"
              class="p8-staffing-btn p8-staffing-btn-ghost"
            >
              Explore Talent Recruitment
            </a>

          </div>

        </div>

      </section>

    </div>
  `,
  styleUrls: ['./staffing-solutions-page.component.css']
})
export class StaffingSolutionsPageComponent {}
