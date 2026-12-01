# Engineering Agent Skills

Reusable, host-neutral agent skills for reliable software delivery. The skills
work with compatible hosts such as Codex and Claude Code; each skill defines
its own triggering and runtime instructions. Supported host examples include
Codex, Claude Code, and Cursor.

## Catalog

| Skill / Agent | Purpose |
|---|---|
| [`azure-devops-boards-skill`](skills/azure-devops-boards-skill/) | Safely read and mutate Azure DevOps Boards work items through the locally authenticated Azure CLI. |
| [`azure-task-implement`](skills/azure-task-implement/) | Implement code from a provided specification or ticket scope. |
| [`build-artifact-cleanup`](skills/build-artifact-cleanup/) | Inventory and clean generated FlowCoach iOS and Go API build/test artifacts from one shared script. |
| [`go-gf-backend-review`](skills/go-gf-backend-review/) | Independently review Go and GoFrame backend changes against the actual production paths and project rules. |
| [`ios-swift-pr-review`](skills/ios-swift-pr-review/) | Review iOS Swift changes for runtime and contract regressions using project requirements. |
| `task-boards-ops` | Semantic role for a Boards-only helper. See [Boards child model selection and launch arguments](skills/azure-devops-boards-skill/SKILL.md#router-mode-delegate-every-operation-to-a-boards-child). Claude Code may optionally provide the [named agent](.claude/agents/task-boards-ops.md). |
| [`task-model-planner`](skills/task-model-planner/) | Recommend one source-backed, lowest-cost reliable execution candidate from a parent-provided work-item snapshot and linked specification authority. |
| [`azure-task-orchestrator`](skills/azure-task-orchestrator/) | Plan and deliver implementation-ready Azure Boards work items from a Story or an explicit item set with parent-owned flat implementation, two-axis review, repair, and closeout workers. |
| [`explaining-code-changes`](skills/explaining-code-changes/) | Explain a commit or commit range (single SHA, `a..b`, or any git-diff-style revision argument) — what changed, what each piece does, and why — for ordinary/junior developers. |
| [`testflight-what-to-test`](skills/testflight-what-to-test/) | Write short English TestFlight What to Test notes a tester can read on a phone. |

## Review Dependency

`azure-task-implement` preserves the local implementation workflow from Matt
Pocock's `$implement` Skill. It supports a standalone `reviewOwner=self` mode
that keeps the `$code-review` handoff and performs evidence-backed Boards
closeout after a clean review, and a parent-owned `reviewOwner=parent` mode used
by the Azure orchestrator. Both allow at most two dual-axis review rounds;
remaining findings stop for human direction. In the latter mode the
implementation worker does not spawn review children; the parent launches the
two review axes directly. The host must make `$code-review` available for
standalone mode;
the orchestrator's flat review workers use the bundled axis contract and do not
invoke the external coordinator.

The orchestrator also requires this repository's `$task-model-planner`,
`$azure-task-implement`, and `$azure-devops-boards-skill`. The parent
orchestrator invokes
dependencies by Skill name, stops when the host reports one unavailable, and
never requires users to supply installation paths or paste Skill bodies.

`$azure-devops-boards-skill` also requires a locally authenticated Azure CLI
with the Azure DevOps extension:

```bash
az extension add --name azure-devops
az login
```

See the [Azure Boards Skill guide](skills/azure-devops-boards-skill/README.md)
for connection variables and Azure CLI Python configuration.

## Install a Skill

Use the [`skills`](https://skills.sh/) CLI. List the Skills in this repository:

```bash
npx skills add dukepan2005/engineering-agent-skills --list --full-depth
```

Install one Skill globally for Claude Code:

```bash
npx skills add dukepan2005/engineering-agent-skills \
  --skill azure-devops-boards-skill --agent claude-code --global --full-depth
```

Install every Skill for every supported agent host:

```bash
npx skills add dukepan2005/engineering-agent-skills --all --global --full-depth
```

Omit `--global` to install into the current project instead. Omit the explicit
`--agent` option to let the CLI detect the active host. Use `npx skills update
--global` later to update installed global Skills.

## Use the Skills

### Azure Boards

Invoke `$azure-devops-boards-skill` when reading or changing Azure Boards work
items. The Skill validates every mutation before it applies it; see its
[dedicated guide](skills/azure-devops-boards-skill/README.md) for prerequisites
and command examples. The helper also supports `update --tags` to merge tags
while preserving the work item's existing tags.

### Azure Task delivery

The orchestrator handles the full lifecycle of implementation-ready Azure
Boards work items. It accepts either a Story, whose direct New Task and Bug child items
it plans and delivers in dependency order, or an explicit item set, including a
single Task or Bug. It delegates Azure Boards mechanical operations (preflight,
closeout) to a cheap child in the semantic `task-boards-ops` role and code
implementation to a candidate-selected agent:

```text
$azure-task-orchestrator AB#168
```

It first reads one planning snapshot through a direct `task-boards-ops` child,
then combines that Boards snapshot with any linked specification documents from
the accepted planning authority to prepare the execution-candidate plan. For each
work item the parent controls a flat sequence:
1. **Preflight** (Boards helper) — reads the current Azure Boards
   item and returns a structured scope snapshot.
2. **Implement** (planner-specified model) — runs `$azure-task-implement` in
   `reviewOwner=parent` mode for code, tests, and one task commit.
3. **Review** (two workers using the confirmed review profile) — runs the
   Standards and Spec axes in parallel without allowing either worker to spawn
   children. Review selection is independent of implementation; cost depends
   on the review profile's model and reasoning effort.
4. **Repair and review** — if round one finds issues, creates a separate repair
   commit and reviews the full task delta once more. Two dual-axis rounds
   maximum; remaining findings stop the run for human direction. A clean first
   or second round proceeds to closeout.
5. **Closeout** (cheap model, low reasoning) — checks evidence-backed native
   Acceptance Criteria, preserves Description, posts the completion comment,
   and closes the work item with optimistic revision checking.

Use `$azure-task-implement` whenever a specification or ticket scope is already
available and only local implementation work is required. In the flat Azure
delivery flow, the orchestrator supplies that scope and explicitly selects
`reviewOwner=parent`.

#### Dependencies

These wrappers do not bundle or install their review dependency.

- `$azure-task-implement` requires `$code-review` from the same host Skill
  catalog for standalone `reviewOwner=self` use. The orchestrator's flat
  review workers use their bundled axis contract. It does not require
  `$implement`.
- `$azure-task-orchestrator` requires `$task-model-planner`,
  `$azure-task-implement`, and `$azure-devops-boards-skill`.

The orchestrator checks its direct dependencies before reading or changing a
work item and stops when one is unavailable.

### Task model planning

Invoke the Skill with an authoritative parent-provided snapshot when a separate
planning pass is needed. The snapshot must include linked specification
documents when the work-item references require them:

```text
$task-model-planner <parent-provided-snapshot>
```

It returns one cost-aware execution-candidate ID per work item, plus evidence,
confidence, and escalation triggers. Built-in IDs resolve through the
planner's bundled registry; caller-supplied candidates are validated for the
current host and remain scoped to that invocation.

### Recommended delivery flow

Use the orchestrator for full lifecycle delivery; it obtains the Boards
snapshot before invoking the planner:

```text
$azure-task-orchestrator <Story-or-explicit-work-item-set>
```

Users may naturally ask the orchestrator to consider an extra model and
reasoning strength for the current host, for example: “Also consider another
model this platform can dispatch at high reasoning effort; verify it first and
let the plan decide whether it fits.” No structured parameter block is
required. Without that request, only built-in profiles are considered. The
orchestrator resolves each built-in profile ID through `$task-model-planner`'s
canonical registry and each additional candidate ID through the validated
invocation input, then runs the flat parent-controlled sequence per work item:
preflight, implementation, two-axis review, repair/review, and closeout. It
validates and displays the planner's ordered report, waits for explicit user
confirmation before dispatching, and stops the sequence on the first
unsuccessful stage. It never substitutes the parent model or runs work items in
parallel.

`$azure-task-implement` supplies its own implementation workflow. Standalone
use keeps its self-owned review mode; orchestrated use explicitly selects
`reviewOwner=parent`, leaving review dispatch to the parent. The semantic
`task-boards-ops` role isolates Boards mechanics; review workers are read-only,
and the planning Skill never edits code or Git state itself.

## Development

- Keep reusable agent instructions in `SKILL.md` or supporting references
  linked from it; keep human-facing catalog and installation guidance here.
- Run the applicable skill validation before committing.
- Run `python3 -m unittest discover -s skills/azure-devops-boards-skill/tests`
  after changes to the Azure Boards helper.
- Never commit credentials, local Azure configuration, generated caches, or
  agent-host configuration.

## License

No license has been selected yet. Add one before accepting external
contributions or publishing reusable code under an open-source license.
