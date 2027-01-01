package com.techbankglobal.jobs.service;
import com.techbankglobal.jobs.model.JobPosting;import com.techbankglobal.jobs.repository.JobPostingRepository;import org.springframework.stereotype.Service;import org.springframework.transaction.annotation.Transactional;import java.nio.charset.StandardCharsets;import java.security.MessageDigest;import java.util.HexFormat;import java.util.Locale;
@Service public class JobService {
private final JobPostingRepository repo; public JobService(JobPostingRepository repo){this.repo=repo;}
@Transactional public JobPosting ingest(JobPosting job){
if(job.jobTitle==null||job.jobTitle.isBlank()||job.applicationUrl==null||job.applicationUrl.isBlank())throw new IllegalArgumentException("Title and application URL required");
try{String key=String.join("|",norm(job.companyName),norm(job.jobTitle),norm(job.location),norm(job.applicationUrl));job.fingerprint=HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(key.getBytes(StandardCharsets.UTF_8)));}catch(Exception e){throw new IllegalStateException(e);}
return repo.findByFingerprint(job.fingerprint).orElseGet(()->repo.save(job));}
private String norm(String s){return s==null?"":s.trim().toLowerCase(Locale.ROOT).replaceAll("\\s+", " ");}
}
