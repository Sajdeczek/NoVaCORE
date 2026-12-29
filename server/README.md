# NovaPulse server contract

This directory contains an API contract only. No server implementation is
included, no endpoint is deployed, and the 3DS firmware makes no network calls.

Read `../docs/NOVAPULSE_HOSTING.md` before choosing a host. The initial proposed
host is a serverless service, not a second PC. The OpenAPI document uses
`pulse.example.invalid` deliberately so no unowned endpoint can be contacted.

Before any real deployment, implement and review:
- HTTPS-only API and strict request validation;
- a durable, expiring session store;
- cryptographically secure ephemeral client tokens;
- rate limits and abuse protection;
- opt-in UI and immediate opt-out;
- privacy notice and provider log-retention review;
- outage behavior that never blocks normal console/game use.

The public number must be labelled **active sessions**, not **active people**.
