
import { CommonModule } from '@angular/common';
import { Component, Input } from '@angular/core';
import { FormsModule } from '@angular/forms';

interface ChatMessage {
  role: 'assistant' | 'user';
  content: string;
}

@Component({
  selector: 'app-interview-chat',
  standalone: true,
  imports: [CommonModule, FormsModule],
  template: `
    <section class="interview-page">
      <div class="interview-heading">
        <div>
          <h2>Interview Practice</h2>
          <p>Prepare for interviews with practice questions.</p>
        </div>
      </div>

      <div class="interview-card">
        <div class="chat-header">
          <h3>Interview Assistant</h3>
          <span *ngIf="jobId">Job ID: {{ jobId }}</span>
        </div>

        <div class="chat-messages">
          <div
            *ngFor="let message of messages"
            class="chat-message"
            [class.user-message]="message.role === 'user'"
            [class.assistant-message]="message.role === 'assistant'">
            <strong>{{ message.role === 'assistant' ? 'Assistant' : 'You' }}</strong>
            <p>{{ message.content }}</p>
          </div>
        </div>

        <form class="chat-input" (ngSubmit)="sendMessage()">
          <input
            type="text"
            name="message"
            [(ngModel)]="newMessage"
            placeholder="Type your interview answer..."
            autocomplete="off" />

          <button type="submit" [disabled]="!newMessage.trim()">
            Send
          </button>
        </form>
      </div>
    </section>
  `,
  styles: [`
    :host { display: block; }
    .interview-page { padding: 24px; }
    .interview-heading { margin-bottom: 20px; }
    .interview-heading h2 { margin: 0 0 8px; }
    .interview-heading p { color: #64748b; }
    .interview-card {
      border: 1px solid #e2e8f0;
      border-radius: 12px;
      background: #fff;
      overflow: hidden;
    }
    .chat-header {
      padding: 16px;
      border-bottom: 1px solid #e2e8f0;
      display: flex;
      justify-content: space-between;
      gap: 12px;
    }
    .chat-header h3 { margin: 0; }
    .chat-header span { color: #64748b; font-size: 13px; }
    .chat-messages {
      min-height: 280px;
      max-height: 420px;
      overflow-y: auto;
      padding: 16px;
    }
    .chat-message {
      max-width: 80%;
      padding: 12px;
      border-radius: 10px;
      margin-bottom: 12px;
      background: #f1f5f9;
    }
    .chat-message p { margin: 6px 0 0; }
    .user-message {
      margin-left: auto;
      background: #dbeafe;
    }
    .chat-input {
      display: flex;
      gap: 10px;
      padding: 16px;
      border-top: 1px solid #e2e8f0;
    }
    .chat-input input {
      flex: 1;
      min-width: 0;
      padding: 12px;
      border: 1px solid #cbd5e1;
      border-radius: 8px;
    }
    .chat-input button {
      padding: 10px 20px;
      border: 0;
      border-radius: 8px;
      background: #2563eb;
      color: white;
      cursor: pointer;
    }
    .chat-input button:disabled {
      opacity: .5;
      cursor: not-allowed;
    }
  `]
})
export class InterviewChatComponent {
  @Input() jobId: string | null = null;

  newMessage = '';

  messages: ChatMessage[] = [
    {
      role: 'assistant',
      content: 'Welcome! Tell me which role you are preparing for, and we can practise interview questions.'
    }
  ];

  sendMessage(): void {
    const content = this.newMessage.trim();

    if (!content) {
      return;
    }

    this.messages.push({
      role: 'user',
      content
    });

    this.newMessage = '';
  }
}
