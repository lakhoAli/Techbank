import { Component, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';

@Component({
  selector: 'app-contact-page',
  standalone: true,
  imports: [FormsModule, RouterLink],
  template: `
    <main class="p8-contact-page">

      <!-- HERO SECTION -->
      <section class="p8-contact-hero-section">
        <div class="p8-container p8-contact-hero-grid">

          <div class="p8-contact-hero-copy">

            <span class="p8-contact-eyebrow">
              LET'S CONNECT
            </span>

            <h1>
              Let's build what's next,
              <span>together.</span>
            </h1>

            <p>
              Whether you're hiring remote professionals,
              exploring a global staffing partnership,
              or looking for international career opportunities,
              we'd love to hear from you.
            </p>

            <div class="p8-contact-hero-actions">
              <a href="#contact-form"
                 class="p8-contact-btn p8-contact-btn-primary">
                Start a Conversation →
              </a>

              <a routerLink="/jobs"
                 class="p8-contact-btn p8-contact-btn-outline">
                Explore Opportunities
              </a>
            </div>

          </div>

          <div class="p8-contact-hero-visual">

            <div class="p8-contact-logo-card">

              <img
                src="assets/images/TechBankGlobal.png"
                alt="TechBank Global company logo"
                class="p8-contact-logo"
              >

              <div class="p8-contact-logo-caption">
                PAKISTAN TALENT TO THE WORLD
              </div>

              <div class="p8-contact-logo-tagline">
                Connecting people.
                Creating opportunities.
              </div>

            </div>

          </div>

        </div>
      </section>

      <!-- CONTACT INTRO -->
      <section class="p8-contact-intro-section">

        <div class="p8-container">

          <div class="p8-contact-section-heading">

            <span class="p8-contact-eyebrow">
              HOW CAN WE HELP?
            </span>

            <h2>
              The right conversation starts here
            </h2>

            <p>
              Whether you're an employer looking for talent
              or a professional exploring new opportunities,
              TechBank Global aims to make the connection easier.
            </p>

          </div>

          <div class="p8-contact-service-grid">

            <!-- EMPLOYERS -->
            <article class="p8-contact-service-card">

              <div class="p8-contact-service-icon">
                <svg viewBox="0 0 24 24"
                     aria-hidden="true">
                  <rect x="3" y="7" width="18" height="14" rx="2"/>
                  <path d="M8 7V5a2 2 0 012-2h4a2 2 0 012 2v2"/>
                  <path d="M3 12h18"/>
                </svg>
              </div>

              <h3>For Employers</h3>

              <p>
                Discover Pakistani remote professionals
                through structured recruitment and
                talent evaluation.
              </p>

              <a routerLink="/hire-talent">
                Explore Hiring Solutions →
              </a>

            </article>

            <!-- CANDIDATES -->
            <article class="p8-contact-service-card">

              <div class="p8-contact-service-icon">
                <svg viewBox="0 0 24 24"
                     aria-hidden="true">
                  <circle cx="12" cy="8" r="4"/>
                  <path d="M5 21v-2a7 7 0 0114 0v2"/>
                </svg>
              </div>

              <h3>For Professionals</h3>

              <p>
                Explore international career opportunities
                and connect with businesses seeking
                remote talent.
              </p>

              <a routerLink="/jobs">
                Explore Available Jobs →
              </a>

            </article>

            <!-- PARTNERSHIPS -->
            <article class="p8-contact-service-card">

              <div class="p8-contact-service-icon">
                <svg viewBox="0 0 24 24"
                     aria-hidden="true">
                  <circle cx="12" cy="12" r="9"/>
                  <path d="M3 12h18"/>
                  <path d="M12 3a15 15 0 010 18"/>
                  <path d="M12 3a15 15 0 000 18"/>
                </svg>
              </div>

              <h3>For Partners</h3>

              <p>
                Discuss recruitment partnerships,
                international staffing opportunities,
                and potential business collaboration.
              </p>

              <a href="#contact-form">
                Discuss a Partnership →
              </a>

            </article>

          </div>

        </div>

      </section>

      <!-- CONTACT FORM SECTION -->
      <section
        id="contact-form"
        class="p8-contact-form-section"
      >

        <div class="p8-container p8-contact-main-grid">

          <!-- LEFT CONTENT -->
          <div class="p8-contact-info">

            <span class="p8-contact-eyebrow">
              GET IN TOUCH
            </span>

            <h2>
              Tell us what you're
              looking for.
            </h2>

            <p class="p8-contact-description">
              Share your requirements, questions, or
              partnership ideas. Our inquiry form helps
              you prepare a structured message.
            </p>

            <div class="p8-contact-info-card">

              <div class="p8-contact-info-icon">
                ✓
              </div>

              <div>
                <h3>For Hiring Teams</h3>

                <p>
                  Include your hiring requirements,
                  required skills, number of positions,
                  and expected timelines.
                </p>
              </div>

            </div>

            <div class="p8-contact-info-card">

              <div class="p8-contact-info-icon">
                ✓
              </div>

              <div>
                <h3>For Job Seekers</h3>

                <p>
                  Share your professional background,
                  area of expertise, and the type
                  of opportunities you're seeking.
                </p>
              </div>

            </div>

            <div class="p8-contact-info-card">

              <div class="p8-contact-info-icon">
                ✓
              </div>

              <div>
                <h3>For Business Partners</h3>

                <p>
                  Tell us about your organization,
                  partnership interests, and
                  potential collaboration.
                </p>
              </div>

            </div>

            <div class="p8-contact-trust-note">
              <strong>Transparent communication</strong>

              <p>
                Until a verified backend endpoint is configured,
                inquiries are downloaded locally.
                No message is automatically submitted or stored
                by TechBank Global through this form.
              </p>
            </div>

          </div>

          <!-- RIGHT FORM -->
          <form
            class="p8-contact-form"
            (ngSubmit)="download()"
            #inquiry="ngForm"
          >

            <div class="p8-contact-form-header">

              <div class="p8-contact-form-header-icon">
                ✉
              </div>

              <div>
                <h2>Prepare an Inquiry</h2>

                <p>
                  Tell us a little about your requirements.
                </p>
              </div>

            </div>

            <!-- NAME -->
            <div class="p8-contact-field">

              <label for="p8-name">
                Full Name <span>*</span>
              </label>

              <input
                id="p8-name"
                name="name"
                type="text"
                placeholder="Enter your full name"
                autocomplete="name"
                required
                maxlength="100"
                [(ngModel)]="name"
                #nameField="ngModel"
              >

              @if (nameField.invalid && nameField.touched) {
                <small class="p8-contact-error">
                  Please enter your name.
                </small>
              }

            </div>

            <!-- EMAIL -->
            <div class="p8-contact-field">

              <label for="p8-email">
                Email Address <span>*</span>
              </label>

              <input
                id="p8-email"
                name="email"
                type="email"
                placeholder="you@company.com"
                autocomplete="email"
                required
                email
                maxlength="200"
                [(ngModel)]="email"
                #emailField="ngModel"
              >

              @if (emailField.invalid && emailField.touched) {
                <small class="p8-contact-error">
                  Please enter a valid email address.
                </small>
              }

            </div>

            <!-- INQUIRY TYPE -->
            <div class="p8-contact-field">

              <label for="p8-kind">
                Inquiry Type <span>*</span>
              </label>

              <select
                id="p8-kind"
                name="kind"
                required
                [(ngModel)]="kind"
              >
                <option value="Hiring talent">
                  Hiring Talent
                </option>

                <option value="Global staffing">
                  Global Staffing
                </option>

                <option value="Career opportunities">
                  Career Opportunities
                </option>

                <option value="Business partnership">
                  Business Partnership
                </option>

                <option value="Other inquiry">
                  Other Inquiry
                </option>
              </select>

            </div>

            <!-- MESSAGE -->
            <div class="p8-contact-field">

              <label for="p8-message">
                Your Message <span>*</span>
              </label>

              <textarea
                id="p8-message"
                name="message"
                placeholder="Tell us about your requirements..."
                required
                minlength="10"
                maxlength="3000"
                rows="6"
                [(ngModel)]="message"
                #messageField="ngModel"
              ></textarea>

              @if (messageField.invalid && messageField.touched) {
                <small class="p8-contact-error">
                  Please enter at least 10 characters.
                </small>
              }

              <div class="p8-contact-character-count">
                {{ message.length }} / 3000
              </div>

            </div>

            <!-- SUBMIT -->
            <button
              type="submit"
              class="p8-contact-submit"
              [disabled]="inquiry.invalid"
            >
              Download Inquiry
              <span aria-hidden="true">↓</span>
            </button>

            <p
              class="p8-contact-form-status"
              role="status"
              aria-live="polite"
            >
              {{
                status() ||
                'Your inquiry will be downloaded as a text file. Nothing is sent automatically.'
              }}
            </p>

          </form>

        </div>

      </section>

      <!-- FINAL CTA -->
      <section class="p8-contact-final-cta">

        <div class="p8-container">

          <span>GLOBAL CONNECTIONS</span>

          <h2>
            Connecting Pakistani talent<br>
            with global possibilities.
          </h2>

          <p>
            TechBank Global aims to support businesses
            and professionals through transparent
            recruitment and meaningful connections.
          </p>

          <a routerLink="/hire-talent"
             class="p8-contact-btn p8-contact-btn-light">
            Discover Our Approach →
          </a>

        </div>

      </section>

    </main>
  `,
  styleUrls: ['./contact-page.component.css']
})
export class ContactPageComponent {

  name = '';
  email = '';
  kind = 'Hiring talent';
  message = '';

  status = signal('');

  download(): void {

    const content = `TechBank Global Inquiry

Name: ${this.name.trim()}
Email: ${this.email.trim()}
Topic: ${this.kind}

Message:
${this.message.trim()}
`;

    const blob = new Blob(
      [content],
      { type: 'text/plain;charset=utf-8' }
    );

    const url = URL.createObjectURL(blob);

    const anchor = document.createElement('a');

    anchor.href = url;
    anchor.download = 'techbank-inquiry.txt';

    document.body.appendChild(anchor);
    anchor.click();
    anchor.remove();

    setTimeout(() => URL.revokeObjectURL(url), 1000);

    this.status.set(
      'Inquiry downloaded successfully. Please send it through your preferred contact channel.'
    );
  }
}