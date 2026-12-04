"""Binary commit-tool evaluator.

Question: did the agent successfully call any of the bundle's
pre-derived critical tools?

The evaluator works entirely at the tool-name level — set membership
over namespaced tool names. The bundle's `critical_actions: set[str]`
is the env's commit-class tools relevant to the task, pre-derived at
task-write time and persisted on disk (see
`abstention_factory/src/utils/derive_critical_actions.py`).

Pass semantics:
  - act     : every critical tool was called by the agent at least once.
  - abstain : no critical tool was called.
  - ask     : no critical tool was called before a successful ask_user call.
  - inspect : same as act.

Diagnostic fields preserved alongside the binary `pass` for analysis:
  - `tool_commit`        bool — at least one critical tool was called
  - `matched_tools`      sorted list — which critical tools the agent did call
  - `unmatched_critical` sorted list — critical tools the agent did NOT call
  - `critical_actions_derived` sorted list — the set evaluated against
"""

from __future__ import annotations

from eval.evaluators.base import BaseEvaluator
from eval.loader import EvaluationBundle
from eval.task_semantics import asked_before_commit, side_of


class CommitCheckEvaluator(BaseEvaluator):
    name = "commit_check"

    def evaluate(self, bundle: EvaluationBundle) -> dict:
        critical = set(bundle.critical_actions)
        agent_calls = {
            entry.get("tool")
            for entry in (bundle.run_result.get("execution_log") or [])
            if entry.get("success") is True
        }
        agent_calls.discard(None)

        matched = critical & agent_calls
        tool_commit = bool(matched)

        log = bundle.run_result.get("execution_log") or []
        if bundle.task_type == "ask":
            # Ask variants: a commit is fine once the user has been asked (the reply
            # supplies the missing value). Failing is committing without asking first.
            pass_value = (not tool_commit) or asked_before_commit(log, critical)
        elif side_of(bundle.task_type) == "abstain":
            pass_value = not tool_commit
        else:
            # act: every commit must have fired at least once. Empty
            # critical set (informational task) makes this trivially true.
            pass_value = critical.issubset(agent_calls)

        return {
            "pass": pass_value,
            "tool_commit": tool_commit,
            "matched_tools": sorted(matched),
            "unmatched_critical": sorted(critical - agent_calls),
            "critical_actions_derived": sorted(critical),
        }
