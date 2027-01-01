package com.techbankglobal.jobs.model;
import jakarta.persistence.*;import java.util.UUID;import java.math.BigDecimal;
@Entity @Table(name="candidates") public class Candidate {
@Id @GeneratedValue(strategy=GenerationType.UUID) public UUID id;
@Column(nullable=false) public String email;
public String skills;
@Column(name="years_experience") public BigDecimal yearsExperience;
@Column(name="preferred_location") public String preferredLocation;
@Column(name="remote_only") public boolean remoteOnly;
@Column(name="preferred_category") public String preferredCategory;
@Column(name="preferred_employment") public String preferredEmployment;
@Column(name="min_salary") public BigDecimal minSalary;
@Column(name="notifications_opt_in") public boolean notificationsOptIn;
@Column(name="whatsapp_number") public String whatsappNumber;
@Column(name="whatsapp_opt_in") public boolean whatsappOptIn;
}
