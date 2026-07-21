# governance-sdk-action-ref-anchor

A worked example that derives an **`action_ref`** — a deterministic,
content-addressed identifier for an agent action
([`action-ref-v1`](https://github.com/giskard09/argentum-core/blob/master/docs/spec/action-ref.md)) —
for a synthetic `ActionOutcome` recorded via
[`lua-ai-global/governance`](https://github.com/lua-ai-global/governance)'s
(npm `governance-sdk`) `runWithOutcome()`, and anchors it permissionlessly
on-chain, giving it a property the recorded outcome does not have on its
own: an **externally verifiable, third-party-checkable record**, checkable
without holding the SDK's own HMAC signing key.

The timestamp of the anchor is the point. This is not outreach and not a
claim of adoption — it is a worked example, byte-exact against the public
spec and `governance-sdk`'s own public source.

> **Provenance, up front (read `PROVENANCE.md` for the full statement).**
> The `action_ref` here is derived exactly per `action-ref-v1` and
> cross-checked against argentum-core's own frozen conformance fixture. The
> `ActionOutcome`/`EnforcementDecision`/HMAC-chain shapes are modeled on
> `governance-sdk`'s own public source — but it was **NOT produced by a
> running governance-sdk instance**: no real policy engine, no real
> approval, no real recorded outcome. All ids and outputs are
> obviously-synthetic `deadbeef` placeholders. Nothing here — on-chain or
> in this repo — implies that `lua-ai-global/governance` integrated,
> endorsed, or adopted `action_ref`.

## Not "you fail" — "complementary to whom"

`governance-sdk` ships a real tamper-evident audit chain
(`audit-integrity.ts`): HMAC-SHA256, each event's hash includes the
previous one, `signingKey` documented at line 27 as *"keep this secret"*.
That's a working integrity guarantee — for anyone who holds `signingKey`.
`action_ref` + a public anchor prove the same non-tampering / existence-in-time
property to anyone who does **not**: no shared secret required, just the
declared JSON and a public RPC call. Same framing as the Tether/Fireblocks
worked examples — complementary layer, not a claim that HMAC chaining is
broken or insufficient for its own purpose.

```
   governance-sdk runWithOutcome() ActionOutcome   public chain (Base)
   ┌───────────────────────────┐                 ┌────────────────────────┐
   │ agent_id, action_type,     │  JCS+SHA256     │ AnchorRegistry         │
   │ scope, timestamp           │────────────────▶│  anchor(bytes32 ref)   │
   │ + params/confirmation/     │  action_ref     │  Anchored(ref,by,time) │
   │   result digests           │                 └────────────────────────┘
   └───────────────────────────┘                  operator-independent,
        HMAC chain: operator-side                 no shared secret required
        (needs signingKey to verify)
```

## The real pre-execution gate

`governance-sdk` has a genuine, structured pre-execution gate worth
anchoring: `EnforcementDecision.outcome === "require_approval"`
(`policy.ts`) carries `approvalId` + `approval{id,status,pollUrl,message}`,
and `remote-enforce.ts`'s `waitForApproval()` polls
`/api/v1/approvals/{approvalId}` until `"approved"|"denied"|"expired"|"timeout"`
— a real API call/response with a shape to anchor, not a prompt-level
instruction. This envelope therefore has all three fields (`params_digest`,
`confirmation_digest`, `result_digest`) — same three-field pattern as
[`wdk-action-ref-anchor`](https://github.com/giskard09/wdk-action-ref-anchor)
(Tether), unlike the two-field envelopes used where no such gate exists
(e.g. [`paypal-action-ref-anchor`](https://github.com/giskard09/paypal-action-ref-anchor)).

## Doctrine: spec-agnostic to governance-sdk's format

We derive `action_ref` from the four canonical fields only. We do **not**
ask `lua-ai-global/governance` to adopt any anchoring infrastructure,
change its API, or emit any new fields. The integration lives entirely in
how a recorded `ActionOutcome` *could* be anchored; the SDK's public source
is the input, the anchor is the added property.

## What's here

| Path | What it is |
|------|-----------|
| `scripts/produce.py` | Derives `action_ref` per `action-ref-v1` (JCS RFC 8785 + SHA-256) for a synthetic `ActionOutcome`, plus the `params_digest`/`confirmation_digest`/`result_digest` envelope. |
| `verifier/verify.py` | Independent (stdlib-only) verifier: recomputes all three digests from the declared JSON and confirms the matching `Anchored` event on Base mainnet. |
| `artifacts/` | The canonical instance: `manifest.json` (preimage, digests, envelope) and `anchor.json` (tx/block, once anchored). |
| `scripts/anchor.sh` | The exact `cast` command used to anchor `action_ref`. |
| `PROVENANCE.md` | Exactly what is and isn't real about this artifact. Read it. |

## Reproduce

```bash
# 1. derive action_ref + the envelope digests
python3 scripts/produce.py artifacts

# 2. anchor action_ref on Base mainnet (see scripts/anchor.sh)

# 3. independently verify the derivation and the on-chain anchor
python3 verifier/verify.py
```

## The anchor

- **Registry:** `0x49fEcA52bC634a9Ab773226D16619deC547794aa` (same CREATE2
  address on Base 8453, Arbitrum One 42161, Ink 57073).
- **Function:** `anchor(bytes32 ref)` — permissionless, no owner/roles/funds.
- **Event:** `Anchored(bytes32 indexed ref, address indexed anchoredBy, uint256 timestamp)`.
- The anchored `ref` for this instance and its tx/block are in
  `artifacts/anchor.json`.

## Related worked examples

Same pattern, other formats: [`dapr-history-anchor`](https://github.com/giskard09/dapr-history-anchor)
(Dapr Verifiable Execution), [`scitt-capsule-anchor`](https://github.com/giskard09/scitt-capsule-anchor)
(SCITT Agent Action Capsule), [`r0x-action-ref-anchor`](https://github.com/giskard09/r0x-action-ref-anchor)
(Robinhood Chain / project-r0x), [`pay-kit-action-ref-anchor`](https://github.com/giskard09/pay-kit-action-ref-anchor)
(Solana Foundation pay-kit MPP), [`wdk-action-ref-anchor`](https://github.com/giskard09/wdk-action-ref-anchor)
(Tether WDK MCP toolkit), [`paypal-action-ref-anchor`](https://github.com/giskard09/paypal-action-ref-anchor)
(PayPal agent-toolkit), [`turnkey-action-ref-anchor`](https://github.com/giskard09/turnkey-action-ref-anchor)
(Turnkey enclave-backed wallets), [`browser-use-action-ref-anchor`](https://github.com/giskard09/browser-use-action-ref-anchor)
(browser-use agent run traces).

## License

MIT.
