package com.techbankglobal.jobs.notification;
import org.springframework.jdbc.core.JdbcTemplate;import org.springframework.stereotype.Repository;import org.springframework.transaction.annotation.Transactional;import java.util.*;import java.sql.Timestamp;
@Repository public class WhatsAppOutbox {
private final JdbcTemplate jdbc;public WhatsAppOutbox(JdbcTemplate jdbc){this.jdbc=jdbc;}
public record Claim(UUID id,UUID notificationId,UUID token,int attempt){}
@Transactional public void enqueue(UUID notificationId){jdbc.update("INSERT INTO whatsapp_outbox(notification_id) VALUES (?) ON CONFLICT(notification_id) DO NOTHING",notificationId);}
/** Claims one due row using PostgreSQL row locking and an expiring, fenced lease. */
@Transactional public Optional<Claim> claim(){UUID token=UUID.randomUUID();return jdbc.query("""
WITH next AS (SELECT id FROM whatsapp_outbox WHERE
 (state IN ('READY','RETRY') AND due_at<=now())
 AND attempt_count<4 ORDER BY due_at,id FOR UPDATE SKIP LOCKED LIMIT 1)
UPDATE whatsapp_outbox o SET state='LEASED',lease_token=?,lease_until=now()+interval '2 minutes',attempt_count=attempt_count+1,updated_at=now()
FROM next WHERE o.id=next.id RETURNING o.id,o.notification_id,o.attempt_count
""",(rs,row)->new Claim((UUID)rs.getObject(1),(UUID)rs.getObject(2),token,rs.getInt(3)),token).stream().findFirst();}
@Transactional public boolean complete(Claim c,String providerId){int updated=jdbc.update("UPDATE whatsapp_outbox SET state='SENT',provider_message_id=?,lease_until=NULL,lease_token=NULL,updated_at=now() WHERE id=? AND lease_token=? AND state='LEASED'",providerId,c.id(),c.token());if(updated==1){jdbc.update("UPDATE job_notifications SET provider_message_id=?,status='SENT',delivery_status=COALESCE(delivery_status,'ACCEPTED'),sent_at=now() WHERE id=?",providerId,c.notificationId());return true;}return false;}
@Transactional public void retry(Claim c,String reason,long seconds){jdbc.update("UPDATE whatsapp_outbox SET state='RETRY',due_at=now()+(? * interval '1 second'),last_error=?,lease_until=NULL,lease_token=NULL,updated_at=now() WHERE id=? AND lease_token=? AND state='LEASED'",seconds,reason,c.id(),c.token());}
@Transactional public void uncertain(Claim c,String reason){dead(c,reason);}
@Transactional public void dead(Claim c,String reason){int updated=jdbc.update("UPDATE whatsapp_outbox SET state='DEAD',last_error=?,lease_until=NULL,lease_token=NULL,updated_at=now() WHERE id=? AND lease_token=? AND state='LEASED'",reason,c.id(),c.token());if(updated==1){jdbc.update("UPDATE job_notifications SET status='FAILED',failure_reason=? WHERE id=?",reason,c.notificationId());jdbc.update("INSERT INTO whatsapp_dead_letters(outbox_id,notification_id,reason) VALUES(?,?,?) ON CONFLICT(outbox_id) DO NOTHING",c.id(),c.notificationId(),reason);}}
@Transactional public boolean reconcileAccepted(UUID outboxId,String providerId){if(providerId==null||!providerId.matches("[A-Za-z0-9._:-]{4,255}"))throw new IllegalArgumentException("Provider message ID required");int updated=jdbc.update("UPDATE whatsapp_outbox SET state='SENT',provider_message_id=?,lease_token=NULL,lease_until=NULL,updated_at=now() WHERE id=? AND state IN ('LEASED','DEAD')",providerId,outboxId);if(updated==1){jdbc.update("UPDATE job_notifications SET provider_message_id=?,status='SENT',delivery_status='ACCEPTED',sent_at=COALESCE(sent_at,now()) WHERE id=(SELECT notification_id FROM whatsapp_outbox WHERE id=?)",providerId,outboxId);jdbc.update("DELETE FROM whatsapp_dead_letters WHERE outbox_id=?",outboxId);return true;}return false;}
@Transactional public boolean reconcileNotSent(UUID outboxId){int updated=jdbc.update("UPDATE whatsapp_outbox SET state='READY',attempt_count=0,due_at=now(),lease_token=NULL,lease_until=NULL,last_error=NULL,updated_at=now() WHERE id=? AND state IN ('LEASED','DEAD')",outboxId);if(updated==1){jdbc.update("DELETE FROM whatsapp_dead_letters WHERE outbox_id=?",outboxId);return true;}return false;}
public java.util.List<java.util.Map<String,Object>> stuck(){return jdbc.queryForList("SELECT id,notification_id,state,attempt_count,lease_until,last_error FROM whatsapp_outbox WHERE (state='LEASED' AND lease_until<now()) OR state='DEAD' ORDER BY updated_at LIMIT 100");}
public long countState(String state){return jdbc.queryForObject("SELECT count(*) FROM whatsapp_outbox WHERE state=?",Long.class,state);}
}
