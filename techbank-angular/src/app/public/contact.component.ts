import { Component, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';

@Component({
  selector: 'app-contact-page',
  standalone: true,
  imports: [FormsModule, RouterLink],
  template: `
    <main class="p8-contact-page">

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