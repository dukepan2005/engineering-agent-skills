import unittest
from pathlib import Path
import re
import subprocess


REPO_ROOT = Path(__file__).resolve().parents[3]


class SkillDependencyContractTests(unittest.TestCase):
    def read_skill(self, name: str) -> str:
        return (REPO_ROOT / "skills" / name / "SKILL.md").read_text()

    def test_recovery_contract_is_shared_by_planner_implementer_and_orchestrator(self) -> None:
        orchestrator = self.read_skill("azure-task-orchestrator")
        implementer = self.read_skill("azure-task-implement")
        planner = self.read_skill("task-model-planner")
        for text in (implementer, planner):
            self.assertIn("#autonomous-recovery-and-diagnostic-escalation", text)
        for field in ("diagnosticCandidate", "recoveryHistory"):
            self.assertIn(field, orchestrator)
        for field in ("recovery", "disposition", "diagnostics", "noProgressMinutes", "rejectedFixes"):
            self.assertIn(f'"{field}"', implementer)
        self.assertIn("diagnosticCandidate", planner)
        self.assertIn("three recovery dispatches", orchestrator)
        self.assertIn("third-party diagnostic", orchestrator)
        self.assertNotIn("outcome, stop immediately", orchestrator)

    def test_diagnostic_routes_match_registry_and_template(self) -> None:
        registry = (REPO_ROOT / "skills/task-model-planner/references/execution-profiles.md").read_text()
        routes = dict(re.findall(r"^\| `([^`]+)` \| `([^`]+)` \|$", registry.split("## Diagnostic escalation", 1)[1], re.MULTILINE))
        script = (REPO_ROOT / "skills/azure-task-orchestrator/references/claude-code-delivery-loop.js").read_text()
        mapping = script.split("const DIAGNOSTIC_UPGRADES = {", 1)[1].split("}", 1)[0]
        actual = dict(re.findall(r"'([^']+)': '([^']+)'", mapping))
        expected = {source: target for source, target in routes.items() if source.startswith(("sonnet-", "opus-"))}
        self.assertEqual(actual, expected)
        self.assertEqual(routes["sol-high"], "sol-max")
        self.assertEqual(routes["terra-high"], "terra-max")
        self.assertIn("diagnostics.noProgressMinutes >= 20", script)
        self.assertIn("diagnostics.rejectedFixes >= 2", script)
        self.assertIn("attempt > 3", script)

    def test_orchestrator_uses_skill_names_without_source_provenance(self) -> None:
        text = self.read_skill("azure-task-orchestrator")

        self.assertRegex(
            text,
            re.compile(
                r"\*\*REQUIRED SKILLS:\*\* Use `\$task-model-planner`,\s+"
                r"`\$azure-task-implement`, and\s+`\$azure-devops-boards-skill`\."
            ),
        )
        self.assertIn("Use `$task-model-planner`", text)
        self.assertIn("Use `$azure-task-implement`", text)
        self.assertIn("Use `$azure-devops-boards-skill`", text)

        for forbidden in (
            "Slash command:",
            "Context:",
            "Path:",
            "supplied Skill",
            "Skill source",
            "<skill-dir>",
            "resolved absolute path",
        ):
            self.assertNotIn(forbidden, text)

    def test_planner_consumes_parent_snapshot_without_boards_dispatch(self) -> None:
        text = self.read_skill("task-model-planner")

        self.assertIn("authoritative tracker snapshot from the parent", text)
        self.assertIn("Do not read Azure Boards", text)
        self.assertNotIn("Use `$azure-devops-boards-skill`", text)
        self.assertNotIn("task-boards-ops", text)
        self.assertNotIn("spawn a child", text.lower())
        self.assertNotIn("<skill-dir>", text)
        self.assertNotIn("absolute path", text)

    def test_orchestrator_reads_planning_snapshot_before_planner(self) -> None:
        text = self.read_skill("azure-task-orchestrator")

        self.assertIn("Planning Snapshot — spawn task-boards-ops", text)
        self.assertIn("planning-snapshot --organization <organization> --project <project>\n--story <story-id>", text)
        self.assertIn("planning-snapshot --organization <organization> --project <project> --id <id>\n--id <id>", text)
        self.assertIn("direct New Task and Bug children", text)
        self.assertRegex(text, re.compile(r"Do not read a\s+non-New child"))
        self.assertRegex(
            text,
            re.compile(
                r"In the parent agent's current context, invoke `\$task-model-planner` with the\s+"
                r"validated composite snapshot file"
            ),
        )
        self.assertIn("linked specification documents", text)
        self.assertIn("`linkedSpecifications` collection", text)
        self.assertIn("`{reference, material, content}` decision", text)
        self.assertIn("Accept both Task and Bug targets", text)
        self.assertIn("planner's report as guidance, not tracker authority", text)

    def test_orchestrator_uses_verified_file_handoff_for_large_snapshots(self) -> None:
        text = self.read_skill("azure-task-orchestrator")

        self.assertIn("run-scoped temporary directory", text)
        self.assertIn('> "<tmpsnapshot>"', text)
        self.assertIn("do not return the snapshot JSON", text)
        self.assertIn('`jq -e . "<tmpsnapshot>"`', text)
        self.assertIn("SHA-256", text)
        self.assertIn("compact JSON manifest", text)
        self.assertIn("byte count and SHA-256 match the manifest", text)
        self.assertIn("`<tmpcomposite>`", text)
        self.assertIn("inline an oversized snapshot", text)
        self.assertIn("must delete it after planning succeeds or stops", text)

    def test_planner_accepts_parent_validated_snapshot_file(self) -> None:
        text = self.read_skill("task-model-planner")

        self.assertIn("parent-validated JSON file", text)
        self.assertIn("verified byte count", text)
        self.assertIn("mismatched file as `Input not ready`", text)
        self.assertIn("not permission to read Azure Boards", text)

    def test_planner_requires_type_specific_fields_when_description_is_absent(self) -> None:
        text = self.read_skill("task-model-planner")

        self.assertIn("all fields", text)
        self.assertIn("type-specific field data", text)
        self.assertIn("full Markdown", text)
        self.assertIn("`content`", text)
        self.assertIn("return `Input not ready`", text)

    def test_planner_requires_current_model_docs_and_benchmark_evidence(self) -> None:
        text = self.read_skill("task-model-planner")

        self.assertIn("## Verify Model and Evaluation Evidence", text)
        self.assertIn("**Official model documentation.**", text)
        self.assertIn("**Benchmark reports.**", text)
        self.assertIn("latest relevant report", text)
        self.assertIn("original report or benchmark maintainer's results", text)
        self.assertIn("exact model version, reasoning effort, and agent/harness", text)
        self.assertIn("do not make an exact-model or cross-model performance claim", text)
        self.assertIn("compare effort levels", text)
        self.assertIn("performance benefit is unverified", text)
        self.assertIn("## Model and evaluation evidence", text)

    def test_orchestrator_accepts_optional_current_host_candidates(self) -> None:
        text = self.read_skill("azure-task-orchestrator")

        self.assertIn("Users may naturally ask to consider another model", text)
        self.assertIn("No structured parameter block is required", text)
        self.assertIn("If the user does not ask for extra choices, use the built-in profiles only", text)
        self.assertIn("Represent any requested choices internally as an optional\n`additional_candidates` list", text)
        self.assertIn("Candidates apply to the current host, so do not\nask the user to specify a host", text)
        self.assertIn("never modify the canonical\nprofile registry", text)
        self.assertIn("Assign each remaining accepted candidate a stable, invocation-local ID such\n   as `additional-1`", text)
        self.assertIn("additional candidate has no fallback", text)
        self.assertIn("additional-*` candidate IDs", text)
        self.assertIn("`plannedCandidate`", text)
        self.assertIn("`additionalCandidates`", text)

    def test_planner_only_selects_parent_validated_dynamic_candidates(self) -> None:
        text = self.read_skill("task-model-planner")

        self.assertIn("parent may optionally provide an\n`additional_candidates` list", text)
        self.assertRegex(text, r"parent[-\s]+assigned invocation-local `candidate_id`")
        self.assertIn("parent must verify that the\npair is spawnable on the current host", text)
        self.assertIn("only from the candidate pool for the active host", text)
        self.assertIn("Output only the\nselected candidate ID", text)
        self.assertIn("Execution candidate ID", text)
        self.assertIn("profile-id or additional-id", text)

    def test_implementation_preserves_standalone_and_parent_review_modes(self) -> None:
        text = self.read_skill("azure-task-implement")

        self.assertIn("Implement the work described by the provided scope in the current workspace", text)
        self.assertIn("Use `$tdd` where possible, at pre-agreed seams.", text)
        self.assertIn("Run typechecking regularly,", text)
        self.assertIn("single test files regularly,", text)
        self.assertIn("`reviewOwner=self` (the backward-compatible default)", text)
        self.assertIn("`reviewOwner=parent`", text)
        self.assertRegex(text, r"do not invoke `\$code-review`, spawn review\s+agents")
        self.assertIn('"outcome": "ready_for_review"', text)
        self.assertIn('`{"outcome":"completed", ...}`', text)
        self.assertIn("review_action_required", text)
        self.assertIn("at most three dual-axis rounds", text)
        self.assertIn("If round 3 still reports findings", text)
        self.assertIn("`implement-preflight` once with the explicit connection", text)
        self.assertIn("retain its `rev`\nfor closeout", text)
        self.assertRegex(text, r"run review round 2 against the same `reviewBase\.\.\.HEAD`\s+delta")
        self.assertIn("create one separate repair\ncommit on top of the implementation commit", text)
        self.assertIn("new commit's parent is that same commit", text)
        self.assertRegex(text, r"the repair commit as `commit` and\s+the original `reviewBase`")
        self.assertNotIn("amend", text)
        self.assertIn("close the work item through\n`$azure-devops-boards-skill`", text)
        self.assertRegex(text, r"Do not close the work item in\s+this mode")
        self.assertNotIn("working-tree review mode", text)
        self.assertNotIn("skills/azure-task-implement/references", text)

    def test_orchestrator_owns_flat_review_dispatch(self) -> None:
        text = self.read_skill("azure-task-orchestrator")

        self.assertRegex(text, r"parent\s+orchestrator owns the delivery control plane")
        self.assertIn("No implementation or review worker may spawn another worker", text)
        self.assertIn("two parallel read-only children", text)
        self.assertIn("reviewOwner=parent", text)
        self.assertIn("Review and repair — parent owns flat review dispatch", text)
        self.assertIn("references/flat-review-worker.md", text)
        self.assertIn("Promise.all", text)
        self.assertNotIn("Let `$azure-task-implement` own that work item's implementation,\nverification, review, and commit.", text)

    def test_flat_review_worker_contract_is_no_spawn_and_axis_scoped(self) -> None:
        text = (
            REPO_ROOT
            / "skills"
            / "azure-task-orchestrator"
            / "references"
            / "flat-review-worker.md"
        ).read_text()

        self.assertIn("parent starts exactly two read-only workers in", text)
        self.assertIn("do not start children", text)
        self.assertIn("reviewAxis", text)
        self.assertIn("reviewBase", text)
        self.assertIn("expectedParent", text)
        self.assertIn("`git rev-parse HEAD^` equals `expectedParent`", text)
        self.assertIn('"parent": "<sha>"', text)
        self.assertIn("no_spec_available", text)
        self.assertIn("Return JSON only", text)
        self.assertNotIn("working-tree review mode", text)
        self.assertNotIn("skills/azure-task-implement/references", text)

    def test_closeout_rewrites_evidence_backed_checklists_and_posts_comment(self) -> None:
        text = self.read_skill("azure-task-orchestrator")

        self.assertIn("Read Acceptance Criteria from", text)
        self.assertIn("`Microsoft.VSTS.Common.AcceptanceCriteria`", text)
        self.assertIn("Acceptance Criteria and Description", text)
        self.assertIn("current-code evidence", text)
        self.assertIn("explicit current-code implementation evidence", text)
        self.assertIn("--acceptance-criteria-file <tmpacceptancecriteria>", text)
        self.assertIn("Preserve Description unchanged", text)
        self.assertRegex(text, r"--comment-file\s+<tmpcomment>")
        self.assertNotIn("never pass `--check-ac` or `--description-file`", text)

    def test_boards_role_is_semantic_across_hosts(self) -> None:
        text = self.read_skill("azure-devops-boards-skill")

        self.assertIn("semantic `task-boards-ops` role", text)
        self.assertRegex(
            text,
            r"Use Luna with `reasoning_effort=high`[\s\S]+?"
            r"If that pair is unavailable, use `gpt-6\.1-terra` with\s+"
            r"`reasoning_effort=medium`",
        )
        self.assertIn("explicitly pass both `model` and `reasoning_effort`", text)
        self.assertIn('`fork_turns="none"`', text)
        self.assertIn("On Cursor", text)
        self.assertIn("use `composer2.5`", text)
        self.assertIn("reasoning-effort setting", text)
        self.assertNotRegex(text, r"`model=[^`]+`")

        orchestrator = self.read_skill("azure-task-orchestrator")
        self.assertIn(
            "Follow `$azure-devops-boards-skill` Router mode for model selection",
            orchestrator,
        )

    def test_readme_points_to_boards_child_model_selection(self) -> None:
        text = (REPO_ROOT / "README.md").read_text()

        self.assertIn(
            "skills/azure-devops-boards-skill/SKILL.md"
            "#router-mode-delegate-every-operation-to-a-boards-child",
            text,
        )

    def test_readme_documents_optional_run_scoped_candidates(self) -> None:
        text = (REPO_ROOT / "README.md").read_text()

        self.assertIn("caller-supplied candidates", text)
        self.assertIn("Users may naturally ask the orchestrator", text)
        self.assertIn("No structured parameter block is\nrequired", text)
        self.assertIn("remain scoped to that invocation", text)

    def test_orchestrator_spawns_claude_code_children_through_workflow(self) -> None:
        text = self.read_skill("azure-task-orchestrator")

        self.assertRegex(
            text,
            r"the bare `Agent` tool cannot set reasoning\s+effort\s+explicitly",
        )
        self.assertIn("agent(prompt, {model: 'haiku', effort: 'low'})", text)
        self.assertRegex(text, r"agent\(prompt, \{model, effort, label\}\)")
        self.assertRegex(text, r"Claude Code has no pre-start\s+capacity error signal")

        # The planning loop still stays in the conversation; only the
        # post-confirmation flat delivery loop runs inside one Workflow.
        self.assertIn("no pause point for user input", text)
        self.assertIn(
            "this entire post-confirmation loop runs as one `Workflow`",
            text,
        )
        self.assertNotIn(
            "run the entire delivery sequence — planning snapshot,\n"
            "preflight, implement, closeout — as one `Workflow` script",
            text,
        )

    def test_boards_skill_routes_claude_code_child_through_workflow(self) -> None:
        text = self.read_skill("azure-devops-boards-skill")

        self.assertIn("agent(prompt, {model: 'haiku', effort: 'low'})", text)
        self.assertIn("inside a `Workflow` script", text)

    def test_execution_profile_registry_has_per_host_tables(self) -> None:
        text = (
            REPO_ROOT
            / "skills"
            / "task-model-planner"
            / "references"
            / "execution-profiles.md"
        ).read_text()

        self.assertIn("## Codex / ChatGPT", text)
        self.assertIn("## Claude Code", text)
        self.assertIn("## Cursor", text)
        codex = text.split("## Codex / ChatGPT", 1)[1].split("## Claude Code", 1)[0]
        self.assertEqual(
            [
                ("sol-medium", "gpt-6.1-sol", "medium", "—"),
                ("sol-high", "gpt-6.1-sol", "high", "`sol-medium`"),
                ("sol-xhigh", "gpt-6.1-sol", "xhigh", "`sol-high`"),
                ("sol-max", "gpt-6.1-sol", "max", "—"),
                ("terra-high", "gpt-6.1-terra", "high", "—"),
                ("terra-xhigh", "gpt-6.1-terra", "xhigh", "—"),
                ("terra-max", "gpt-6.1-terra", "max", "—"),
            ],
            re.findall(
                r"^\| `([^`]+)` \| `([^`]+)` \| `([^`]+)` \| (—|`[^`]+`) \|$",
                codex,
                re.MULTILINE,
            ),
        )
        self.assertIn("only built-in Codex/ChatGPT execution candidates", codex)
        review = text.split("For Codex/ChatGPT, the complete review pool is:", 1)[1].split("These exact pairs", 1)[0]
        for effort in ("xhigh", "max"):
            self.assertIn(f"| `sol-{effort}` | `gpt-6.1-sol` | `{effort}` |", review)
        for effort in ("high", "xhigh", "max"):
            self.assertIn(f"| `terra-{effort}` | `gpt-6.1-terra` | `{effort}` |", review)
        planner = self.read_skill("task-model-planner")
        self.assertIn("`terra-high`, `terra-xhigh`, and `terra-max`", planner)
        self.assertNotIn("the only built-in `max` profile for Codex/ChatGPT", planner)
        self.assertNotIn("does not include a Sol `max` candidate", planner)
        claude = text.split("## Claude Code", 1)[1].split("## Cursor", 1)[0]
        self.assertIn("| `sonnet-medium` | `sonnet` | `medium` |", claude)
        self.assertIn("| `sonnet-high` | `sonnet` | `high` |", claude)
        self.assertIn("| `sonnet-xhigh` | `sonnet` | `xhigh` |", claude)
        self.assertIn("| `opus-medium` | `opus` | `medium` |", claude)
        self.assertIn("| `opus-high` | `opus` | `high` |", claude)
        self.assertIn("| `opus-max` | `opus` | `max` |", claude)
        self.assertIn("| `opus-xhigh` | `opus` | `xhigh` |", claude)
        self.assertNotIn("post-fix recovery", claude)
        self.assertNotRegex(claude, r"`(?:sol|terra)-")

        cursor = text.split("## Cursor", 1)[1].split("## Planning", 1)[0]
        self.assertIn("| `composer2.5` | `composer2.5` | — |", cursor)
        self.assertEqual(
            [
                ("composer2.5", "composer2.5", "—"),
                ("grok4.6-high", "grok4.6", "`high`"),
                ("grok4.6-xhigh", "grok4.6", "`xhigh`"),
                ("grok4.7-high", "grok4.7", "`high`"),
                ("grok4.7-xhigh", "grok4.7", "`xhigh`"),
            ],
            re.findall(
                r"^\| `([^`]+)` \| `([^`]+)` \| (`[^`]+`|—) \|$",
                cursor,
                re.MULTILINE,
            ),
        )
        self.assertNotIn("opus", cursor.lower())
        self.assertIn("no pre-start capacity error signal", text)

    def test_confirm_plan_and_report_distinguish_fallback_by_host(self) -> None:
        text = self.read_skill("azure-task-orchestrator")

        # Confirm fallback data is shown for built-in profiles, not invented
        # for additional candidates.
        self.assertIn(
            "pre-start capacity fallback profile if one exists; for an additional candidate,\n"
            "show that no fallback is defined.",
            text,
        )
        self.assertIn("(Codex/ChatGPT only)", text)

        # Report section must also clarify fallback is Codex-only.
        self.assertRegex(
            text,
            r"any\s+pre-start capacity fallback error \(Codex/ChatGPT only\)",
        )

    def test_claude_code_delivery_loop_script_exists_and_is_valid(self) -> None:
        script_path = REPO_ROOT / "skills" / "azure-task-orchestrator" / "references" / "claude-code-delivery-loop.js"
        self.assertTrue(
            script_path.exists(),
            f"Workflow script template not found at {script_path}",
        )

        script_text = script_path.read_text()

        # Verify meta block structure
        self.assertIn("export const meta = {", script_text)
        self.assertIn("'azure-task-orchestrator-delivery'", script_text)
        self.assertIn("phases:", script_text)

        # Verify PROFILES registry matches execution-profiles.md
        self.assertIn("const PROFILES = {", script_text)
        self.assertIn("'sonnet-medium': { model: 'sonnet', effort: 'medium' }", script_text)
        self.assertIn("'sonnet-high': { model: 'sonnet', effort: 'high' }", script_text)
        self.assertIn("'sonnet-xhigh': { model: 'sonnet', effort: 'xhigh' }", script_text)
        self.assertIn("'opus-medium': { model: 'opus', effort: 'medium' }", script_text)
        self.assertIn("'opus-high': { model: 'opus', effort: 'high' }", script_text)
        self.assertIn("'opus-max': { model: 'opus', effort: 'max' }", script_text)
        self.assertIn("'opus-xhigh': { model: 'opus', effort: 'xhigh' }", script_text)

        # Verify core agent() calls for the flat stages.
        self.assertIn("agent(", script_text)
        self.assertIn("preflight", script_text.lower())
        self.assertIn("implement", script_text.lower())
        self.assertIn("Promise.all", script_text)
        self.assertIn("reviewAxis", script_text)
        self.assertIn("reviewBase", script_text)
        self.assertIn("reviewOwner=parent", script_text)
        self.assertIn("result.parent !== expectedParent", script_text)
        self.assertIn("repaired.commit === implementation.commit", script_text)
        self.assertIn("implementationCommit,", script_text)
        self.assertIn("repairCommit,", script_text)
        self.assertIn("closeout", script_text.lower())
        self.assertIn("additionalCandidates", script_text)
        self.assertIn("plannedCandidate", script_text)
        self.assertIn("resolveCandidate(candidateId)", script_text)
        self.assertIn("agentOptions(candidate, label)", script_text)
        self.assertIn("plannedMapping: describeCandidate", script_text)
        self.assertIn("plannerEvidence and orderReason are required", script_text)
        self.assertIn("Exact model/effort mapping:", script_text)
        self.assertNotIn("plannedProfile", script_text)

        # Verify script returns a report structure
        self.assertIn("return report", script_text)
        self.assertIn("totalItems", script_text)
        self.assertIn("completedItems", script_text)

    def test_orchestrator_requires_and_propagates_explicit_tracker_connection(self) -> None:
        skill = self.read_skill("azure-task-orchestrator")
        script = (
            REPO_ROOT
            / "skills"
            / "azure-task-orchestrator"
            / "references"
            / "claude-code-delivery-loop.js"
        ).read_text()

        self.assertIn("trackerConnection", skill)
        self.assertIn("--organization <organization>", skill)
        self.assertIn("--project <project>", skill)
        self.assertNotIn("implement-preflight --id <id>", skill)
        self.assertNotIn("show --full --id <id>", skill)

        self.assertIn("args.trackerConnection", script)
        self.assertIn("--organization ${shellQuote(trackerConnection.organization)}", script)
        self.assertIn("--project ${shellQuote(trackerConnection.project)}", script)
        self.assertNotIn("implement-preflight --id ${itemId}", script)
        self.assertNotIn("show --full --id ${itemId}", script)

    def test_orchestrator_escalates_after_round_two_and_stops_after_round_three(self) -> None:
        skill = self.read_skill("azure-task-orchestrator")
        script = (
            REPO_ROOT
            / "skills"
            / "azure-task-orchestrator"
            / "references"
            / "claude-code-delivery-loop.js"
        ).read_text()

        self.assertRegex(skill, r"If review round 2 still has findings,\s+raise the implementation/repair")
        self.assertIn("then run review\nround 3", skill)
        self.assertIn("Three dual-axis review rounds is the", skill)
        self.assertIn("review_action_required", skill)
        self.assertIn("NEXT_IMPLEMENTATION_CANDIDATE", script)
        self.assertIn("round <= 3", script)
        self.assertIn("if (!hasFindings(reports)) break", script)
        self.assertIn("if (round === 2)", script)
        self.assertIn("if (round === 3)", script)
        self.assertIn("status: 'review_action_required'", script)
        self.assertIn("Final_repair_escalated", script)
        self.assertIn("// === Closeout after the first clean round or any later clean round ===", script)
        registry = (
            REPO_ROOT
            / "skills"
            / "task-model-planner"
            / "references"
            / "execution-profiles.md"
        ).read_text()
        self.assertNotIn("post-fix review", registry)


    def test_review_candidate_controls_both_axes_and_repair_round(self) -> None:
        script_path = REPO_ROOT / "skills/azure-task-orchestrator/references/claude-code-delivery-loop.js"
        harness = r"""
const assert = require('node:assert/strict');
const fs = require('node:fs');
const AsyncFunction = Object.getPrototypeOf(async function(){}).constructor;
const source = fs.readFileSync(process.argv[1], 'utf8').replace('export const meta', 'const meta');
const execute = new AsyncFunction('args', 'agent', 'phase', 'log', source);
async function run(reviewCandidate, reviewEvidence = 'Bounded reviewer contract') {
  const calls = [];
  const item = {id:'AB#123', type:'Task', plannedCandidate:'opus-high', reviewCandidate,
    reviewEvidence, plannerEvidence:'Implementation hazard', orderReason:'stable'};
  const agent = async (prompt, options) => {
    calls.push(options);
    if (options.label.startsWith('preflight_')) return {rev:1};
    if (options.label.startsWith('closeout_')) return {mode:'applied',id:123,fields:{'System.State':'Closed'}};
    if (options.label.startsWith('review_')) {
      const round = options.label.split('_')[1];
      const axis = options.label.includes('_standards_') ? 'standards' : 'spec';
      return {axis,reviewBase:'base',head:round==='1'?'impl':'repair',parent:round==='1'?'base':'impl',
        status:round==='1'?'findings':'clean', findings:round==='1'?[{priority:'P2',location:'file:1',summary:'fault',evidence:'proof'}]:[]};
    }
    return {outcome:'ready_for_review', reviewBase:'base', taskStartCommit:'base',
      commit:options.label.startsWith('delivery_')?'impl':'repair', verification:[], acceptanceEvidence:[]};
  };
  const report = await execute({validatedPlan:[item],trackerConnection:{organization:'org',project:'project'}},agent,()=>{},()=>{});
  return {report,calls};
}
(async () => {
  const {report,calls} = await run('sonnet-medium');
  assert.equal(report.completedItems, 1);
  const reviewers = calls.filter(x=>x.label.startsWith('review_'));
  assert.equal(reviewers.length,4);
  assert.ok(reviewers.every(x=>x.model==='sonnet' && x.effort==='medium'));
  assert.ok(calls.filter(x=>x.label.startsWith('preflight_') || x.label.startsWith('closeout_')).every(x=>x.model==='haiku' && x.effort==='low'));
  assert.ok(calls.filter(x=>x.label.startsWith('delivery_') || x.label.startsWith('Repair_')).every(x=>x.model==='opus' && x.effort==='high'));
  assert.deepEqual(report.results[0].reviewMapping,{candidateId:'sonnet-medium',model:'sonnet',reasoning_effort:'medium'});
  assert.equal(report.results[0].reviewEvidence,'Bounded reviewer contract');
  const legacy = await run('haiku-low');
  assert.ok(legacy.calls.filter(x=>x.label.startsWith('review_')).every(x=>x.model==='haiku' && x.effort==='low'));
  await assert.rejects(()=>run(undefined), /Unknown review candidate/);
  await assert.rejects(()=>run('additional-1'), /Unknown review candidate/);
  await assert.rejects(()=>run('toString'), /Unknown review candidate/);
  await assert.rejects(()=>run('sonnet-medium',' '), /reviewEvidence are required/);
})().catch(e=>{console.error(e);process.exitCode=1});
"""
        subprocess.run(["node", "-e", harness, str(script_path)], check=True, capture_output=True, text=True)


if __name__ == "__main__":
    unittest.main()
