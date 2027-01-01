package com.techbankglobal.jobs.repository;
import com.techbankglobal.jobs.model.Candidate;import org.springframework.data.jpa.repository.JpaRepository;import java.util.UUID;
public interface CandidateRepository extends JpaRepository<Candidate,UUID> {}
