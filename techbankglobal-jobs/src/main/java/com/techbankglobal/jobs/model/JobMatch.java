package com.techbankglobal.jobs.model;
import jakarta.persistence.*;import java.util.UUID;import java.time.LocalDateTime;
@Entity @Table(name="job_matches") public class JobMatch {
@Id @GeneratedValue(strategy=GenerationType.UUID) public UUID id;
@Column(name="candidate_id") public UUID candidateId;
@Column(name="job_id") public UUID jobId;
public int score;
@Column(name="calculated_at",insertable=false,updatable=false) public LocalDateTime calculatedAt;
}
