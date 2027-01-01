package com.techbankglobal.jobs.service;
import com.techbankglobal.jobs.model.*;import com.techbankglobal.jobs.repository.*;import org.springframework.stereotype.Service;import java.util.*;import java.util.regex.*;import java.util.stream.Collectors;
@Service public class MatchingService {
private final JobPostingRepository jobs;private final CandidateRepository candidates;
public MatchingService(JobPostingRepository jobs,CandidateRepository candidates){this.jobs=jobs;this.candidates=candidates;}
public record MatchResult(UUID jobId,String title,int score){}
public List<MatchResult> matches(UUID id){Candidate c=candidates.findById(id).orElseThrow();return jobs.findAll().stream().filter(j->"PUBLISHED".equals(j.status)).filter(j->!c.remoteOnly||j.remote).map(j->new MatchResult(j.id,j.jobTitle,score(c,j))).sorted(Comparator.comparingInt(MatchResult::score).reversed()).toList();}
public int score(Candidate c,JobPosting j){Set<String> wanted=skills(j.requiredSkills),owned=skills(c.skills);int skill=wanted.isEmpty()?0:(int)Math.round(40.0*wanted.stream().filter(owned::contains).count()/wanted.size());int exp=experience(c,j);int location=(j.remote||same(c.preferredLocation,j.location))?15:0;int category=same(c.preferredCategory,j.jobCategory)?10:0;int employment=same(c.preferredEmployment,j.employmentType)?10:0;int salary=c.minSalary!=null&&j.salaryMax!=null&&j.salaryMax.compareTo(c.minSalary)>=0?5:0;return skill+exp+location+category+employment+salary;}
private int experience(Candidate c,JobPosting j){if(c.yearsExperience==null||j.experienceLevel==null)return 0;Matcher m=Pattern.compile("(\\d+(?:\\.\\d+)?)\\s*(?:-|to|\u2013)\\s*(\\d+(?:\\.\\d+)?)").matcher(j.experienceLevel);double years=c.yearsExperience.doubleValue();if(m.find())return years>=Double.parseDouble(m.group(1))&&years<=Double.parseDouble(m.group(2))?20:0;m=Pattern.compile("(\\d+(?:\\.\\d+)?)\\s*\\+?").matcher(j.experienceLevel);return m.find()&&years>=Double.parseDouble(m.group(1))?20:0;}
private Set<String> skills(String s){if(s==null)return Set.of();return Arrays.stream(s.toLowerCase(Locale.ROOT).split(",")).map(String::trim).filter(x->!x.isEmpty()).collect(Collectors.toSet());}
private boolean same(String a,String b){return a!=null&&b!=null&&a.equalsIgnoreCase(b);}
}
