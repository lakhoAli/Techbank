package com.techbankglobal.jobs.model;
import jakarta.persistence.*;import java.util.UUID;
@Entity @Table(name="whatsapp_webhook_events") public class WhatsAppWebhookEvent {
@Id @GeneratedValue(strategy=GenerationType.UUID) public UUID id;
@Column(name="event_key",nullable=false,unique=true) public String eventKey;
@Column(name="provider_message_id",nullable=false) public String providerMessageId;
public String status;
}
