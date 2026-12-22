import unittest
from remote.match_compat import mapping
class Compatibility(unittest.TestCase):
    def test_valid(self):
        body=dict(actions={'A0':'Ring'},queries={'Q0':'Bell'})
        for raw in ['{"Q0":"A0"}','{"queries":{"Q0":"A0"}}','{"mapping":{"Q0":"A0"}}',
                    '{"matches":{"Q0":"A0"}}','{"actions":{"A0":"Ring"},"queries":{"Q0":"A0"}}']:
            self.assertEqual(mapping(['bell'],body,raw)['Bell']['match'],'bell')
    def test_invalid(self):
        body=dict(actions={'A0':'Ring'},queries={'Q0':'Bell'})
        for raw in ['{"queries":{"0":"A0"}}','{"queries":{"Q0":"A9"}}',
                    '{"queries":{"Q0":"A0","Q0":"none"}}',
                    '{"actions":{"A0":"Changed"},"queries":{"Q0":"A0"}}',
                    '{"mapping":{"Q0":"A0"},"matches":{"Q0":"none"}}',
                    '{"queries":[{"Q0":"A0"}]}','{"Q0":"A0"} {"Q0":"none"}']:
            with self.assertRaises(ValueError):mapping(['bell'],body,raw)
