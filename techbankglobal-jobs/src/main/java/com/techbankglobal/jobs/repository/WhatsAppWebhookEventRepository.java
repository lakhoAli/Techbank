package com.techbankglobal.jobs.repository;
import com.techbankglobal.jobs.model.WhatsAppWebhookEvent;import org.springframework.data.jpa.repository.JpaRepository;import java.util.UUID;
public interface WhatsAppWebhookEventRepository extends JpaRepository<WhatsAppWebhookEvent,UUID>{boolean existsByEventKey(String key);}
