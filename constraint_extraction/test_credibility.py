import unittest
from credibility import checks,conflict,screen
class Screening(unittest.TestCase):
    def flags(self,act,quote,text=None):
        return checks(('AtLeastOne',[act],None,'true','case'),[act],[quote],text or quote)
    def test_choice(self):
        self.assertIn('optional',self.flags('request extension','You may request extension.'))
    def test_state(self):
        self.assertIn('state_or_event',self.flags('low balance','Low balance.'))
    def test_exit(self):
        self.assertIn('unguarded_after_exit',self.flags('pay fee','Pay fee.','If denied, the process ends. Pay fee.'))
    def test_evidence(self):
        self.assertIn('activity_evidence',self.flags('dispatch mail','Start.'))
        self.assertFalse(self.flags('dispatch mail','Dispatch mail.'))
    def test_conflict(self):
        a=['Absence',['x'],None,'true','case']
        b=['AtLeastOne',['x'],None,'true','case']
        self.assertEqual(conflict([a,b]),{0,1})
        b[3]='other'
        self.assertFalse(conflict([a,b]))
    def test_votes(self):
        for row in screen().values():
            self.assertEqual(row['keep'],len({r.split('/')[0] for r,f in row['reports'].items() if not f})>=2)
