import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from import_soup import convert, extract
from loop import load_rows

class ImportTests(unittest.TestCase):
    def test_chatml(self):
        self.assertEqual(extract({'messages': [{'role':'user','content':'Salut'},
                                               {'role':'assistant','content':'Bonjour'}]}),
                         ('Salut','Bonjour'))

    def test_alpaca(self):
        self.assertEqual(extract({'instruction':'Traduis','input':'hello','output':'salut'}),
                         ('Traduis\nhello','salut'))

    def test_tool_call_and_multiturn_rejected(self):
        with self.assertRaises(ValueError):
            extract({'messages':[{'role':'user','content':'x'},
                                 {'role':'assistant','content':'','tool_calls':[]}]})
        with self.assertRaises(ValueError):
            extract({'messages':[{'role':'system','content':'x'},
                                 {'role':'user','content':'y'},
                                 {'role':'assistant','content':'z'}]})

    def test_review_bound_to_bytes_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            source, review, output = (Path(folder) / name for name in ('raw','review','out'))
            source.write_text(json.dumps({'instruction':'Salut','output':'Bonjour'})+'\n')
            decision = {'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
                        'line':1,'family':'salutation','domain':'dialogue','reviewer':'fixture'}
            review.write_text(json.dumps(decision)+'\n')
            self.assertEqual(convert(source, review, output), 1)
            self.assertEqual(load_rows(output)[0][0].response, 'Bonjour')
            with self.assertRaises(FileExistsError):
                convert(source, review, output)
            source.write_text(source.read_text()+'\n')
            with self.assertRaisesRegex(ValueError,'hash mismatch'):
                convert(source, review, Path(folder)/'new')

if __name__ == '__main__':
    unittest.main()
