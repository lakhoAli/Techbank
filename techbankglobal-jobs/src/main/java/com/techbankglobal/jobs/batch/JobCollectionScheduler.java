package com.techbankglobal.jobs.batch;
import org.springframework.batch.core.*;import org.springframework.batch.core.launch.JobLauncher;import org.springframework.beans.factory.annotation.Value;import org.springframework.scheduling.annotation.Scheduled;import org.springframework.stereotype.Component;
@Component public class JobCollectionScheduler {
private final JobLauncher launcher;private final Job job;private final boolean enabled;
public JobCollectionScheduler(JobLauncher launcher,Job importJobs,@Value("${jobs.batch.enabled:false}") boolean enabled){this.launcher=launcher;this.job=importJobs;this.enabled=enabled;}
@Scheduled(cron="${jobs.batch.cron:0 0 */6 * * *}") public void run()throws Exception{if(enabled)launcher.run(job,new JobParametersBuilder().addLong("run",System.currentTimeMillis()).toJobParameters());}
}
