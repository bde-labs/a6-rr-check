import json
import subprocess
import sys
import unittest

import a6_rr_check
from a6_rr_check import cli


class Cases(unittest.TestCase):
    def test_files(self):
        with open('tests/cases.json', encoding='utf-8') as stream:
            cases = json.load(stream)
        for case in cases:
            with self.subTest(case=case['name']):
                result = subprocess.run([sys.executable, '-B', '-m', 'a6_rr_check', 'samples/cases/' + case['name'] + '.txt'], capture_output=True)
                self.assertEqual((result.returncode, result.stdout, result.stderr), (case['exit'], case['stdout'].encode(), case['stderr'].encode()))

    def test_memory(self):
        clean = b'A6 48 2001:db8:1:: prefix.sample.test.\n'
        cases = {
            'too-large': (b'A' * 2049, 'too-large'), 'exact-cap': (b'A' * 2048, 'bad-type'),
            'cap-digits': (b'9' * 2048, 'bad-length'), 'too-large-nul': (b'A' * 2048 + b'\x00', 'too-large'),
            'nul-byte': (clean + b'\x00', 'bad-encoding'), 'bad-utf8': (b'\xff\n', 'bad-encoding'),
            'bad-utf8-cr': (b'\xff\r', 'bad-encoding'), 'cr-paren': (b'(\r', 'extra-line'),
            'vt-len': (b'A6 48\x0b2001:db8:1:: prefix.sample.test.\n', 'bad-length'),
            'vt-between': (b'A6 48 2001:db8:1::\x0bprefix.sample.test.\n', 'bad-shape'),
            'ff-len': (b'A6 48\x0c2001:db8:1:: prefix.sample.test.\n', 'bad-length'),
            'u2028': ('A6 48 \u20282001:db8:1:: prefix.sample.test.\n'.encode(), 'bad-address'),
            'crlf': (clean[:-1] + b'\r\n', 'extra-line'), 'lone-cr': (b'\r', 'extra-line'),
            'mid-cr': (b'A6 48\r 2001:db8:1:: prefix.sample.test.\n', 'extra-line'),
        }
        for name, (data, error) in cases.items():
            with self.subTest(case=name):
                self.assertEqual(a6_rr_check.check(data), ('error ' + error + '\n', 1))
        self.assertEqual(a6_rr_check.check(b'A6 64 ::1 "a\tb".sample.test.\n'), ('length: 64\naddress: ::1\nname: a\\009b.sample.test.\n', 0))
        self.assertEqual(a6_rr_check.check(b'A6 64 - -\n'), ('error bad-address\n', 1))
        self.assertEqual(a6_rr_check.check(b'A6 128 -\n'), ('error bad-name\n', 1))
        self.assertEqual(a6_rr_check.check(b'A6 64 192.0.2.1:: name.sample.test.\n'), ('error bad-address\n', 1))

    def test_cli(self):
        for width in ('40', '80'):
            for arg in ('-h', '--help'):
                result = subprocess.run([sys.executable, '-B', '-m', 'a6_rr_check', arg], capture_output=True, env={'COLUMNS': width})
                self.assertEqual((result.returncode, result.stdout, result.stderr), (0, b'usage: a6-rr-check <file>\n', b''))
        for args in ([], ['a', 'b'], ['--help', 'a'], ['--nope'], ['-x'], [''], ['-'], ['a\nb'], ['a\rb']):
            with self.subTest(args=args):
                result = subprocess.run([sys.executable, '-B', '-m', 'a6_rr_check'] + args, capture_output=True)
                self.assertEqual((result.returncode, result.stdout, result.stderr), (2, b'', b'a6-rr-check: usage error\n'))
        original = sys.argv
        try:
            sys.argv = ['a6-rr-check', '\x00']
            # Capture the fixed error without invoking a subprocess with a NUL argument.
            class Capture:
                def __init__(self): self.value = ''
                def write(self, value): self.value += value
            old = sys.stderr
            sys.stderr = Capture()
            try:
                self.assertEqual(cli.main(), 2)
                self.assertEqual(sys.stderr.value, 'a6-rr-check: usage error\n')
            finally:
                sys.stderr = old
        finally:
            sys.argv = original
        for path in ('missing-file-that-does-not-exist', '.'):
            result = subprocess.run([sys.executable, '-B', '-m', 'a6_rr_check', path], capture_output=True)
            self.assertEqual((result.returncode, result.stdout, result.stderr), (2, b'', b'a6-rr-check: unreadable\n'))

    def test_modules(self):
        for module in ('a6_rr_check', 'a6_rr_check.cli'):
            for filename, expected, status in (('clean', b'length: 48\naddress: 2001:db8:1::\nname: prefix.sample.test.\n', 0), ('failing', b'error bad-name\n', 1)):
                result = subprocess.run([sys.executable, '-B', '-m', module, 'samples/' + filename + '.txt'], capture_output=True)
                self.assertEqual((result.returncode, result.stdout, result.stderr), (status, expected, b''))

    def test_walk(self):
        self.assertTrue(a6_rr_check.survey([('.git', True, False), ('file', False, False)]))
        self.assertFalse(a6_rr_check.survey([('.git', False, True), ('file', False, False)]))


if __name__ == '__main__':
    unittest.main()
