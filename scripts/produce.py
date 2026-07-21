#!/usr/bin/env python3
"""
Produces an action_ref for a synthetic `governance-sdk` (lua-ai-global/governance,
npm `governance-sdk`) ActionOutcome recorded via `runWithOutcome()`, following
action-ref-v1 (argentum-core, JCS RFC 8785 + SHA-256) byte-for-byte, and
emits the artifacts needed to anchor + independently verify it.

PROVENANCE: this is NOT captured from a running governance-sdk instance.
The outcome/confirmation/gate shapes are modeled on lua-ai-global/governance's
own public source:
- packages/governance/src/action-recorder.ts (runWithOutcome, ActionOutcome:
  agentId, tool, action, success, durationMs, output, policyRuleId,
  tokensUsed, detail, error).
- packages/governance/src/policy.ts (EnforcementDecision: blocked, reason,
  ruleId, outcome ("allow"|"block"|"warn"|"require_approval"|"mask"),
  approvalId, approval{id,status,pollUrl,message} for the "require_approval"
  outcome).
- packages/governance/src/remote-enforce.ts (waitForApproval polls
  `${baseUrl}/api/v1/approvals/${approvalId}` -> "approved"|"denied"|
  "expired"|"timeout").
- packages/governance/src/audit-integrity.ts (HMAC-SHA256 hash chain,
  IntegrityAuditConfig.signingKey "keep this secret" at line 27 — chain
  verification is only checkable by whoever holds signingKey).

No claim that governance-sdk emits action_ref today, and no claim of
integration, adoption, or endorsement by lua-ai-global/governance.
"""
import hashlib
import json
import os
import sys

OUT_DIR = sys.argv[1] if len(sys.argv) > 1 else "artifacts"
os.makedirs(OUT_DIR, exist_ok=True)


def jcs(obj):
    return json.dumps(obj, separators=(",", ":"), sort_keys=True, ensure_ascii=False)


