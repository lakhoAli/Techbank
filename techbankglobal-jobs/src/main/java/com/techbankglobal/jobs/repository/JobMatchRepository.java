package com.techbankglobal.jobs.repository;
import com.techbankglobal.jobs.model.JobMatch;import org.springframework.data.jpa.repository.JpaRepository;import java.util.UUID;
public interface JobMatchRepository extends JpaRepository<JobMatch,UUID> {}
