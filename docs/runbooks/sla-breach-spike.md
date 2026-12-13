# Runbook: SLA breach spike

**Alert**: `SanadSlaBreachSpike` (> 20 breaches in 30 min). This is a **business** alert, not a
system fault, but first rule out a system cause.

1. **Is it real?** Compare `sanad_requests_created_total`: did intake jump (an incident in the
   city, a campaign)? If intake is normal but breaches jumped, suspect the system:
   - Was the worker down for a while, so breaches are being detected in a batch now?
   - Did someone change the SLA policy or the server clock/time zone?
2. **If real**: notify the operations manager for the affected tenant with the list of breached
   references (Dashboard → Requests → filter by status, priority).
3. **If system-caused**: follow `outbox-lag.md`, and open a SEV3 for the root cause.
