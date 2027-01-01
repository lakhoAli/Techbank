package com.techbankglobal.jobs.model;
import jakarta.persistence.*;import java.util.UUID;import java.time.LocalDateTime;
@Entity @Table(name="job_approval_events") public class JobApprovalEvent {
@Id @GeneratedValue(strategy=GenerationType.UUID) public UUID id;
@Column(name="job_id",nullable=false) public UUID jobId;
public String actor;public String action;public String reason;
@Column(name="created_at",insertable=false,updatable=false) public LocalDateTime createdAt;
}
