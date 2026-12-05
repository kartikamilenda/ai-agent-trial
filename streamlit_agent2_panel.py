"""Integration snippet: paste the function into app.py, invoke it in the Manage Tasks tab.

Example in the relevant Streamlit tab:
    render_agent2_decision_panel()

Do not execute legacy run_task_agent() for the same request, or the tools may run twice.
"""
import streamlit as st
from agents.task_decision import classify_request, TaskDecision
from agents.task_dispatcher import execute_decision


def render_agent2_decision_panel():
    st.subheader('Agent 2 — Classify → Preview → Execute')
    request = st.text_area('Task management instruction', key='a2_request', height=110)
    if st.button('1. Analyze intent', key='a2_analyze'):
        st.session_state.pop('a2_execution', None)
        st.session_state.pop('a2_decision', None)
        try:
            st.session_state['a2_decision'] = classify_request(request).model_dump(mode='json')
            st.session_state['a2_source_request'] = request
        except Exception as error:
            st.error(f'Classification failed: {error}')

    serialized = st.session_state.get('a2_decision')
    if serialized:
        decision = TaskDecision.model_validate(serialized)
        st.markdown('**2. Classification result (no tools executed yet)**')
        st.json(serialized)
        if request != st.session_state.get('a2_source_request'):
            st.warning('Instruction changed. Analyze again before executing.')
            return
        if decision.decision == 'clarify':
            st.info(decision.clarification_question)
        elif decision.decision == 'unsupported':
            st.warning(f'Unsupported request: {decision.intent_summary}')
        else:
            if any(x.operation == 'UPDATE_STATUS' for x in decision.actions):
                st.warning('This plan changes database data. Verify ID and status.')
            if st.button('3. Confirm and execute planned functions', key='a2_execute'):
                # User confirmation required for every operation; protects updates.
                st.session_state['a2_execution'] = execute_decision(decision, approved=True)

    if 'a2_execution' in st.session_state:
        st.markdown('**3. Execution results**')
        st.json(st.session_state['a2_execution'])
