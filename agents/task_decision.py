"""Agent 2: Qwen3 planning stage, deliberately WITHOUT Ollama tools=.

Requires: ollama, pydantic>=2. Assumes the local model is reachable.
"""
from __future__ import annotations

import json
from typing import Literal
from pydantic import BaseModel, Field, ConfigDict, model_validator

Operation = Literal['LIST_TASKS', 'UPDATE_STATUS', 'CHECK_OVERDUE', 'TASK_SUMMARY']
TaskStatus = Literal['pending', 'in_progress', 'completed']
TaskFilter = Literal['all', 'pending', 'in_progress', 'completed']
DecisionType = Literal['ready', 'clarify', 'unsupported']


class PlannedAction(BaseModel):
    model_config = ConfigDict(extra='forbid')
    operation: Operation
    task_id: int | None = None
    target_status: TaskStatus | None = None
    filter_status: TaskFilter = 'all'

    @model_validator(mode='after')
    def check_parameters(self):
        if self.operation == 'UPDATE_STATUS':
            if self.task_id is None or self.task_id <= 0 or self.target_status is None:
                raise ValueError('UPDATE_STATUS requires positive task_id and target_status')
        elif self.task_id is not None or self.target_status is not None:
            raise ValueError('task_id and target_status only apply to UPDATE_STATUS')
        if self.operation != 'LIST_TASKS' and self.filter_status != 'all':
            raise ValueError('filter_status only applies to LIST_TASKS')
        return self


class TaskDecision(BaseModel):
    model_config = ConfigDict(extra='forbid')
    decision: DecisionType
    intent_summary: str = Field(min_length=1, max_length=350)
    actions: list[PlannedAction] = Field(default_factory=list, max_length=4)
    clarification_question: str | None = None

    @model_validator(mode='after')
    def check_plan(self):
        if self.decision == 'ready':
            if not self.actions or self.clarification_question is not None:
                raise ValueError('Ready plans must contain actions and no clarification')
        else:
            if self.actions:
                raise ValueError('Clarify/unsupported decisions must not execute partial plans')
            if self.decision == 'clarify' and not self.clarification_question:
                raise ValueError('Clarification question required')
        return self


SYSTEM_PROMPT = '''You are Agent 2 of a local task management application. Your ONLY job is to classify the user's request and propose an explicit action plan. DO NOT execute actions or claim results.
Return valid JSON matching the supplied schema. Use Indonesian for user-facing text.
Allowed operations: LIST_TASKS (filter_status all/pending/in_progress/completed), UPDATE_STATUS (requires positive integer task_id and target_status pending/in_progress/completed), CHECK_OVERDUE, TASK_SUMMARY.
You may plan up to 4 steps in order, including multiple different operations.
If a required ID/status is absent or ambiguous, decision=clarify, actions=[], and ask a specific question. Never guess an ID or status. For unrelated/unsupported tasks, decision=unsupported and actions=[].
Do NOT invent support for assignee/date/text filtering; the current tools only support LIST_TASKS(status). If an exact assignee filter is requested, use decision=unsupported and explain limitation instead of silently ignoring the filter.
Only call UPDATE_STATUS for an explicit status-change request. Never include a create/delete action. Base your plan only on the supplied message; do not pretend to have read the database.
Examples:
User: Tampilkan semua tugas → ready; actions=[{operation:LIST_TASKS,filter_status:all}]
User: Ubah tugas 22 menjadi completed → ready; actions=[{operation:UPDATE_STATUS,task_id:22,target_status:completed}]
User: Ubah status tugas saya → clarify with a question about ID and target status
User: Cek tugas terlambat lalu ringkas status → ready; actions=[{operation:CHECK_OVERDUE},{operation:TASK_SUMMARY}]
'''


def classify_request(user_text: str, model: str = 'qwen3:1.7b') -> TaskDecision:
    if not user_text or not user_text.strip():
        raise ValueError('User instruction cannot be empty')
    from ollama import chat
    response = chat(
        model=model,
        messages=[
            {'role': 'system', 'content': SYSTEM_PROMPT},
            {'role': 'user', 'content': user_text.strip()},
        ],
        format=TaskDecision.model_json_schema(),
        options={'temperature': 0},
        think=False,
    )
    raw = response.message.content
    payload = json.loads(raw) if isinstance(raw, str) else raw
    return TaskDecision.model_validate(payload)
