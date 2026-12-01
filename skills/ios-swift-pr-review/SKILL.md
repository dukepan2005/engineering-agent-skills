---
name: ios-swift-pr-review
description: Read-only, evidence-backed review of iOS Swift changes for reachable runtime and contract regressions. Use when asked to review an iOS Swift/SwiftUI pull request, commit, commit range, branch comparison, staged changes, or working-tree changes.
---

# iOS Swift PR Review

Review the selected change delta, not an isolated method. Report only regressions the delta introduces, or paths it makes unsafe, that a real app, background, or testable integration path can reach. Scale depth to the delta's risk; no fixed quota of hypotheses, agents, screenshots or test suites applies. Produce a human review, not review JSON or provider comments.

## Authority and Workspace Safety

- Read-only: preserve pre-existing changes; do not edit tracked files, reset, switch branches, stage, commit, push, regenerate dependencies or hand-edit generated artifacts.
- Resolve the target repository from the request, PR metadata and checkout remotes; ask only when it remains ambiguous. This skill's installation path never identifies the target.
- Read the target repository's root `AGENTS.md`, applicable parent/control-repository instructions and scoped `AGENTS.md` for changed paths, then follow their links to architecture, conventions, requirements and verification docs as relevant. Repository rules override this skill and any companion skill.
- Discover workspace/project, schemes, deployment target, Swift language mode, dependency manager, lockfiles, generated-source ownership and protocol source from repository instructions and build configuration rather than assuming names, paths, locales, frameworks or layout. When `AGENTS.md` is absent or silent, use checked-in docs/config and state consequential assumptions.

## Workflow

1. **Resolve scope.** Record checkout, branch, `HEAD`, worktree status and relevant submodule state, then resolve exactly one input mode:
   - **PR**: resolve its actual base, head and merge-base; review `merge-base...head`. Never assume the default branch is the base.
   - **Commit `C`**: review `C^1...C`; for a merge commit, state that the first parent was used unless the user supplies another.
   - **Range `A..B`**: require `A` to be an ancestor of `B`; review `A...B` and list commits with `A..B`. If not ancestral, stop and ask for an explicit base or permission to use their merge-base.
   - **Branch comparison (`base -> target`)** or **since `F`** (target = `HEAD`): compute and report the merge-base, then review `merge-base...target`.
   - **Staged**: inspect only `git diff --cached` with `HEAD` as baseline; exclude unstaged and untracked files.
   - **Unstaged**: inspect `git diff`; report staged and untracked files as excluded unless the user expands scope.
   - **Uncommitted / working tree**: inspect `git diff --cached`, `git diff`, and every untracked file from `git status --short`, recording each scope separately (`git diff HEAD` alone omits untracked files).

   If refs or mode are ambiguous, or the user supplies both a range and working-tree changes without saying whether they combine, stop and ask. Record base, head, merge-base, commit list and exact diff command.
2. **Derive requirements and risks.** Read the PR description or commit messages and the owning task/specification. Derive required behavior independently of the author's explanation and tests, distinguishing authoritative acceptance criteria from the author's acceptance report. Attribute findings to changed hunks, separate pre-existing context, and state the leading risks briefly (see Risk-Directed Review).
3. **Trace from real entry points.** Follow each suspected defect from app launch, `App`/`Scene` or scene/app delegate, the repository's root router, a UIKit action or delegate/data source, a SwiftUI action, gesture, `.task`, `.onAppear`, `.onChange` or `.onReceive`, `scenePhase` or `onOpenURL`, notification, stream, timer, network completion, background task or persisted-state restore. A direct call to an internal helper is not production-path evidence.
4. **Check changed behavior at its boundaries**, Swift semantics included:
   - UI ownership, presentation/dismissal, navigation, accessibility, and `@MainActor`/main-queue correctness at UI boundaries, plus the matching UI Technology Checks subsection;
   - Swift concurrency, deterministic `Task`/timer/stream cancellation, stale-result suppression, Combine/Rx subscription lifetime, capture semantics, retain cycles, lifecycle ownership and value/reference mutation safety;
   - data-race safety per the target's Swift language mode: in Swift 6 mode, scrutinize escape hatches the delta adds (`@unchecked Sendable`, `nonisolated(unsafe)`, `@preconcurrency`, `MainActor.assumeIsolated`, `Task.detached`); in Swift 5 mode, the compiler does not enforce isolation, so trace shared mutable state by hand;
   - request construction, response/outcome decoding, typed business rejection versus system/transport failure, error propagation, request IDs, retries and user-facing error presentation;
   - generated-source/import boundaries, source protocol revisions, wire compatibility and lockfile discipline per the repository;
   - localization through the repository's lookup/formatting mechanism across supported locales, privacy disclosures, availability against the deployment target, and state reconciliation after backgrounding, relaunch or concurrent actions;
   - focused XCTest/Swift Testing coverage for consequential changed branches and races.
