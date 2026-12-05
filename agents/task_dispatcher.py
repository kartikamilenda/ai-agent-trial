"""Safe dispatch: route a validated Qwen3 decision to existing task_tools.
No function execution occurs during classify_request().
"""
from __future__ import annotations
from collections.abc import Callable
from typing import Any

from agents.task_decision import PlannedAction, TaskDecision


def dispatch_action(action: PlannedAction, functions: dict[str, Callable[..., Any]]) -> Any:
    """Only explicit, allowlisted operations can be executed."""
    if action.operation == 'LIST_TASKS':
        return functions['LIST_TASKS'](status=action.filter_status)
    if action.operation == 'UPDATE_STATUS':
        return functions['UPDATE_STATUS'](task_id=action.task_id, status=action.target_status)
    if action.operation == 'CHECK_OVERDUE':
        return functions['CHECK_OVERDUE']()
    if action.operation == 'TASK_SUMMARY':
        return functions['TASK_SUMMARY']()
    raise ValueError('Unsupported operation')


def execute_decision(decision: TaskDecision, *, approved: bool, functions: dict[str, Callable[..., Any]] | None = None) -> list[dict]:
    if decision.decision != 'ready':
        raise ValueError('Cannot execute a non-ready decision')
    if not approved:
        raise PermissionError('User approval required before execution')

    if functions is None:
        from tools.task_tools import list_tasks, update_task_status, check_overdue, task_summary
        functions = {
            'LIST_TASKS': list_tasks,
            'UPDATE_STATUS': update_task_status,
            'CHECK_OVERDUE': check_overdue,
            'TASK_SUMMARY': task_summary,
        }

    results = []
    for action in decision.actions:
        try:
            output = dispatch_action(action, functions)
            results.append({'operation': action.operation, 'success': True, 'result': output})
        except Exception as exc:
            # Stop rather than continue a potentially inconsistent multi-step plan.
            results.append({'operation': action.operation, 'success': False, 'error': str(exc)})
            break
    return results
