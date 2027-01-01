package com.techbankglobal.jobs.notification;
import com.techbankglobal.jobs.model.*;import com.techbankglobal.jobs.repository.*;import org.springframework.beans.factory.annotation.Value;import org.springframework.scheduling.annotation.Scheduled;import org.springframework.stereotype.Service;import java.util.*;
@Service public class WhatsAppDispatcher {
private final WhatsAppOutbox outbox;private final MetaWhatsAppClient meta;private final JobNotificationRepository notifications;private final CandidateRepository candidates;private final JobPostingRepository jobs;private final boolean enabled;
public WhatsAppDispatcher(WhatsAppOutbox outbox,MetaWhatsAppClient meta,JobNotificationRepository notifications,CandidateRepository candidates,JobPostingRepository jobs,@Value("${jobs.whatsapp.enabled:false}") boolean enabled){this.outbox=outbox;this.meta=meta;this.notifications=notifications;this.candidates=candidates;this.jobs=jobs;this.enabled=enabled;}
@Scheduled(fixedDelayString="${WHATSAPP_DISPATCH_POLL_MS:5000}") public void poll(){if(!enabled)return;for(int i=0;i<20;i++)if(!dispatchOne())break;}
public boolean dispatchOne(){Optional<WhatsAppOutbox.Claim> optional=outbox.claim();if(optional.isEmpty())return false;WhatsAppOutbox.Claim claim=optional.get();try{JobNotification n=notifications.findById(claim.notificationId()).orElseThrow();Candidate c=candidates.findById(n.candidateId).orElseThrow();JobPosting j=jobs.findById(n.jobId).orElseThrow();if(!c.whatsappOptIn||c.whatsappNumber==null||!c.whatsappNumber.matches("[1-9][0-9]{7,14}")||!"PUBLISHED".equals(j.status)){outbox.dead(claim,"Consent withdrawn, invalid recipient or job unpublished");return true;}
MetaWhatsAppClient.Result result=meta.send(c.whatsappNumber,j.jobTitle,j.companyName==null?"Employer":j.companyName,j.applicationUrl);
if(result.messageId()!=null){outbox.complete(claim,result.messageId());return true;}
if(result.retryable()&&claim.attempt()<4){long backoff=(long)Math.pow(2,claim.attempt())*30L+java.util.concurrent.ThreadLocalRandom.current().nextLong(10,30);outbox.retry(claim,result.reason(),backoff);}else outbox.dead(claim,result.uncertain()?"RECONCILE: "+result.reason():result.reason());return true;
}catch(Exception e){outbox.dead(claim,"RECONCILE: local processing failed");return true;}}
}
