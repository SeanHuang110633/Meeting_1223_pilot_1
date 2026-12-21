import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from remote import replay as r
from remote.replay_json import parse, payload


class JsonReplay(unittest.TestCase):
    def test_transport(self):
        raw = '{"label":"  a ``` b  ", "flag":false, "x":[null,1]}'
        for text in [raw, ' \ufeff '+raw, '```\n'+raw+'\n```', '\ufeff```JSON\r\n'+raw+'\r\n```  ']:
            self.assertEqual(payload(text), raw)
            self.assertEqual(parse(text), json.loads(raw))

    def test_refuse_ambiguous(self):
        for text in ['{} {}','prefix {}','{','{"a":1,}', '```py\n{}\n```',
                     '```json\n{}\n```\n```json\n{}\n```','```json\n{}']:
            with self.assertRaises(ValueError):
                parse(text)

    def test_match_contract(self):
        body = dict(queries={'Q0':'test'}, actions={'A0':'test'})
        for raw in ['{}','{"Q0":"A1"}','{"Q0":0}','{"Q0":"none","Q0":"review"}']:
            with self.assertRaises(ValueError):
                r.p.mapping(['test'], body, payload('```json\n'+raw+'\n```'))

    def test_missing_and_changed(self):
        with TemporaryDirectory() as tmp, patch.object(r,'OLD',Path(tmp)/'old'):
            queue = r.Archive(Path(tmp)/'new')
            for name in ['missing','changed']:
                if name == 'changed':
                    r.p.dump(r.OLD/name/'generation/request.json',dict(prompt='old'))
                self.assertIsNone(queue.ask(queue.path/name,'generation','new'))
                self.assertFalse(queue.jobs[-1]['complete'])

    def test_offline(self):
        with self.assertRaises(RuntimeError):
            r.guard('socket.connect', ())
        with patch.object(r.p,'run',side_effect=lambda _: r.p.api('chat')):
            with self.assertRaises(RuntimeError):
                r.offline(Path('unused'),True)

    def test_schema(self):
        self.assertEqual(parse('{"issues":1}'), {'issues':1})
        with patch.object(r.p,'parse_response',parse):
            self.assertIsNone(r.p.parse('{"diagram":{}}',True))
            self.assertIsNone(r.p.parse('{"issues":1,"diagram":{}}',True))
