import unittest
from agents.task_decision import TaskDecision, PlannedAction
from agents.task_dispatcher import execute_decision


class Agent2DecisionTests(unittest.TestCase):
    def test_update_requires_params(self):
        with self.assertRaises(ValueError):
            PlannedAction(operation='UPDATE_STATUS', task_id=10)

    def test_invalid_status_rejected(self):
        with self.assertRaises(ValueError):
            PlannedAction(operation='UPDATE_STATUS', task_id=10, target_status='deleted')

    def test_no_partial_plan_on_clarify(self):
        with self.assertRaises(ValueError):
            TaskDecision(decision='clarify', intent_summary='need ID', clarification_question='ID?', actions=[{'operation':'LIST_TASKS'}])

    def test_unsupported_with_no_actions(self):
        p = TaskDecision(decision='unsupported', intent_summary='No email capability', actions=[])
        self.assertEqual(p.actions, [])

    def test_execution_requires_approval(self):
        p = TaskDecision(decision='ready', intent_summary='List', actions=[{'operation':'LIST_TASKS'}])
        with self.assertRaises(PermissionError):
            execute_decision(p, approved=False, functions={'LIST_TASKS':lambda **kwargs: []})

    def test_routes_two_operations_in_order(self):
        calls = []
        functions = {
            'CHECK_OVERDUE': lambda: calls.append('overdue') or [{'task_id':1}],
            'TASK_SUMMARY': lambda: calls.append('summary') or {'total':1},
        }
        p = TaskDecision(decision='ready', intent_summary='Monitor', actions=[{'operation':'CHECK_OVERDUE'}, {'operation':'TASK_SUMMARY'}])
        result = execute_decision(p, approved=True, functions=functions)
        self.assertEqual(calls, ['overdue', 'summary'])
        self.assertTrue(all(r['success'] for r in result))

    def test_update_dispatch_parameters(self):
        seen = []
        p = TaskDecision(decision='ready', intent_summary='Update', actions=[{'operation':'UPDATE_STATUS','task_id':22,'target_status':'completed'}])
        result = execute_decision(p, approved=True, functions={'UPDATE_STATUS':lambda **kw: seen.append(kw) or {'updated':True}})
        self.assertEqual(seen, [{'task_id':22,'status':'completed'}])
        self.assertTrue(result[0]['success'])

    def test_list_filter(self):
        seen=[]
        p = TaskDecision(decision='ready', intent_summary='List pending', actions=[{'operation':'LIST_TASKS','filter_status':'pending'}])
        execute_decision(p, approved=True, functions={'LIST_TASKS':lambda **kw: seen.append(kw)})
        self.assertEqual(seen,[{'status':'pending'}])

    def test_stops_after_first_failure(self):
        calls=[]
        def bad():
            calls.append('bad')
            raise RuntimeError('failed')
        p=TaskDecision(decision='ready', intent_summary='Monitor', actions=[{'operation':'CHECK_OVERDUE'},{'operation':'TASK_SUMMARY'}])
        result=execute_decision(p, approved=True, functions={'CHECK_OVERDUE':bad,'TASK_SUMMARY':lambda: calls.append('summary')})
        self.assertEqual(calls, ['bad'])
        self.assertFalse(result[0]['success'])


if __name__ == '__main__':
    unittest.main()
