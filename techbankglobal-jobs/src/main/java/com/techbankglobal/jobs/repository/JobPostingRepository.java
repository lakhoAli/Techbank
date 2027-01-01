package com.techbankglobal.jobs.repository;
import com.techbankglobal.jobs.model.JobPosting;import org.springframework.data.jpa.repository.JpaRepository;import java.util.UUID;
public interface JobPostingRepository extends JpaRepository<JobPosting,UUID> {java.util.Optional<JobPosting> findByFingerprint(String fingerprint);}
