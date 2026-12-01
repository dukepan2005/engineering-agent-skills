---
name: go-gf-backend-review
description: Run an evidence-backed, read-only Go or GoFrame backend review through one independent reviewer, covering the exact change delta, production paths, project boundaries, and focused verification.
---

# Go / GoFrame Backend Review

Review the actual change delta, not a hypothetical function in isolation. Report only issues introduced or made unsafe by the change that can be reached through a real production path. This skill coordinates one independent reviewer and produces a human review, not `review.json` or PR comments.

Use this workflow after each implementation task, after a major Go feature, before merge, or whenever the user requests an independent review.

## Authority and Workspace Safety

- Read-only: preserve existing changes; do not edit, reset, switch branches, stage, commit, push, or merge.
- Read the target repository's `AGENTS.md` (or equivalent instructions) first. Repository conventions override generic Go or GoFrame advice: do not flag established layering, generated-code boundaries, routers, or test frameworks solely from generic preference.
- Target the Go version declared in `go.mod`; do not recommend APIs unsupported by `go.mod`.

## Workflow

1. **Resolve scope first.** Record the checkout, branch, `HEAD`, and worktree status. Resolve exactly one input mode and immutable endpoints:
   - **PR**: resolve actual base, head, and `merge-base`; review `merge-base...head`.
   - **Single commit `C`**: resolve `C` and its first parent `C^1`; review `C^1...C` (note first-parent use for merges unless another parent is given).
   - **Commit range `A..B`**: verify `A` is an ancestor of `B`; review `A...B` and list commits with `A..B`. Stop if non-ancestral and ask for a baseline.
   - **Branch comparison (`base -> target`)**: compute `merge-base`; review `merge-base...target`.
   - **Working-tree / pre-commit** *(only when explicitly requested)*: record `HEAD` as immutable base and review `git status -sb`, `git diff HEAD`, and untracked files in scope.
   If refs or mode are ambiguous, stop and ask. Never silently substitute a default branch or mix uncommitted changes into a commit/PR review.

2. **Gather authoritative context.** Read repository instructions (`AGENTS.md`), commit/PR descriptions, and any referenced specs. For large diffs mixing generated code (e.g., GoFrame DAO/DO/entity, `*.pb.go`, mocks) with hand-written code, partition them so review depth focuses on hand-written production code and migrations while checking generated files for schema/contract alignment.

3. **Dispatch one independent reviewer.** Send a compact, self-contained brief with repo path, mode, immutable endpoints, exact diff command, concise change summary, authoritative doc paths, read-only rules, and finding format. Do not pass full conversation history. The reviewer works alone without further delegation. (If this agent is already the assigned reviewer, execute locally; if delegation is unavailable, review locally and state that limitation.)

4. **Trace real production paths.** Trace every suspected defect from an actual production entry point (HTTP/RPC handler, worker, consumer, cron job, or CLI command) through the repo's modules to persistence and external dependencies. Internal helper misuse unreachable from production is not a defect.

5. **Check behavior, data integrity, and boundaries:**
   - **Errors & contracts**: error propagation, nil outputs, typed business rejections vs system faults, client-facing error mapping, and serialization/wire compatibility.
   - **Concurrency & I/O**: context propagation, cancellation/deadlines, goroutine ownership, bounded concurrency, shared-state safety, and external failure handling.
   - **Transactions, queries & storage**: transaction boundaries, idempotency, sharding keys, `ON CONFLICT`/upsert targets vs real unique constraints, monotonic & collation-safe sort/cursor keys, and **multi-query filter symmetry** (cursor/lookup queries applying the same owner/tenant/visibility predicates as the main query).
   - **Store & lifecycle symmetry**: when a table or store changes ownership, retention, or exclusion rules, verify its paired write, read, delete, reconcile, and inspection paths stay consistent.
   - **Migrations & schema** *(when included in the delta)*: idempotency, index alignment with live `WHERE`/`ORDER BY` clauses, and non-transactional SQL effects (such as sequence updates outside rollback).
   - **Build & dependency hygiene** *(when files are added/moved or `go.mod` changes)*: verify production binaries do not link test packages (`testing`, test frameworks) or unused drivers (`go list -deps .`), and verify removed `replace` forks do not drop required patches.

6. **Apply GoFrame v2 checks** *(only where the changed path uses GoFrame)*: request parsing and routing, service registration, ORM/transaction context propagation, generated-file boundaries, and uncached metadata/catalog reflection (such as `db.Tables(ctx)`) on request hot paths.

7. **Run focused read-only verification:**
   - Use a temporary worktree if the checkout does not match the target endpoint; never switch the user's branch.
   - Run focused checks on affected packages (`go build`, `go vet`, targeted `go test`, `go list -deps .` when relevant) following repository test rules.
   - Clearly separate **verified locally** from **blocked by environment/sandbox** (external DB/cache, loopback sockets). If a read-only focused test fails solely because the host sandbox blocks local loopback test DB/cache sockets, retry that test command once with the host's unsandboxed execution option (when supported) before reporting it as blocked. Never treat skipped tests as proof of safety.
   - For **follow-up reviews**, report carry-over status (`Resolved` / `Still open`) for each prior finding before listing new findings.

8. **Coordinator verification.** Check every proposed finding against the fixed diff and Finding Standard, drop false positives, and report verification results. Treat confirmed P0/P1 findings as blockers.

## Finding Standard

Report a P0/P1/P2 finding only when all are true:
- Introduced by the delta, or the delta makes a previously safe path unsafe.
- Has an exact head `file:line`.
- Reachable from a real production path with a concrete trigger or reproduction.
- Not already proven safe by existing tests.

Do not report style preferences, theoretical nil risks, broad refactors, or pre-existing unrelated defects as findings.

## Merge Readiness

When asked whether a change or PR can merge (or in an explicit pre-merge review):
1. Check required host CI and branch policies (e.g., `gh pr checks`, `az repos pr policy list --id <pr>`).
2. Report policy status alongside findings. Mark **merge-ready** only when required policies pass and no P0/P1 findings remain; otherwise mark **not merge-ready** and name the failing or pending checks.

## Output

State the review mode, resolved endpoints/`merge-base`, and exact diff command first. On follow-up reviews, list carry-over status of prior findings next. For each P0/P1/P2 finding provide: priority, exact `file:line`, changed-hunk evidence, production path, trigger/reproduction, impact, focused fix direction, test gap, new vs regression, merge-blocking status, and benefit vs cost. If none meet the standard, state `No actionable findings` and list checked paths plus verification limitations. Optionally add a brief, non-blocking **Cleanup Notes** section only for concrete dead code or half-migrated compatibility cruft introduced by the delta.
