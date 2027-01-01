package com.techbankglobal.jobs.controller;
import com.techbankglobal.jobs.model.*;import com.techbankglobal.jobs.repository.*;import com.techbankglobal.jobs.service.JobApprovalService;import org.springframework.web.bind.annotation.*;import java.security.Principal;import java.util.*;
@RestController @RequestMapping("/api/admin/jobs") public class JobApprovalController {
private final JobApprovalService service;private final JobPostingRepository jobs;private final JobApprovalEventRepository audit;
public JobApprovalController(JobApprovalService service,JobPostingRepository jobs,JobApprovalEventRepository audit){this.service=service;this.jobs=jobs;this.audit=audit;}
@GetMapping("/review") public List<JobPosting> review(){return jobs.findAll().stream().filter(j->Set.of("PENDING","APPROVED","REJECTED").contains(j.status)).toList();}
@PostMapping("/{id}/approve") public JobPosting approve(@PathVariable UUID id,Principal p){return service.transition(id,"APPROVE",p.getName(),null);}
@PostMapping("/{id}/publish") public JobPosting publish(@PathVariable UUID id,Principal p){return service.transition(id,"PUBLISH",p.getName(),null);}
@PostMapping("/{id}/reject") public JobPosting reject(@PathVariable UUID id,@RequestBody Reason reason,Principal p){return service.transition(id,"REJECT",p.getName(),reason.reason());}
@PostMapping("/{id}/unpublish") public JobPosting unpublish(@PathVariable UUID id,Principal p){return service.transition(id,"UNPUBLISH",p.getName(),null);}
@GetMapping("/{id}/history") public List<JobApprovalEvent> history(@PathVariable UUID id){return audit.findByJobIdOrderByCreatedAtAsc(id);}
public record Reason(String reason){}
}
