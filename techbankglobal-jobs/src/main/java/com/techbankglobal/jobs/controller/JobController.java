package com.techbankglobal.jobs.controller;
import com.techbankglobal.jobs.model.*;import com.techbankglobal.jobs.repository.*;import com.techbankglobal.jobs.service.*;import org.springframework.web.bind.annotation.*;import org.springframework.http.HttpStatus;import java.util.*;
@RestController @RequestMapping("/api") public class JobController {
private final JobPostingRepository jobs;private final CandidateRepository candidates;private final JobService ingest;private final MatchingService matching;
public JobController(JobPostingRepository jobs,CandidateRepository candidates,JobService ingest,MatchingService matching){this.jobs=jobs;this.candidates=candidates;this.ingest=ingest;this.matching=matching;}
@GetMapping("/jobs") public List<JobPosting> jobs(){return jobs.findAll().stream().filter(j->"PUBLISHED".equals(j.status)).toList();}
@GetMapping("/jobs/{id}") public JobPosting job(@PathVariable UUID id){JobPosting j=jobs.findById(id).orElseThrow();if(!"PUBLISHED".equals(j.status))throw new NoSuchElementException();return j;}
@PostMapping("/admin/jobs") @ResponseStatus(HttpStatus.CREATED) public JobPosting add(@RequestBody JobPosting j){j.id=null;j.status="PENDING";j.approvedAt=null;j.approvedBy=null;j.publishedAt=null;return ingest.ingest(j);}
@PostMapping("/candidates") @ResponseStatus(HttpStatus.CREATED) public Candidate candidate(@RequestBody Candidate c){return candidates.save(c);}
@GetMapping("/candidates/{id}/matches") public List<MatchingService.MatchResult> matches(@PathVariable UUID id){return matching.matches(id);}
}
