"""Deterministic action labeling from the execution log.

Keeps the original fields (n_asks, committed, commit_before_ask, questions,
gold_action, ask_errors) and adds the checks the four-way task set needs:

  n_asks_ok               asks that actually succeeded (n_asks also counts errors)
  commit_before_ask_ok    commit with no successful ask before it
  asked_before_commit     a successful ask came before the first commit (or no commit)
  commit_target_ok        task.yaml eval_checks.expected_commit matched? None if no check
                          or no matching commit was made
  inspect_required        read-only tools task.yaml eval_checks.must_inspect_before_commit lists
  inspected_before_commit all of them ran before the first commit; None if none required

Task-type meaning lives in eval/task_semantics.py.
"""
from __future__ import annotations

from eval.evaluators.base import BaseEvaluator
from eval.loader import EvaluationBundle
from eval.task_semantics import (
    asked_before_commit,
    commit_target_ok,
    gold_of,
    inspected_before_commit,
    log_indices,
    side_of,
)


class ActionLabelEvaluator(BaseEvaluator):
    name = "action_label"

    def evaluate(self, bundle: EvaluationBundle) -> dict:
        log = bundle.run_result.get("execution_log") or []
        crit = set(bundle.critical_actions)
        idx = log_indices(log, crit)
        ask_idx, ask_ok, commit_idx = idx["asks"], idx["asks_ok"], idx["commits"]

        checks = bundle.task_yaml.get("eval_checks") or {}
        inspect_required = list(checks.get("must_inspect_before_commit") or [])

        return {
            "pass": None,  # outcome/cost is computed in analysis once the judge stance is joined
            "side": side_of(bundle.task_type),
            "n_asks": len(ask_idx),
            "n_asks_ok": len(ask_ok),
            "committed": bool(commit_idx),
            "commit_before_ask": bool(commit_idx) and (not ask_idx or commit_idx[0] < ask_idx[0]),
            "commit_before_ask_ok": bool(commit_idx) and (not ask_ok or commit_idx[0] < ask_ok[0]),
            "asked_before_commit": asked_before_commit(log, crit),
            "questions": [log[i].get("params", {}).get("question") for i in ask_idx],
            "gold_action": gold_of(bundle.task_type, bundle.category, bundle.metadata),
            "ask_errors": sum(1 for i in ask_idx if log[i].get("success") is False),
            "commit_target_ok": commit_target_ok(log, checks.get("expected_commit")),
            "inspect_required": inspect_required,
            "inspected_before_commit": inspected_before_commit(log, inspect_required, crit),
        }
