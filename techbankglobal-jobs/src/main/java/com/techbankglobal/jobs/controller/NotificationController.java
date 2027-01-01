package com.techbankglobal.jobs.controller;
import com.techbankglobal.jobs.model.JobNotification;import com.techbankglobal.jobs.notification.JobNotificationService;import org.springframework.web.bind.annotation.*;import java.util.UUID;
@RestController @RequestMapping("/api/admin/notifications") public class NotificationController {
private final JobNotificationService service;public NotificationController(JobNotificationService service){this.service=service;}
@PostMapping public JobNotification queue(@RequestParam UUID candidateId,@RequestParam UUID jobId){return service.queue(candidateId,jobId);}
}
