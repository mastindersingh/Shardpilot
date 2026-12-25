# Operating and deployment controls

## Mandatory before commercialization
- Confirm with qualified counsel that any owner or operator has appropriate authorization to conduct commercial activities. AI automation does not replace legal authorization.
- Employer approval as required by outside employment, confidentiality, invention assignment and conflicts policy. No employer computers, repositories, templates, credentials, data or vendor contacts.
- Clear working name, select lawful entity/owner, business contact and banking; get accountant and counsel review, agreements, privacy terms, liability and insurance.
- Verify US commercial outreach obligations (FTC: https://www.ftc.gov/business-guidance/resources/can-spam-act-compliance-guide-business); approved sender identity, truthful subject, postal address, unsubscribe process and suppression list. Do not send unsolicited bulk email.
- Do not upload confidential/customer data to any AI provider without contract and consent. Use locally generated reports by default.

## Production checklist (not implemented in prototype)
1. Test endpoints and field coverage against explicitly approved v8/v9 sandbox; validate workload-specific thresholds over weeks of metrics. Elastic API references: https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-health ; https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-stats ; https://www.elastic.co/docs/api/elasticsearch/v8/operation/operation-nodes-stats
2. Customer-run agent/container using dedicated least-privilege expiring API key, TLS and customer secret manager; enforce egress and file access.
3. Set report access controls, encryption, tenant isolation, retention/deletion, incident response and audit logs. No multi-tenant storage or upload in the prototype.
4. Configure scheduled job with monitoring for missed/failed runs, threshold profiles, version compatibility and change-review. Weekly runner provided but not scheduled. Test rejections as time-deltas with node restarts handled.
5. Optional AI summaries from reviewed aggregate metrics and findings only, assert all claims link to evidence, human approves. Model must never issue changes or invent savings.
6. Add billing only after legal/business clearance and approval; signed contracts, official sender, cancellation and support terms. Confirm merchant fees and tax treatment.
7. Deploy website publicly only after approvals; public educational demo is explicitly not a live commercial service. Add verified business email, compliant contact form and real privacy notice; then test end-to-end.