5. **Verify proportionately** (see Proportionate Verification), resolving material uncertainties before widening test scope.
6. **Report** per Output. The review is complete when every changed behavior/file group is either inspected or disclosed as a coverage gap, and every material hypothesis is confirmed, ruled out or unresolved with its evidence or gap.

## Risk-Directed Review and Counterexamples

- Prioritize by user impact and likelihood, especially changed ownership, persistence, authentication, concurrency and module boundaries.
- For consequential changed behavior, derive a concrete counterexample from the required invariant before relying on the author's tests: real entry point, triggering input/event order and observable failure. Try to disprove it through guards, callers, base behavior and assertions. A passing test rules out only the trigger/interleaving it exercises; fixtures may repeat the implementation's mistaken assumption.
- Trace sequences across owners, not only functions: e.g. failure → back → reopen → edit → retry, or cancellation/account change while a response is suspended. Choose sequences the changed code suggests, including navigation, busy state, local input, persisted state and delayed callbacks where they interact.
- When evidence leaves a consequential trigger unresolved, run the smallest discriminating check: a targeted existing test, controlled delay/failure injection or temporary reproduction through the actual caller (a private-helper test alone does not establish reachability). Keep experiments in scratch copies or supported overlays outside the reviewed checkout. If a check is infeasible, keep the hypothesis unresolved and state the limit.
- When client behavior depends on server semantics, inspect the source contract and available owning server implementation at a recorded revision, verifying only the assumptions the delta uses (version advancement, retry effects, partial success, resource identity). Matching generated files prove schema consistency, not matching behavior; distinguish source inspection, fixture tests and real cross-end evidence.
- For nontrivial deltas, keep a compact ledger as evidence is read: inspected behavior/file groups and material hypotheses with status. Record truncated or unread relevant ranges immediately, then fetch them or disclose the gap; a file inventory is not proof of inspection. Generated files may be covered through authoritative sources and generation checks; name that method.
- On a re-review, re-resolve the range, report each prior finding as `Resolved` or `Still open` before new findings, and revisit unresolved or weakly supported hypotheses. Reuse still-valid checks from the same revision with attribution; an earlier "no findings" is not evidence against a new hypothesis.

## UI Technology Checks

Apply each subsection only when the delta changes that technology's behavior; a mixed delta uses both. These prompts use the same Finding Standard and add no mandatory test matrix or migration.

### UIKit changes

- **Lifecycle and containment:** view-controller containment, appearance callbacks, delegate/data-source retention and teardown of observers, timers and work started by the controller.
- **Interface resources:** existing XIB/Storyboard outlets, actions and identifiers stay connected when views or classes change.

### SwiftUI changes

- **Ownership:** a view-created `ObservableObject` held by `@ObservedObject` instead of `@StateObject` loses state on parent re-render; `@State` holding an `@Observable` object still re-runs its initializer expression on every view `init` (repeating side effects inside `init`); a missing `@EnvironmentObject` or non-optional `@Environment(T.self)` on any reachable path crashes at runtime; `@State` seeded from parent input ignores later changes unless one-time seeding is intended.
- **State and identity:** trace owned versus injected state and view/list identity across insertion, reordering or account changes. Look for stale input, unintended resets or state attached to the wrong item.
- **Update threading:** UI-observed state mutations (`ObservableObject`/`@Published` and `@Observable` properties) must happen on the main actor.
- **Observation tracking and migration** *(when using or migrating to `@Observable`)*: check that UI-read state is not hidden behind `@ObservationIgnored` or untracked storage, and that migrating off `ObservableObject` does not break `$property`/Combine `sink` subscriptions, `objectWillChange` hooks, or nested-object update propagation.
- **Re-run work:** side effects, requests or expensive computation in `body` or a view `init` repeat on every render.
- **Async lifecycle:** trace `.task`, `.task(id:)` and appearance-driven work through re-entry, changed inputs and cancellation; check duplicate effects and late results overwriting newer state.
- **Navigation and presentation:** reconcile paths, selection and presentation bindings through back, dismissal, reopen and supported restoration; check stale destinations, lost edits, competing `.sheet`/`.alert` modifiers on one view and stale `.sheet(item:)` items.
- **Localization:** `Text` localizes `LocalizedStringKey` literals, not `String` variables; check new user-facing strings reach the repository's localization path.
- **UIKit integration:** follow representable creation/update/teardown, Coordinator and hosting ownership, and both directions of state propagation; check missing updates, lingering work or feedback loops.

