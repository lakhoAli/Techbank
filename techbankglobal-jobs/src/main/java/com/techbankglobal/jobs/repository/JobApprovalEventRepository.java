package com.techbankglobal.jobs.repository;
import com.techbankglobal.jobs.model.JobApprovalEvent;import org.springframework.data.jpa.repository.JpaRepository;import java.util.*;
public interface JobApprovalEventRepository extends JpaRepository<JobApprovalEvent,UUID>{List<JobApprovalEvent> findByJobIdOrderByCreatedAtAsc(UUID jobId);}
