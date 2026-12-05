# Agent 2 Upgrade — Qwen3 Intent Classification + Action Planning

This package is an **additive patch**, not a replacement of the user's existing files.

## New files
- `agents/task_decision.py` — Pydantic decision schema, Qwen3 classification and planning WITHOUT the `tools=` argument.
- `agents/task_dispatcher.py` — validated deterministic routing to existing `tools/task_tools.py`.
- `streamlit_agent2_panel.py` — UI snippet displaying the plan before execution.
- `tests/test_agent2_decision.py` — nine pure-Python tests (no Ollama required).

## Integration
1. Back up/commit the current project.
2. Copy `agents/task_decision.py` and `agents/task_dispatcher.py` into the original project's `agents/` folder (keep existing files).
3. Copy `streamlit_agent2_panel.py` to the original project root.
4. In `app.py`, import `from streamlit_agent2_panel import render_agent2_decision_panel`, then call `render_agent2_decision_panel()` inside the existing Manage Tasks tab.
5. **Disable the old Agent 2 input handler** for that tab, to avoid executing the same request twice. Do not remove other tabs or Coordinator/approval logic.
6. Copy `tests/test_agent2_decision.py` to project `tests/` folder and run `python -m unittest discover -s tests -p 'test*.py' -v` (Windows double quotes recommended).
7. Run `python -m streamlit run app.py` with Ollama serving `qwen3:1.7b`.

## Required compatibility checks
- In existing `task_tools.py`: `list_tasks(status=...)`, `update_task_status(task_id=..., status=...)`, `check_overdue()`, `task_summary()`.
- `qwen3:1.7b` in local Ollama, Python `ollama` SDK, Pydantic v2.
- Existing `app.py` Streamlit tab layout is unknown; locate the actual Manage Tasks tab rather than blindly pasting snippet at top level.

## Important behavior
- A request is **classified first**, shown in the UI, and only then executed on a second explicit button click.
- `UPDATE_STATUS` is constrained to positive ID and three allowed statuses.
- If the input changes, a previously classified plan cannot be executed.
- A multi-step execution stops after the first Python exception; it is **not atomic** (earlier successful actions are not rolled back).
- The model is not permitted to invent assignee filtering, creation, or deletion operations.
- This patch does not implement authentication/authorization. Treat as a local academic prototype.
- The `tests` folder checks validation/dispatch only. LLM classification requires separate empirical evaluation.
