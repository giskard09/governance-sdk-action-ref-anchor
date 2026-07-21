# Provenance — read this before drawing any conclusion

This document states exactly what is real and what is synthetic in this
worked example. Hard honesty is the point: the artifact is worthless if its
provenance is fuzzy.

## What is real

- `action_ref` is derived exactly per `action-ref-v1`
  ([argentum-core/docs/spec/action-ref.md](https://github.com/giskard09/argentum-core/blob/master/docs/spec/action-ref.md)):
  SHA-256 of the RFC 8785 JCS canonicalization of the four preimage fields
  (`agent_id`, `action_type`, `scope`, `timestamp`). The value in
  `artifacts/manifest.json` was independently cross-checked against
  argentum-core's own frozen conformance fixture
  (`examples/conformance/action-ref-v1-baseline.fixture.json`, vector
  `0001-giskard-baseline`) — same JCS + SHA-256 path, same 4-field preimage
  shape.
- The `ActionOutcome` shape (`agentId`, `tool`, `action`, `success`,
  `durationMs`, `output`, `policyRuleId`, `tokensUsed`, `detail`, `error`)
  is not invented — it byte-reproduces
  [`lua-ai-global/governance`](https://github.com/lua-ai-global/governance)'s
  own public source
  (`packages/governance/src/action-recorder.ts`, `runWithOutcome()`).
- The `require_approval` gate (`confirmation` in the envelope) mirrors a
  real, structured artifact: `EnforcementDecision.outcome === "require_approval"`
  with `approvalId` + `approval{id,status,pollUrl,message}`
  (`packages/governance/src/policy.ts`), and `remote-enforce.ts`'s
  `waitForApproval()`, which polls `${baseUrl}/api/v1/approvals/{approvalId}`
  until `"approved"|"denied"|"expired"|"timeout"`. This is a real API
  call/response with a shape to anchor — read directly from `policy.ts` and
  `remote-enforce.ts` before deciding to include it, not assumed from the
  README.
- The HMAC-chain gap this worked example targets is verified against
  `packages/governance/src/audit-integrity.ts`: `IntegrityAuditConfig.signingKey`
  is documented at line 27 as `"HMAC signing key — keep this secret"`, and
  `verify()` recomputes the chain using that same key.
- The on-chain anchor (once `artifacts/anchor.json` exists) is a real
  transaction on Base mainnet; the tx hash and block are independently
  checkable by anyone via `verifier/verify.py`.

## What is synthetic — declared

- **No running `governance-sdk` instance, no real policy engine, no real
  approval.** `agentId`, `timestamp`, `params`, `confirmation`, and `result`
  are all constructed in `scripts/produce.py`, not captured from a live
  `runWithOutcome()` call, a real `enforce()` evaluation, or a real
  `require_approval` round-trip.
- **All ids, hashes and outputs use the conventional `deadbeef` marker**
  (`rule-deadbeef-01`, `appr-deadbeef0001`, `deadbeef-query`) to signal at a
  glance that none of them is a real policy rule, approval, or tool output.

## What this therefore does and does not show

- **Does show:** the `action_ref` derivation applies unchanged to
  `governance-sdk`'s own `ActionOutcome`/`EnforcementDecision` shapes — same
  four canonical fields, same JCS + SHA-256 path used by every other emitter
  in the spec's cross-reference list. It also surfaces the specific gap
  `audit-integrity.ts` leaves open by design: its HMAC-SHA256 chain proves
  tamper-evidence to whoever holds `signingKey` — an **operator-side**
  guarantee, since `verify()` needs the same secret used to sign. This
  worked example's envelope (`params_digest`, `confirmation_digest` over the
  real `require_approval` gate, `result_digest`) lets a third party who does
  **not** have `signingKey` recompute all three digests from declared JSON
  and check a public, permissionless, on-chain timestamp for them —
  independent of the SDK host's own database or shared secret.
- **Is complementary to, not a claim that HMAC chaining is broken or
  insufficient for its own purpose.** The HMAC chain is a real,
  working integrity primitive for parties who share the key (e.g. an
  auditor the operator has onboarded). `action_ref` + anchor targets the
  case where no such relationship or shared secret exists.
- **Does not show:** that `lua-ai-global/governance` has integrated,
  endorsed, or adopted `action_ref`. It is our worked example applying a
  public spec to `governance-sdk`'s own public source. No claim of
  "governance-sdk integrated us," no claim of on-chain adoption, no cited
  quote. If someone reads it as adoption, that reading is wrong.
