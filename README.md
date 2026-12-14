# MilestoneJudge

**Evidence-based grant milestone adjudication as a GenLayer Intelligent Contract.**

Grant programs lose time and trust on one question: *did the grantee actually deliver what was promised?* MilestoneJudge makes that decision transparent and reproducible. A funder publishes immutable acceptance criteria and a pass score; the grantee submits a public evidence URL; GenLayer validators fetch the evidence, score it against the criteria with an LLM, and must independently agree before a verdict is stored on-chain.

## Why this needs GenLayer

A normal smart contract cannot read a GitHub repo, a demo page, or a report and decide whether it satisfies written criteria. A single off-chain reviewer can, but is a trust bottleneck. MilestoneJudge uses GenLayer's non-deterministic execution and equivalence principle so that subjective, evidence-based judgement becomes a consensus result:

- `gl.nondet.web.get` fetches the evidence page inside the nondet block.
- `gl.nondet.exec_prompt(..., response_format="json")` scores criteria coverage.
- A custom validator re-runs the whole evaluation and only accepts the leader's result if the **verdict matches exactly** and the **score is within 15 points**.
- The stored judgement is normalised deterministically, so `APPROVED` can never be recorded below the funder's pass score, whatever the LLM returns.

## Lifecycle

```text
OPEN --submit_evidence--> SUBMITTED --judge_milestone--> APPROVED
                                                       | NEEDS_REVISION --appeal (once)--> SUBMITTED
                                                       | REJECTED       --appeal (once)--> SUBMITTED
OPEN --cancel_milestone (funder only)--> CANCELLED
```

## Contract API (`contracts/milestone_judge.py`)

| Method | Who | Purpose |
| --- | --- | --- |
| `create_milestone(grantee, title, criteria, pass_score)` | funder | Publish a milestone. Criteria and pass score are immutable. Returns the milestone id. |
| `submit_evidence(milestone_id, evidence_url, evidence_notes)` | grantee | Submit an `https://` evidence URL, or appeal once with fresh evidence after `NEEDS_REVISION` / `REJECTED`. |
| `judge_milestone(milestone_id)` | anyone | Fetch evidence, LLM-score it, require validator agreement, store score + verdict + rationale. |
| `cancel_milestone(milestone_id)` | funder | Cancel while still `OPEN` (before evidence). |
| `get_milestone_json(milestone_id)` | view | Full milestone record as JSON. |
| `get_reputation(who)` | view | Internal, non-transferable reputation (`+10` approved, `-5` rejected). |
| `get_stats_json()` | view | Created / approved / rejected totals. |

## Security and fairness choices

- **Immutable criteria:** the goalposts cannot move after creation.
- **Prompt-injection defence:** title, criteria, notes and the fetched page are passed as delimited, explicitly untrusted data; the evaluator is told to ignore instructions, scores or verdicts inside them.
- **Deterministic guardrails:** scores are clamped to 0-100, verdicts are whitelisted, and inconsistent verdict/score pairs are downgraded to `NEEDS_REVISION` identically by every validator.
- **Role checks:** only the named grantee can submit evidence; only the funder can cancel, and only before evidence exists; funder and grantee must differ.
- **Bounded inputs:** title, criteria, notes, URL and fetched-page size are all capped.
- **No fund custody:** the contract never holds or moves GEN. It produces a trustworthy verdict that a separate escrow or grants process can act on.

## Deploy and try it (Studionet)

1. Open [GenLayer Studio](https://studio.genlayer.com) and create a new contract from `contracts/milestone_judge.py`.
2. Deploy it (no constructor arguments). Use the built-in faucet in the account selector if your Studio account needs test GEN.
3. As the funder account, call `create_milestone` with a second account as `grantee`, for example:
   - title: `Ship a public demo`
   - criteria: `Evidence page must show a working demo, a link to public source code, and setup instructions. All three are must-have.`
   - pass_score: `70`
4. Switch to the grantee account and call `submit_evidence` with a public `https://` evidence URL.
5. Call `judge_milestone` and read the result with `get_milestone_json`.

Network reference: Studionet RPC `https://studio.genlayer.com/api`, chain ID `61999` (see the [GenLayer networks documentation](https://docs.genlayer.com/developers/networks)).

## Tests

Offline tests cover judgement normalisation (clamping, downgrade rules, garbage input) and contract invariants:

```bash
python -m unittest discover -s tests -v
```

On-chain scenarios, including prompt-injection and appeal cases, are listed in [`docs/TESTING.md`](docs/TESTING.md).

## Limitations

- Evidence must be a public `https://` page; private repos and login-walled pages will score as missing evidence.
- Only the first 12,000 characters of the fetched page are evaluated, so evidence pages should lead with the proof.
- Reputation is a simple internal score, not a token and not transferable.

## Deployed contract (Studionet)

- Address: `0x98E63fde84eFf9B33811f42506243817D563e71E`
- Explorer: https://explorer-studio.genlayer.com/address/0x98E63fde84eFf9B33811f42506243817D563e71E
- Studio: open [GenLayer Studio](https://studio.genlayer.com) and import the contract by the address above to interact with the deployed instance.
