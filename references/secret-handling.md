# Secret Handling (IronClaw-Oriented)

## Objective
Use IronClaw-managed secrets so runtime can sign with ETH key and submit AR transactions without exposing raw key material in logs or repos.

## Pattern

1. Retrieve `ETH_PRIVATE_KEY` and `ARWEAVE_JWK` from IronClaw at runtime.
2. Materialize secrets in memory only when possible.
3. If temp files are required (AR JWK), write to ephemeral path and shred on completion.
4. Clear process env vars after operation where feasible.
5. Never print secret content.

## Minimum controls

- Access policy scoped to this skill runtime.
- Rotate ETH and AR credentials on schedule and on suspected compromise.
- Keep an access audit trail (who/what retrieved secret, when).
- Fail closed if secret retrieval fails.
