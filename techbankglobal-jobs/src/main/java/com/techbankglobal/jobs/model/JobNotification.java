package com.techbankglobal.jobs.model;
import jakarta.persistence.*;import java.util.UUID;import java.time.LocalDateTime;
@Entity @Table(name="job_notifications") public class JobNotification {
@Id @GeneratedValue(strategy=GenerationType.UUID) public UUID id;
@Column(name="candidate_id") public UUID candidateId;
@Column(name="job_id") public UUID jobId;
public String channel;
public String status="PENDING";
@Column(name="provider_message_id") public String providerMessageId;
public int attempts;
@Column(name="next_attempt_at") public LocalDateTime nextAttemptAt=LocalDateTime.now();
@Column(name="locked_until") public LocalDateTime lockedUntil;
@Column(name="delivery_status") public String deliveryStatus;
@Column(name="last_provider_status_at") public LocalDateTime lastProviderStatusAt;
@Column(name="failure_reason") public String failureReason;
@Column(name="sent_at") public LocalDateTime sentAt;
@Column(name="created_at",insertable=false,updatable=false) public LocalDateTime createdAt;
}
