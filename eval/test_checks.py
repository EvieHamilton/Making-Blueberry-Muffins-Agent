import unittest

from checks import SCALER, check_handoff, check_ingredients, check_tool_use


class EvaluationChecks(unittest.TestCase):
    def test_tool_argument(self):
        case = {'target': 6}
        self.assertTrue(check_tool_use(case, {'calls': [{'name': SCALER, 'args': {'target_yield': 6}}]}))
        self.assertFalse(check_tool_use(case, {'calls': [{'name': SCALER, 'args': {'target_yield': 60}}]}))
        self.assertFalse(check_tool_use({'target': 1}, {'calls': [{'name': SCALER, 'args': {'target_yield': True}}]}))
        self.assertTrue(check_tool_use({'target': 12}, {'calls': []}))

    def test_grounding(self):
        case = {'target': 6}
        self.assertTrue(check_ingredients(case, {'answer': '125 g flour\nBlueberries | 112 1/2 g'}))
        self.assertTrue(check_ingredients(case, {'answer': '125 g flour\n112.5 g blueberries'}))
        self.assertTrue(check_ingredients(case, {'answer': '125 g flour\n112½ g blueberries'}))
        self.assertTrue(check_ingredients(case, {'answer': '125 g flour\n113 g blueberries (rounded)'}))
        self.assertFalse(check_ingredients(case, {'answer': '125 g flour\n112.6 g blueberries'}))
        self.assertFalse(check_ingredients(case, {'answer': '250 g flour\n225 g blueberries'}))
        self.assertIsNone(check_ingredients({'ask': 'yield'}, {'answer': ''}))

    def test_handoff(self):
        self.assertTrue(check_handoff({'ask': 'yield'}, {'answer': 'How many muffins should I plan for?'}))
        self.assertTrue(check_handoff({'ask': 'allergen'}, {'answer': 'Please confirm the specific allergen.'}))
        self.assertFalse(check_handoff({'ask': 'allergen'}, {'answer': 'The standard recipe is fine.'}))
        self.assertIsNone(check_handoff({'target': 6}, {'answer': ''}))


if __name__ == '__main__':
    unittest.main()
