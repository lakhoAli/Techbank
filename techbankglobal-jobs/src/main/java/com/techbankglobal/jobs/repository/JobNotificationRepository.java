package com.techbankglobal.jobs.repository;
import com.techbankglobal.jobs.model.JobNotification;import org.springframework.data.jpa.repository.JpaRepository;import java.util.UUID;
public interface JobNotificationRepository extends JpaRepository<JobNotification,UUID> {java.util.List<JobNotification> findTop50ByStatusOrderByCreatedAtAsc(String status);
java.util.Optional<JobNotification> findByProviderMessageId(String providerMessageId);
@org.springframework.data.jpa.repository.Query(value="SELECT * FROM job_notifications WHERE channel='WHATSAPP' AND status IN ('PENDING','RETRY') AND next_attempt_at <= CURRENT_TIMESTAMP AND (locked_until IS NULL OR locked_until < CURRENT_TIMESTAMP) ORDER BY created_at FOR UPDATE SKIP LOCKED LIMIT 1",nativeQuery=true)
java.util.Optional<JobNotification> lockNextWhatsApp();}