## Conditional Companion Checks

- Use an available UIKit or SwiftUI companion skill when it adds relevant implementation guidance or repository instructions require it, applied only to its UI technology.
- Use an iOS Simulator debugger skill only when runtime reproduction, UI inspection or logs are needed to settle a hypothesis.
- Use protocol or backend review guidance only when the delta changes source protocol definitions, generated artifacts or a cross-repository contract.
- Use a design/spec reviewer only when a PRD, RFC, acceptance criteria or product decision materially governs the change.

## Proportionate Verification

- Build and test the reviewed head. When the checkout differs from it, use a temporary `git worktree` outside the checkout instead of switching the user's branch, or state that verification was static only.
- Start with `git diff --check` and applicable repository static checks. For localized copy, check resource syntax, supported-locale coverage, placeholders and fallbacks.
- Before builds/tests, inspect dependency inputs and lockfiles, then use the repository's documented build entrypoint, workspace/project, caches, signing and package-resolution settings with locked versions and an available compatible destination. Record actual signing, Keychain or software-keyboard prerequisites; preserve unrelated simulator settings and data.
- Prefer affected XCTest/Swift Testing methods first, then related recovery/boundary tests. Expand to classes or suites only for a concrete shared impact, failure or coverage gap, and say why; a class may be the smallest useful selection when its tests are tightly coupled or finer selection is unavailable. Stop when the selected risk is resolved unless repository requirements demand more.
- For material layout, typography, navigation or input-presentation changes, visually inspect a small representative set of affected screens/states against the governing design or expected behavior, choosing long text, text scaling, keyboard or failure states where the delta creates risk; no device/locale matrix is required. Reuse suitable screenshots from the reviewed revision. Capture from a real entry point in the Simulator; SwiftUI previews, generated attachments and geometry assertions alone are not visual review; if inspection is unavailable, report the visual gap.

## Finding Standard

Report a finding only when all hold:

- It is in the delta, or the delta makes a previously safe path unsafe.
- It has a precise head `file:line`.
- A real runtime or data path reaches it with a concrete trigger or reproduction.
- Existing tests do not already prove the behavior safe.

Priorities:

- **P0**: crash, data loss/corruption, security/privacy or account-isolation breach, or purchase/billing error on a common path. Blocks merge.
- **P1**: user-visible functional regression or broken repository/wire contract on a real path. Blocks merge.
- **P2**: regression confined to an edge case, recoverable state or degraded experience. Non-blocking.

Outside the standard: style preferences, broad refactors, optional modernization, theoretical retain cycles, generic force-unwrap concerns, pre-existing defects, and architecture questioned merely because the app uses UIKit, SwiftUI, Combine, RxSwift, XIBs, CocoaPods, `ObservableObject` rather than Observation, or existing navigation conventions. Architecture qualifies only through a reachable regression or a violated repository contract.

## Output

Lead with the input mode, resolved range and exact diff command; on a re-review, follow with prior-finding carry-over status. For each finding give priority, head `file:line`, changed-hunk evidence, reachable path, trigger, impact, focused fix and test gap. If none qualify, say `No actionable findings` with coverage and limitations; this does not resolve outstanding hypotheses.

List material hypotheses as confirmed, ruled out or unresolved with evidence or gaps; a short inline ledger is enough. State single-agent versus independent review. Report exact verification commands and results, separating static reasoning, controlled tests, visual inspection and real integration, and separating newly executed checks from results reused at recorded revisions. Include failures, skips, exclusions and unexecuted checks; compilation, fixture success and test totals do not establish unexercised behavior.
