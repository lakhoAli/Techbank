package com.techbankglobal.jobs.service;
import com.techbankglobal.jobs.model.*;import com.techbankglobal.jobs.repository.*;import org.springframework.stereotype.Service;import org.springframework.transaction.annotation.Transactional;import org.springframework.web.server.ResponseStatusException;import org.springframework.http.HttpStatus;import java.time.LocalDateTime;import java.util.*;
@Service public class JobApprovalService {
private final JobPostingRepository jobs;private final JobApprovalEventRepository audit;
public JobApprovalService(JobPostingRepository jobs,JobApprovalEventRepository audit){this.jobs=jobs;this.audit=audit;}
@Transactional public JobPosting transition(UUID id,String action,String actor,String reason){JobPosting j=jobs.findById(id).orElseThrow(()->new ResponseStatusException(HttpStatus.NOT_FOUND));String old=j.status;
switch(action){
case "APPROVE" -> {require(old,"PENDING","REJECTED");j.status="APPROVED";j.approvedBy=actor;j.approvedAt=LocalDateTime.now();j.rejectionReason=null;}
case "PUBLISH" -> {require(old,"APPROVED");if(j.expiresAt!=null&&!j.expiresAt.isAfter(LocalDateTime.now()))throw new ResponseStatusException(HttpStatus.CONFLICT,"Expired job");j.status="PUBLISHED";j.publishedAt=LocalDateTime.now();}
case "REJECT" -> {require(old,"PENDING","APPROVED");if(reason==null||reason.isBlank())throw new ResponseStatusException(HttpStatus.BAD_REQUEST,"Reason required");j.status="REJECTED";j.rejectionReason=reason;}
case "UNPUBLISH" -> {require(old,"PUBLISHED");j.status="APPROVED";}
case "EXPIRE" -> {require(old,"PUBLISHED","APPROVED");j.status="EXPIRED";}
default -> throw new ResponseStatusException(HttpStatus.BAD_REQUEST,"Unknown action");}
JobApprovalEvent e=new JobApprovalEvent();e.jobId=id;e.action=action;e.actor=actor;e.reason=reason;audit.save(e);return jobs.save(j);}
private void require(String status,String... allowed){if(Arrays.stream(allowed).noneMatch(status::equals))throw new ResponseStatusException(HttpStatus.CONFLICT,"Invalid state transition from "+status);}
}
