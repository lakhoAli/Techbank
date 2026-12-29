
import { Component } from '@angular/core';
import { CommonModule } from '@angular/common';

interface SkillAssessment {
  name: string;
  score: number;
  assessmentDate: string;
  status: 'Passed' | 'Failed' | 'Pending';
}

@Component({
  selector: 'app-verified-talent-passport',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './verified-talent-passport.component.html',
  styleUrls: ['./verified-talent-passport.component.css']
})
export class VerifiedTalentPassportComponent {

  candidate = {
    name: 'Muhammad Ahmed',
    designation: 'Senior Java Backend Developer',
    passportId: 'TBG-2026-00125',
    experience: '5+ Years',
    location: 'Pakistan',
    email: 'ahmed@example.com',
    verificationStatus: 'VERIFIED',
    issuedDate: '17 December 2026'
  };

  assessments: SkillAssessment[] = [
    {
      name: 'Core Java',
      score: 92,
      assessmentDate: '12 Dec 2026',
      status: 'Passed'
    },
    {
      name: 'Spring Boot',
      score: 88,
      assessmentDate: '13 Dec 2026',
      status: 'Passed'
    },
    {
      name: 'Microservices',
      score: 85,
      assessmentDate: '14 Dec 2026',
      status: 'Passed'
    },
    {
      name: 'AWS Cloud',
      score: 78,
      assessmentDate: '15 Dec 2026',
      status: 'Passed'
    },
    {
      name: 'Apache Kafka',
      score: 90,
      assessmentDate: '16 Dec 2026',
      status: 'Passed'
    }
  ];

  shareMessage = '';

  get totalAssessments(): number {
    return this.assessments.length;
  }

  get passedAssessments(): number {
    return this.assessments.filter(
      assessment => assessment.status === 'Passed'
    ).length;
  }

  get overallScore(): number {
    const validScores = this.assessments
      .map(item => item.score)
      .filter(score =>
        Number.isFinite(score) && score >= 0 && score <= 100
      );

    if (!validScores.length) return 0;

    const average = validScores.reduce(
      (total, score) => total + score,
      0
    ) / validScores.length;

    return Math.round(average);
  }

  get verificationLabel(): string {
    return this.candidate.verificationStatus.toUpperCase() === 'VERIFIED'
      ? 'Verified'
      : 'Pending verification';
  }

  get isVerified(): boolean {
    return this.candidate.verificationStatus.toUpperCase() === 'VERIFIED';
  }

  get shareUrl(): string {
    return window.location.href;
  }

  async sharePassport(): Promise<void> {
    this.shareMessage = '';

    const shareData: ShareData = {
      title: 'TechBank Global - Verified Talent Passport',
      text: `View ${this.candidate.name}'s talent passport and recorded skill assessment results.`,
      url: this.shareUrl
    };

    if (navigator.share) {
      try {
        await navigator.share(shareData);
        this.shareMessage = 'Passport sharing opened successfully.';
        return;
      } catch (error) {
        // A user cancelling the native share dialog is not an error.
        if (error instanceof Error && error.name === 'AbortError') {
          return;
        }
      }
    }

    await this.copyPassportLink();
  }

  private async copyPassportLink(): Promise<void> {
    try {
      if (!navigator.clipboard?.writeText) {
        this.shareMessage = 'Clipboard access is unavailable in this browser.';
        return;
      }

      await navigator.clipboard.writeText(this.shareUrl);
      this.shareMessage = 'Passport link copied to clipboard.';
    } catch {
      this.shareMessage = 'Unable to copy the passport link. Please copy the browser URL manually.';
    }
  }

  downloadPassport(): void {
    this.shareMessage = '';
    window.print();
  }

  trackAssessment(
    index: number,
    assessment: SkillAssessment
  ): string {
    return assessment.name;
  }
}