def sha256_hex(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()


# --- 1. The four required action-ref-v1 preimage fields --------------------
# Per argentum-core/docs/spec/action-ref.md: only these four fields enter the
# hash. action_type/scope mirror the recorded ActionOutcome's own `tool`/
# `action` fields (action-recorder.ts:57-67); agent_id maps directly from
# ActionOutcome.agentId; terminal executing agent is this worked example's
# synthetic identity. Byte-exact against argentum-core's frozen conformance
# fixture (examples/conformance/action-ref-v1-baseline.fixture.json): same
# JCS + SHA-256 path, same 4-field preimage shape as vector 0001-giskard-baseline.
timestamp = "2026-07-21T16:00:00.000Z"
preimage = {
    "agent_id": "worked-example.governance-sdk-action-ref-anchor",
    "action_type": "governance.action.search",
    "scope": "governance-sdk:runWithOutcome:tool:search",
    "timestamp": timestamp,
}
jcs_payload = jcs(preimage)
action_ref = sha256_hex(jcs_payload)

# --- 2. Additive envelope fields — governance-sdk-specific context ---------
# These do NOT enter the action_ref hash (per action-ref-v1: only the 4
# preimage fields are hashed). They travel alongside as declared context a
# downstream verifier can check independently:
#   params       — the declared pre-execution request: agentId/tool/action
#                  passed into runWithOutcome() (action-recorder.ts:47-51),
#                  plus the policyRuleId the engine attached.
#   confirmation — governance-sdk DOES have a real, structured pre-execution
#                  gate: EnforcementDecision.outcome === "require_approval"
#                  (policy.ts:172-190) carries approvalId + approval{id,
#                  status,pollUrl,message}; remote-enforce.ts's
#                  waitForApproval() polls
#                  `${baseUrl}/api/v1/approvals/${approvalId}` until
#                  "approved"|"denied"|"expired"|"timeout". Modeled here as
#                  that same shape, resolved "approved" — a real API
#                  call/response with a shape to anchor (unlike a
#                  prompt-level "confirm before signing" instruction).
#   result       — the recorded ActionOutcome after execution
#                  (action-recorder.ts:57-67): success, durationMs, output,
#                  policyRuleId, tokensUsed, detail.
#
# All ids, hashes and outputs below are OBVIOUSLY-SYNTHETIC placeholders
# using the conventional "deadbeef" marker — not a real governance-sdk
# instance, no real policy engine, no real approval.
params = {
    "agentId": "worked-example.governance-sdk-action-ref-anchor",
    "tool": "search",
    "action": "query",
    "policyRuleId": "rule-deadbeef-01",
}
params_digest = sha256_hex(jcs(params))

# require_approval gate — mirrors EnforcementDecision (policy.ts:172-190) +
# remote-enforce.ts's waitForApproval() final resolved status.
confirmation = {
    "outcome": "require_approval",
    "approvalId": "appr-deadbeef0001",
    "approval": {
        "id": "appr-deadbeef0001",
        "status": "approved",
        "pollUrl": "/api/v1/approvals/appr-deadbeef0001",
        "message": "Approve search query for worked-example.governance-sdk-action-ref-anchor?",
    },
    "resolved_at_utc": timestamp,
}
confirmation_digest = sha256_hex(jcs(confirmation))

# Result — mirrors the recorded ActionOutcome (action-recorder.ts:57-67)
# after the wrapped action completes.
result = {
    "success": True,
    "durationMs": 842,
    "output": "3 results for deadbeef-query",
    "policyRuleId": "rule-deadbeef-01",
    "tokensUsed": 128,
    "detail": {"source": "worked-example"},
}
result_digest = sha256_hex(jcs(result))

envelope = {
    "packet_version": "1.0",
    "action_ref": action_ref,
    "hash_algo": "sha256",
    "preimage_format": "jcs-rfc8785-v1",
    "preimage": preimage,
    "capability": "governance-sdk.runWithOutcome",
    "params_digest": params_digest,
    "confirmation_digest": confirmation_digest,
    "result_digest": result_digest,
    "generated_at_utc": timestamp,
}

manifest = {
    "fixture_id": "governance-sdk-action-outcome-worked-example",
    "spec": "action-ref-v1 (argentum-core, docs/spec/action-ref.md)",
    "preimage": preimage,
    "jcs_payload": jcs_payload,
    "action_ref": action_ref,
    "anchor_ref_bytes32": "0x" + action_ref,
    "anchor_registry": "0x49fEcA52bC634a9Ab773226D16619deC547794aa",
    "anchor_chain": "Base mainnet (chainId 8453)",
    "envelope": envelope,
    "params": params,
    "confirmation": confirmation,
    "result": result,
    "hmac_chain_gap": (
        "governance-sdk's own tamper-evident audit (audit-integrity.ts) is "
        "HMAC-SHA256 hash chaining keyed by IntegrityAuditConfig.signingKey "
        "('HMAC signing key -- keep this secret', audit-integrity.ts:27). "
        "verify() recomputes the chain with that same key, so the chain "
        "proves integrity to whoever holds signingKey -- an operator-side "
        "guarantee. action_ref + this on-chain anchor prove the same "
        "existence/non-tampering property to anyone who does NOT have the "
        "key: a third party recomputes action_ref and the three envelope "
        "digests from declared JSON alone and checks a public, "
        "permissionless Anchored event -- no shared secret required. "
        "Complementary layers, not a claim that HMAC chaining is broken or "
        "insufficient for its own purpose."
    ),
    "provenance": (
        "Synthetic worked example. ActionOutcome / EnforcementDecision / "
        "audit-integrity shapes are modeled on lua-ai-global/governance's "
        "own public source (packages/governance/src/action-recorder.ts, "
        "policy.ts, remote-enforce.ts, audit-integrity.ts). NOT captured "
        "from a running governance-sdk instance, a real policy engine, or "
        "a real approval. All ids and outputs are synthetic 'deadbeef' "
        "placeholders. No claim that governance-sdk emits action_ref "
        "today, or has integrated/adopted/endorsed this pattern."
    ),
}

with open(os.path.join(OUT_DIR, "manifest.json"), "w") as f:
    json.dump(manifest, f, indent=2, sort_keys=True)
    f.write("\n")

print("=== governance-sdk-action-ref-anchor : producer ===")
print(f"jcs_payload = {jcs_payload}")
print(f"action_ref  = {action_ref}")
print(f"anchor ref (bytes32) = 0x{action_ref}")
print(f"wrote {OUT_DIR}/manifest.json")
