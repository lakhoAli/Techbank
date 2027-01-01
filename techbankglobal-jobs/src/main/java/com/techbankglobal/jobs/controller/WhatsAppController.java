package com.techbankglobal.jobs.controller;
import com.techbankglobal.jobs.model.JobNotification;import com.techbankglobal.jobs.notification.*;import org.springframework.web.bind.annotation.*;import java.util.UUID;import java.util.Map;
@RestController @RequestMapping("/api/admin/whatsapp") public class WhatsAppController {
private final WhatsAppBusinessService service;private final WhatsAppOutbox outbox;
public WhatsAppController(WhatsAppBusinessService service,WhatsAppOutbox outbox){this.service=service;this.outbox=outbox;}
@PostMapping("/queue") public JobNotification queue(@RequestParam UUID candidateId,@RequestParam UUID jobId){return service.queue(candidateId,jobId);}
@GetMapping("/outbox/metrics") public Map<String,Long> metrics(){return Map.of("ready",outbox.countState("READY"),"retry",outbox.countState("RETRY"),"leased",outbox.countState("LEASED"),"sent",outbox.countState("SENT"),"dead",outbox.countState("DEAD"));}
@GetMapping("/outbox/reconciliation") public java.util.List<java.util.Map<String,Object>> reconciliation(){return outbox.stuck();}
@PostMapping("/outbox/{id}/confirmed-sent") public Map<String,Boolean> confirmed(@PathVariable UUID id,@RequestParam String providerMessageId){return Map.of("updated",outbox.reconcileAccepted(id,providerMessageId));}
@PostMapping("/outbox/{id}/confirmed-not-sent") public Map<String,Boolean> notSent(@PathVariable UUID id){return Map.of("updated",outbox.reconcileNotSent(id));}
}
