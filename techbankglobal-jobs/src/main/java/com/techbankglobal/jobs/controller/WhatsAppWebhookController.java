package com.techbankglobal.jobs.controller;
import com.techbankglobal.jobs.notification.WhatsAppWebhookService;import org.springframework.beans.factory.annotation.Value;import org.springframework.http.*;import org.springframework.web.bind.annotation.*;
@RestController @RequestMapping("/api/webhooks/whatsapp") public class WhatsAppWebhookController {
private final WhatsAppWebhookService service;private final String verifyToken;
public WhatsAppWebhookController(WhatsAppWebhookService service,@Value("${jobs.whatsapp.verify-token:}") String verifyToken){this.service=service;this.verifyToken=verifyToken;}
@GetMapping public ResponseEntity<String> verify(@RequestParam("hub.mode") String mode,@RequestParam("hub.verify_token") String token,@RequestParam("hub.challenge") String challenge){return "subscribe".equals(mode)&&!verifyToken.isBlank()&&java.security.MessageDigest.isEqual(verifyToken.getBytes(java.nio.charset.StandardCharsets.UTF_8),token.getBytes(java.nio.charset.StandardCharsets.UTF_8))?ResponseEntity.ok(challenge):ResponseEntity.status(403).build();}
@PostMapping public ResponseEntity<Void> receive(@RequestHeader(value="X-Hub-Signature-256",required=false) String signature,@RequestBody String raw)throws Exception{if(!service.valid(raw,signature))return ResponseEntity.status(403).build();service.process(raw);return ResponseEntity.ok().build();}
}
