# Failure analysis (default configuration: section-120 / hybrid / k=3)

18 of 53 questions are wrong (dev and test combined, because this analysis is descriptive).

| root cause | count | fixed by excluding superseded docs | fixed by perfect retrieval (oracle) |
|---|---|---|---|
| wrong_abstention (threshold_or_vocabulary) | 6 | 0/6 | 0/6 |
| outdated_version | 4 | 4/4 | 4/4 |
| retrieval_miss | 3 | 0/3 | 0/3 |
| sentence_selection | 2 | 0/2 | 0/2 |
| wrong_abstention (retrieval_miss) | 1 | 0/1 | 0/1 |
| incomplete_multi_hop | 1 | 0/1 | 0/1 |
| answered_unanswerable | 1 | 0/1 | 0/1 |

**Faithful but wrong:** 10 of the 10 wrong answers that were not abstentions scored faithfulness 1.00. The answer was supported by the retrieved text; the retrieved text (or the sentence picked from it) was the wrong one. Faithfulness cannot see this, which is why retrieval hit-rate and answer correctness are reported next to it.

## Every failure

### wrong_abstention (threshold_or_vocabulary) (6)

- **q03** (single, test): What is the minimum password length?  
  gold: security-policy; retrieved: it-faq#1, security-policy#0, pricing-plans#2  
  answer: I could not find this in the documents.
- **q24** (paraphrase, test): How long do I have to tell the company if my laptop gets stolen?  
  gold: security-policy; retrieved: security-policy#1, equipment-policy#3, security-policy#0  
  answer: I could not find this in the documents.
- **q26** (paraphrase, test): When does the end-of-year code freeze start?  
  gold: deployment-process; retrieved: deployment-process#1, performance-review-process#0, performance-review-process#3  
  answer: I could not find this in the documents.
- **q28** (paraphrase, dev): How frequently does Tidewell check whether an alert should fire?  
  gold: architecture-overview; retrieved: webhooks#3, architecture-overview#0, onboarding-guide#2  
  answer: I could not find this in the documents.
- **q30** (paraphrase, test): What happens if the main on-call engineer does not answer a page?  
  gold: on-call-policy; retrieved: on-call-policy#0, on-call-policy#2, on-call-policy#3  
  answer: I could not find this in the documents.
- **q41** (multi_doc, test): A team wants to buy a $12,000 tool. How many quotes are needed and who must approve the spend?  
  gold: expense-policy, procurement-policy; retrieved: code-review-guidelines#0, expense-policy#1, procurement-policy#0  
  answer: I could not find this in the documents.

### outdated_version (4)

- **q36** (version_conflict, test): What is the nightly hotel cap in most cities?  
  gold: travel-policy-2025; retrieved: travel-policy-2025#1, travel-policy-2023#1, backup-disaster-recovery#0  
  answer: Hotel stays are capped at $220 per night in most cities and $300 per night in tier-1 cities. [travel-policy-2025#1] Hotel stays are capped at $180 per night in most cities and $240 per night in New York, San Francisco, London and Singapore. [travel-policy-2023...
- **q37** (version_conflict, dev): How many days after returning from a trip must the travel expense report be filed?  
  gold: travel-policy-2025; retrieved: travel-policy-2023#4, travel-policy-2025#4, expense-policy#0  
  answer: Travel expense reports must be filed within 60 days of returning from the trip. [travel-policy-2023#4] Travel expenses must be submitted within 30 days of returning from the trip, in line with the Expense Policy. [travel-policy-2025#4]
- **q38** (version_conflict, test): What is the daily meal allowance while traveling?  
  gold: travel-policy-2025; retrieved: travel-policy-2023#2, travel-policy-2025#2, travel-policy-2023#3  
  answer: The daily meal allowance while traveling is $60 per day. [travel-policy-2023#2] The daily meal allowance while traveling is $55 per day. [travel-policy-2025#2]
- **q39** (version_conflict, test): How far ahead must travel be booked through the Wayfare portal?  
  gold: travel-policy-2025; retrieved: travel-policy-2023#3, travel-policy-2025#3, travel-policy-2023#0  
  answer: Travel should be booked through the Wayfare portal at least 7 days before departure. [travel-policy-2023#3] All travel must be booked through the Wayfare portal at least 14 days before departure. [travel-policy-2025#3]

### retrieval_miss (3)

- **q04** (single, test): How quickly must the team respond to a SEV1 incident?  
  gold: incident-response-runbook; retrieved: incident-response-runbook#2, incident-response-runbook#3, incident-response-runbook#1  
  answer: For SEV1 and SEV2 incidents the status page must be updated within 15 minutes of declaring the incident, and then every 30 minutes until the incident is resolved. [incident-response-runbook#2] A blameless postmortem is required for every SEV1 and SEV2 incident...
- **q44** (multi_doc, test): When must a lost laptop be reported, and how soon must equipment be returned after the last working day?  
  gold: security-policy, equipment-policy; retrieved: equipment-policy#2, equipment-policy#3, equipment-policy#0  
  answer: Equipment must be returned within 14 days of the last working day. [equipment-policy#2]
- **q46** (multi_doc, test): What is the API rate limit for the plan that promises 99.9% uptime?  
  gold: sla-and-support, api-rate-limits; retrieved: api-rate-limits#0, api-rate-limits#2, api-rate-limits#3  
  answer: Rate limits apply per API key per minute. [api-rate-limits#0] A key may burst up to 2 times its limit for up to 10 seconds. [api-rate-limits#0]

### sentence_selection (2)

- **q23** (paraphrase, test): How much time off do I get each year?  
  gold: leave-policy; retrieved: on-call-policy#1, backup-disaster-recovery#0, leave-policy#0  
  answer: A page handled between 22:00 and 06:00 local time that needs more than 30 minutes of work earns 4 hours of compensatory time off. [on-call-policy#1]
- **q32** (numeric, dev): What service credit applies if monthly uptime is 98%?  
  gold: sla-and-support; retrieved: sla-and-support#1, sla-and-support#0, expense-policy#3  
  answer: If monthly uptime falls below the commitment but stays at or above 99.0%, the customer receives a 10% credit. [sla-and-support#1]

### wrong_abstention (retrieval_miss) (1)

- **q27** (paraphrase, test): Can I get my money back if I cancel a yearly subscription after two weeks?  
  gold: refund-policy; retrieved: backup-disaster-recovery#0, okr-process#0, procurement-policy#3  
  answer: I could not find this in the documents.

### incomplete_multi_hop (1)

- **q42** (multi_doc, test): After a customer closes their account, how long is production data kept and how long do backups of it survive?  
  gold: data-retention-policy, backup-disaster-recovery; retrieved: data-retention-policy#2, security-policy#0, backup-disaster-recovery#0  
  answer: When a customer closes an account, production data is purged within 30 days. [data-retention-policy#2]

### answered_unanswerable (1)

- **q50** (unanswerable, test): What is the maximum number of dashboards allowed on the Pro plan?  
  gold: none (unanswerable); retrieved: api-rate-limits#0, data-retention-policy#0, data-retention-policy#1  
  answer: The Free plan allows 60 requests per minute, the Pro plan allows 600 requests per minute, and the Enterprise plan allows 6,000 requests per minute. [api-rate-limits#0]

