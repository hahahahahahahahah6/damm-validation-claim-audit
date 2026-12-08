import doctest
import importlib
import json
from pathlib import Path
import random
import re
import subprocess
import sys
import tempfile
import unittest

from damm_validation_claim_audit.audit import claims, evidence, prose
from damm_validation_claim_audit.phrases import DAMMVALIDATION, NODAMMVALIDATION, GENERIC_NAMES, README_PROSE_BAN

ROOT = Path(__file__).resolve().parents[1]

EXPECTED_DAMMVALIDATION = ('validate damm', 'validates damm', 'validating damm', 'damm validation', 'damm validations', 'damm validator', 'damm validation check', 'validate damm number', 'validates damm number', 'validating damm number', 'damm number validation', 'damm number validator', 'damm number check', 'check damm number', 'verify damm number', 'damm number verification', 'damm check', 'check damm', 'checks damm', 'checking damm', 'damm checker', 'verify damm', 'verifies damm', 'verifying damm', 'damm verification', 'damm is valid', 'damm is invalid', 'valid damm', 'invalid damm', 'damm validity', 'damm format validation', 'validate damm format', 'damm length validation', 'damm character validation', 'is valid damm', 'is damm valid', 'damm validation library', 'damm validation function', 'damm validation tool', 'damm number is valid', 'valid damm number', 'invalid damm number', 'damm number validity', 'validate damm number format', 'damm number format validation', 'damm number validation check', 'checks damm number', 'checking damm number', 'verifies damm number', 'verifying damm number')
EXPECTED_NODAMMVALIDATION = ('no damm validation', 'does not validate damm', 'no damm validator', 'no damm validation check', 'does not support damm validation', 'without damm validation', 'damm validation not supported', 'damm validation not available', 'cannot validate damm', 'cannot check damm', 'does not check damm', 'no damm check', 'does not verify damm', 'no damm verification', 'damm validation not implemented', 'does not validate damm format', 'does not check damm number', 'no damm number validation', 'does not validate damm number', 'no damm number check', 'does not verify damm number', 'no damm number verification', 'does not validate damm number format', 'cannot validate damm number')
EXPECTED_GENERIC_NAMES = ('validate_damm', 'validates_damm', 'validating_damm', 'damm_validation', 'damm_validator', 'validate_damm_number', 'validates_damm_number', 'damm_number_validation', 'damm_number_validator', 'check_damm', 'damm_check', 'damm_checker', 'verify_damm', 'damm_verification', 'is_valid_damm', 'damm_is_valid', 'damm_validity', 'validate_damm_format', 'damm_format_validation', 'damm_validation_check', 'check_damm_number', 'damm_number_check', 'verify_damm_number', 'damm_number_verification')
REQUIRED_SENTENCES = ['The audit reads docs prose and Python source from one root directory.', 'Docs prose means the root README file plus any Markdown file under a docs path.', 'Fenced code blocks are excluded from docs prose.', 'Inline code counts as docs prose.', 'Text is lowercased before matching.', 'Contractions are expanded before matching.', 'Hyphens become spaces before matching.', 'Whitespace is collapsed before matching.', 'Matching uses word boundaries and exact wording only.', 'Longer wordings win over shorter ones.', 'Alphabetical order breaks ties between equal-length wordings.', 'Negative wordings are removed before positive wordings are checked.', 'Source evidence comes from Python files parsed with ast.', 'Source files are never executed during an audit.', 'Symlinked files and directories are excluded.', 'Files under fixtures, docs, or examples paths are excluded from production evidence.', 'Test files are excluded from production evidence.', 'Test evidence counts separately from production evidence.', 'Syntax-invalid files give no evidence.', 'Each evidence route must sit in one module.', 'Local definitions shadow imports of the same name.', 'A name bound by a with statement counts as bound.', 'A plain assigned variable as a call base counts as evidence.', 'An imported name that was rebound in the module does not count.', 'The standard library route judges digit strings of any length.', 'The route judges the string exactly as given.', 'No compacting happens before judging.', 'Surrounding whitespace is not stripped.', 'Spaces and hyphens are not removed.', 'There is no length leg.', 'The format leg requires digits only.', 'The checksum leg requires the accumulated value to be zero.', 'The running value starts at zero.', 'A hand-rolled loop needs all five signals to count.', 'Every prefix yields some check digit.', 'The all-zero string passes the library rule.', 'A single zero passes the library rule.', 'The module takes no alphabet argument.', 'The computing route never judges anything on its own.', 'The summing route never judges anything on its own.', 'No birth-date extraction exists on the library module.', 'No sex extraction exists on the library module.', 'No masking route exists on the library module.', 'No online lookup exists on the library module.', 'No card-number-named call judges the same rule.', 'A brand-named call judges a different code.', 'A plain import of the top package binds nothing.', 'The audit runs offline with no network use.', 'The audit writes nothing outside the requested output.', 'The audit sends no telemetry.', 'Exit code zero means the audit passed.', 'Exit code two means findings reached the fail threshold.', 'Exit code one means a usage or input-output error.', 'A bare package route exists for this algorithm.']

CUSTOM_TABLE = (
    (0, 2, 3, 4, 5, 6, 7, 8, 9, 1),
    (2, 0, 4, 1, 7, 9, 5, 3, 8, 6),
    (3, 7, 0, 5, 2, 8, 1, 6, 4, 9),
    (4, 1, 8, 0, 6, 3, 9, 2, 7, 5),
    (5, 6, 2, 9, 0, 7, 4, 1, 3, 8),
    (6, 9, 7, 3, 1, 0, 8, 5, 2, 4),
    (7, 5, 1, 8, 4, 2, 0, 9, 6, 3),
    (8, 4, 6, 2, 9, 5, 3, 0, 1, 7),
    (9, 8, 5, 7, 3, 1, 6, 4, 0, 2),
    (1, 3, 9, 6, 8, 4, 2, 7, 5, 0))

OPERATION_TABLE = (
    (0, 3, 1, 7, 5, 9, 8, 6, 4, 2),
    (7, 0, 9, 2, 1, 5, 4, 8, 6, 3),
    (4, 2, 0, 6, 8, 7, 1, 3, 5, 9),
    (1, 7, 5, 0, 9, 8, 3, 4, 2, 6),
    (6, 1, 2, 3, 0, 4, 5, 9, 7, 8),
    (3, 6, 7, 4, 2, 0, 9, 5, 8, 1),
    (5, 8, 6, 9, 7, 2, 0, 1, 3, 4),
    (8, 9, 4, 5, 3, 6, 2, 0, 1, 7),
    (9, 4, 3, 8, 6, 1, 7, 2, 0, 5),
    (2, 5, 8, 1, 4, 3, 6, 7, 9, 0))


def table_source(table=OPERATION_TABLE):
    rows = ',\n    '.join('[' + ', '.join(str(v) for v in row) + ']' for row in table)
    return 'TABLE = [\n    ' + rows + ',\n]\n'


def accepts(modname, probe):
    module = importlib.import_module('stdnum.' + modname)
    if hasattr(module, 'is_valid'):
        try:
            return bool(module.is_valid(probe))
        except Exception:
            return False
    try:
        module.validate(probe)
        return True
    except Exception:
        return False


class AuditTests(unittest.TestCase):
    def test_lists(self):
        self.assertEqual(DAMMVALIDATION, EXPECTED_DAMMVALIDATION)
        self.assertEqual(NODAMMVALIDATION, EXPECTED_NODAMMVALIDATION)
        self.assertEqual(GENERIC_NAMES, EXPECTED_GENERIC_NAMES)
        self.assertEqual((len(DAMMVALIDATION), len(NODAMMVALIDATION), len(GENERIC_NAMES)), (50, 24, 24))
        self.assertEqual((len(set(DAMMVALIDATION)), len(set(NODAMMVALIDATION)), len(set(GENERIC_NAMES))), (50, 24, 24))
        self.assertFalse(set(DAMMVALIDATION) & set(NODAMMVALIDATION))
        self.assertFalse(set(DAMMVALIDATION) & set(GENERIC_NAMES))
        self.assertFalse(set(NODAMMVALIDATION) & set(GENERIC_NAMES))
        self.assertEqual(README_PROSE_BAN, DAMMVALIDATION + NODAMMVALIDATION)
        self.assertEqual(len(README_PROSE_BAN), 74)
        for word in NODAMMVALIDATION:
            with self.subTest(word=word):
                self.assertTrue(any(yes in word for yes in DAMMVALIDATION))
        for name in GENERIC_NAMES:
            with self.subTest(name=name):
                self.assertIn(name.replace('_', ' '), DAMMVALIDATION)

    def test_claims(self):
        for word in DAMMVALIDATION:
            with self.subTest(word=word):
                self.assertEqual(claims(word), (True, False))
        for word in NODAMMVALIDATION:
            with self.subTest(word=word):
                self.assertEqual(claims(word), (False, True))
        self.assertEqual(claims('does not validate damm'), (False, True))
        self.assertEqual(claims(prose('```\ndamm validation\n```')), (False, False))
        self.assertEqual(claims('`damm validation`'), (True, False))
        self.assertEqual(claims('Damm Validation'), (True, False))
        self.assertEqual(claims("doesn't validate damm"), (False, True))
        for word, result in [('documented damm validation claim false', (True, False)), ('damm validation claim audit', (True, False)), ('documented no damm validation claim false', (False, True))]:
            with self.subTest(word=word):
                self.assertEqual(claims(word), result)

    def test_stdnum(self):
        try:
            from stdnum import damm, luhn, verhoeff
            from stdnum.exceptions import InvalidChecksum, InvalidComponent, InvalidFormat, InvalidLength, ValidationError
            from stdnum.iso7064 import mod_11_10, mod_11_2
        except ImportError:
            self.skipTest('python-stdnum is not installed')
        valid = ('5724', '57240', '57254', '1234', '12340', '123456789012345678907', '0', '00', '13', '21', '37', '45', '59', '68', '76', '84', '92', '00000000000', '５７２４', '٥٧٢٤')
        for value in valid:
            with self.subTest(value=value):
                self.assertTrue(damm.is_valid(value))
                self.assertEqual(damm.validate(value), value)
        self.assertTrue(damm.is_valid(5724))
        self.assertEqual(damm.validate(5724), 5724)
        for value in ('5725', '57247', '572', '12345', '8169', '12345678901234567890', '00000000001', '1', '12', '19'):
            with self.subTest(value=value):
                self.assertFalse(damm.is_valid(value))
                with self.assertRaises(InvalidChecksum):
                    damm.validate(value)
        self.assertFalse(damm.is_valid(572))
        with self.assertRaises(InvalidChecksum):
            damm.validate(572)
        for value in ('', 'abc', '5724X', '572 4', '572-4', ' 5724', '5724 ', '5724\t', '5724\n', '5724\u200b', '5724\x00', '5724_', '5724+'):
            with self.subTest(value=value):
                self.assertFalse(damm.is_valid(value))
                with self.assertRaises(InvalidFormat):
                    damm.validate(value)
        for value in (None, 0, 0.0, True, b'5724', {'a': 1}, ['5724'], ('5724',), {'5724'}, {'5724': 1}):
            with self.subTest(value=value):
                self.assertFalse(damm.is_valid(value))
        for value in (0, 0.0, True, None, b'5724', ['5724'], ('5724',), {'5724'}, {'5724': 1}, ['5', '7', '2', '4']):
            with self.subTest(value=value):
                with self.assertRaises(InvalidFormat):
                    damm.validate(value)
        with self.assertRaises(TypeError):
            damm.validate('5724', alphabet='0123456789')
        self.assertEqual(damm.validate('8169', table=CUSTOM_TABLE), '8169')
        self.assertFalse(damm.is_valid('5724', table=CUSTOM_TABLE))
        self.assertEqual(damm.calc_check_digit('572', table=CUSTOM_TABLE), '9')
        self.assertEqual(damm.checksum('816', table=CUSTOM_TABLE), 9)
        for value, digit in (('572', '4'), ('1234', '0'), ('123', '4'), ('12345678901', '8'), ('816', '4'), ('5724', '0'), ('5725', '4'), ('12345678901234567890', '7'), ('', '0'), ('0', '0')):
            with self.subTest(value=value):
                self.assertEqual(damm.calc_check_digit(value), digit)
        self.assertEqual(damm.calc_check_digit(572), '4')
        for value in ('abc', None, True, 0.0, b'572'):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    damm.calc_check_digit(value)
        with self.assertRaises(TypeError):
            damm.calc_check_digit('572', alphabet='0123456789')
        for value, total in (('572', 4), ('5724', 0), ('816', 4), ('1234', 0), ('5725', 4), ('0', 0), ('', 0)):
            with self.subTest(value=value):
                self.assertEqual(damm.checksum(value), total)
        self.assertEqual(damm.checksum(572), 4)
        for value in (None, 'abc', True, 0.0, b'5724'):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    damm.checksum(value)
        with self.assertRaises(TypeError):
            damm.checksum('5724', alphabet='0123456789')
        for name in ('calc_check_digit', 'checksum', '_operation_table'):
            with self.subTest(name=name):
                self.assertTrue(hasattr(damm, name))
        for name in ('_multiplication_table', '_permutation_table', '_inverse_table', 'inv', '_inv', 'd', 'p', 'compact', 'format', 'clean', 'isdigits', 'get_birth_date', 'get_gender', 'mask', 'split', 'to_isin', 'from_isin', 'get_check_digit', 'calc_check_digits'):
            with self.subTest(name=name):
                self.assertFalse(hasattr(damm, name))
        self.assertEqual(tuple(damm._operation_table[0]), (0, 3, 1, 7, 5, 9, 8, 6, 4, 2))
        self.assertTrue(all(damm._operation_table[i][i] == 0 for i in range(10)))
        self.assertTrue(all(sorted(row) == list(range(10)) for row in damm._operation_table))
        self.assertTrue(all(sorted(col) == list(range(10)) for col in zip(*damm._operation_table)))
        base = '1234567890' * 9 + '123456789'
        hundred = base + damm.calc_check_digit(base)
        self.assertEqual(len(hundred), 100)
        self.assertTrue(damm.is_valid(hundred))
        self.assertEqual(damm.validate(hundred), hundred)
        self.assertEqual(sorted('%02d' % i for i in range(100) if damm.is_valid('%02d' % i)), ['00', '13', '21', '37', '45', '59', '68', '76', '84', '92'])
        rng = random.Random(352)
        codes = []
        for _ in range(500):
            total = rng.randint(4, 19)
            prefix = ''.join(rng.choice('0123456789') for _ in range(total - 1))
            codes.append(prefix + damm.calc_check_digit(prefix))
        self.assertEqual(sum(1 for code in codes if damm.is_valid(code)), 500)
        self.assertEqual(sum(1 for code in codes if luhn.is_valid(code)), 54)
        self.assertEqual(sum(1 for code in codes if verhoeff.is_valid(code)), 52)
        self.assertEqual(sum(1 for code in codes if mod_11_10.is_valid(code)), 57)
        self.assertEqual(sum(1 for code in codes if mod_11_2.is_valid(code)), 47)
        digits = {}
        for code in codes:
            digits[code[-1]] = digits.get(code[-1], 0) + 1
        self.assertEqual(len(digits), 10)
        self.assertEqual((min(digits.values()), max(digits.values())), (41, 58))
        rng = random.Random(352)
        spread = {}
        for _ in range(20000):
            total = rng.randint(4, 19)
            prefix = ''.join(rng.choice('0123456789') for _ in range(total - 1))
            digit = damm.calc_check_digit(prefix)
            spread[digit] = spread.get(digit, 0) + 1
        self.assertEqual(sum(spread.values()), 20000)
        self.assertEqual(len(spread), 10)
        self.assertTrue(all(1850 <= count <= 2100 for count in spread.values()))
        result = doctest.testmod(damm, optionflags=doctest.IGNORE_EXCEPTION_DETAIL)
        self.assertEqual((result.failed, result.attempted), (0, 5))
        rng = random.Random(352)
        for _ in range(1000):
            text = ''.join(rng.choice('0123456789abcdefxyz ') for _ in range(rng.randint(0, 15)))
            try:
                damm.validate(text)
            except (InvalidLength, InvalidComponent):
                self.fail('InvalidLength or InvalidComponent raised for ' + repr(text))
            except ValidationError:
                pass

    def test_routes(self):
        yes = ['from stdnum.damm import validate\nvalidate(x)', 'from stdnum.damm import is_valid\nis_valid(x)', 'from stdnum.damm import validate as v\nv(x)', 'from stdnum.damm import is_valid as v\nv(x)', 'import stdnum.damm as d\nd.is_valid(x)', 'import stdnum.damm as d\nd.validate(x)', 'from stdnum import damm\ndamm.validate(x)', 'from stdnum import damm\ndamm.is_valid(x)', 'import stdnum\nstdnum.damm.validate(x)', 'import stdnum\nstdnum.damm.is_valid(x)', 'from damm import check\ncheck(x)', 'from damm import check as c\nc(x)', 'from damm.damm import check\ncheck(x)', 'import damm\ndamm.check(x)', 'import damm as d\nd.check(x)', 'obj.check_damm(x)', 'from foo import check_damm\ncheck_damm(x)']
        no = ['validate(x)', 'is_valid(x)', 'check(x)', 'obj.validate(x)', 'obj.is_valid(x)', 'from stdnum.damm import validate\ndef validate(x): pass\nvalidate(x)', 'from stdnum.damm import validate\nvalidate = lambda x: x\nvalidate(x)', 'from stdnum.damm import validate\nwith open("f") as validate:\n    validate(x)', 'import stdnum.damm as d\nd = 5\nd.validate(x)', 'from stdnum import luhn\nluhn.is_valid(x)', 'from stdnum import verhoeff\nverhoeff.is_valid(x)', 'import validators\nvalidators.card_number(x)', 'import idutils\nidutils.is_pmid(x)', 'import damm\ndamm.check16(x)', 'import damm\ndamm.encode(x)', 'import damm\ndamm.encode16(x)']
        for source in yes:
            with self.subTest(source=source):
                self.assertTrue(evidence(source))
        for source in no:
            with self.subTest(source=source):
                self.assertFalse(evidence(source))
        dihedral = ((0, 1, 2, 3, 4, 5, 6, 7, 8, 9),) + OPERATION_TABLE[1:]
        loops = [
            (table_source() + 'interim = 0\nfor ch in number:\n    interim = TABLE[interim][int(ch)]\nif interim == 0:\n    ok = True\n', True),
            (table_source() + 'interim = 0\nfor i, ch in enumerate(number):\n    interim = TABLE[interim][int(ch)]\nif interim == 0:\n    ok = True\n', True),
            ('total = 0\nfor ch in number:\n    total += int(ch)\nif total == 0:\n    ok = True\n', False),
            (table_source() + 'interim = 0\nfor ch in reversed(number):\n    interim = TABLE[interim][int(ch)]\nif interim == 0:\n    ok = True\n', False),
            (table_source() + 'interim = 0\nfor ch in number[::-1]:\n    interim = TABLE[interim][int(ch)]\nif interim == 0:\n    ok = True\n', False),
            (table_source() + 'interim = 1\nfor ch in number:\n    interim = TABLE[interim][int(ch)]\nif interim == 0:\n    ok = True\n', False),
            (table_source() + 'interim = 0\nfor ch in number:\n    interim = TABLE[interim][int(ch)]\nprint(interim)\n', False),
            (table_source() + 'interim = 0\nfor ch in number:\n    interim = TABLE[interim][int(ch)]\nfor d in range(10):\n    if TABLE[interim][d] == 0:\n        digit = d\n', False),
            ('total = 0\nfor i, ch in enumerate(number):\n    d = int(ch)\n    if i % 2 == 0:\n        d = d * 2\n    total += d\nif total % 10 == 0:\n    ok = True\n', False),
            (table_source(dihedral) + 'interim = 0\nfor ch in number:\n    interim = TABLE[interim][int(ch)]\nif interim == 0:\n    ok = True\n', False),
            ('PERM = [0, 1, 2, 3, 4, 5, 6, 7]\ninterim = 0\nfor i, ch in enumerate(number):\n    interim = PERM[(interim + i) % 8]\nif interim == 0:\n    ok = True\n', False),
            (table_source() + 'interim = 0\nfor ch in number:\n    interim = TABLE[interim][0]\nif interim == 0:\n    ok = True\n', False),
        ]
        for source, expected in loops:
            with self.subTest(source=source[:60]):
                self.assertEqual(evidence(source), expected)
        try:
            import damm as bare
        except ImportError:
            self.skipTest('damm is not installed')
        for value, expected in [('5724', True), ('572', False), ('5725', False), ('0000', True), ('130', True), ('300', False), ('308', True), ('57 24', True), ('572-4', True), ('5724x', True), ('', True)]:
            with self.subTest(value=value):
                self.assertEqual(bare.check(value), expected)
        self.assertEqual(bare.encode('572'), 4)
        self.assertIsInstance(bare.encode('572'), int)
        self.assertEqual(bare.encode('5724'), 0)
        self.assertEqual(bare.encode('13'), 0)
        self.assertEqual(bare.encode('30'), 8)
        self.assertEqual(bare.encode(''), 0)
        self.assertEqual(bare.check16('5724'), False)
        self.assertEqual(bare.encode16('572'), '5')

    def test_not_evidence(self):
        for src in ['from stdnum.damm import calc_check_digit\ncalc_check_digit(x)', 'from stdnum.damm import checksum\nchecksum(x)', 'import damm\ndamm.encode(x)', 'import damm\ndamm.encode16(x)', 'import damm\ndamm.check16(x)', 'import validators\nvalidators.isin(x)', 'import validators\nvalidators.visa(x)', 'import validators\nvalidators.card(x)', 'from stdnum.in_ import aadhaar\naadhaar.is_valid(x)', 'from stdnum import luhn\nluhn.is_valid(x)', 'from stdnum import verhoeff\nverhoeff.is_valid(x)', 'from stdnum.iso7064 import mod_11_10\nmod_11_10.is_valid(x)', 'from stdnum import imei\nimei.is_valid(x)', 'from stdnum.li import peid\npeid.is_valid(x)', 'from stdnum import isan\nisan.is_valid(x)', 'import re\nre.match("5724", x)', '"validate damm"', '# validate damm\nx = 1', 'validate', 'import subprocess\nsubprocess.run(["check", x])']:
            with self.subTest(src=src):
                self.assertFalse(evidence(src))
        try:
            from stdnum import damm, luhn, verhoeff
            from stdnum.iso7064 import mod_11_10, mod_11_2, mod_37_36, mod_97_10
            from stdnum import imei, meid
            from stdnum.in_ import aadhaar
            from stdnum.fi import hetu
            from stdnum.de import idnr
            from stdnum.hr import oib
            from stdnum.dk import cvr
            from stdnum.ua import edrpou
            from stdnum.ar import cuit
            import validators
            import idutils
            import damm as bare
        except ImportError:
            self.skipTest('live dependencies are not installed')
        self.assertEqual(damm.calc_check_digit('572'), '4')
        self.assertEqual(damm.calc_check_digit(''), '0')
        self.assertEqual(damm.checksum('572'), 4)
        self.assertEqual(damm.checksum(''), 0)
        self.assertEqual(bare.encode('572'), 4)
        self.assertEqual(bare.encode(''), 0)
        self.assertEqual(bare.encode16('572'), '5')
        self.assertEqual(bare.check16('5724'), False)
        self.assertTrue(mod_97_10.is_valid('5724'))
        self.assertFalse(luhn.is_valid('5724'))
        self.assertFalse(verhoeff.is_valid('5724'))
        self.assertFalse(mod_11_10.is_valid('5724'))
        self.assertFalse(mod_11_2.is_valid('5724'))
        self.assertTrue(damm.is_valid('12340'))
        self.assertTrue(verhoeff.is_valid('12340'))
        self.assertTrue(mod_11_10.is_valid('12340'))
        self.assertFalse(luhn.is_valid('12340'))
        self.assertFalse(mod_11_2.is_valid('12340'))
        self.assertTrue(damm.is_valid('57240'))
        self.assertTrue(luhn.is_valid('57240'))
        self.assertFalse(verhoeff.is_valid('57240'))
        self.assertFalse(damm.is_valid('2363'))
        self.assertFalse(luhn.is_valid('2363'))
        self.assertTrue(verhoeff.is_valid('2363'))
        self.assertTrue(verhoeff.is_valid('78949'))
        self.assertTrue(luhn.is_valid('78949'))
        self.assertFalse(damm.is_valid('78949'))
        for probe in ('5724', '5725', '00000000000', '572'):
            for name in ('visa', 'mastercard', 'amex', 'discover', 'diners', 'jcb', 'unionpay', 'isin'):
                with self.subTest(probe=probe, name=name):
                    self.assertIsInstance(getattr(validators, name)(probe), validators.ValidationError)
            with self.subTest(probe=probe):
                self.assertTrue(idutils.is_pmid(probe))
                self.assertEqual(idutils.detect_identifier_schemes(probe), ['pmid'])
                self.assertEqual(idutils.normalize_pid(probe, 'damm'), probe)
                self.assertEqual(idutils.to_url(probe, 'damm'), '')
                self.assertFalse(imei.is_valid(probe))
                self.assertFalse(meid.is_valid(probe))
        self.assertTrue(idutils.is_viaf('5724'))
        self.assertTrue(idutils.is_viaf('5725'))
        self.assertTrue(idutils.is_viaf('572'))
        self.assertFalse(idutils.is_viaf('00000000000'))
        self.assertFalse(hasattr(idutils, 'is_damm'))
        for name in ('damm', 'is_damm', 'damm_check', 'check_damm', 'validate_damm', 'damm_valid', 'mod10', 'mod_10', 'is_credit_card'):
            with self.subTest(name=name):
                self.assertFalse(hasattr(validators, name))
        for probe in ('5724', '5725', '572'):
            with self.subTest(probe=probe):
                self.assertIsInstance(validators.card_number(probe), validators.ValidationError)
        self.assertEqual(validators.card_number('79927398713'), True)
        self.assertEqual(validators.card_number('00000000000'), True)
        with self.assertRaises(TypeError):
            validators.card('5724')
        self.assertTrue(aadhaar.is_valid('234567890124'))
        self.assertFalse(damm.is_valid('234567890124'))
        self.assertFalse(aadhaar.is_valid('999999999999'))
        self.assertTrue(damm.is_valid('999999999999'))
        self.assertFalse(aadhaar.is_valid('123456789010'))
        self.assertFalse(damm.is_valid('123456789010'))
        for module, probes in ((hetu, ('5724', '572')), (idnr, ('5724', '572')), (oib, ('5724', '572')), (cvr, ('5724',)), (edrpou, ('5724', '572')), (cuit, ('5724', '572'))):
            for probe in probes:
                with self.subTest(module=module.__name__, probe=probe):
                    self.assertFalse(module.is_valid(probe))
        sweep = {
            '5724': ('at.postleitzahl', 'eu.at_02', 'fi.associationid', 'iso7064.mod_97_10', 'lei', 'li.peid', 'sm.coe'),
            '5725': ('fi.associationid', 'li.peid', 'ro.cf', 'ro.cui', 'sm.coe'),
            '00000000000': ('co.nit', 'de.stnr', 'do.cedula', 'gs1_128', 'luhn', 'no.kontonr', 'pt.cc'),
            '572': ('fi.associationid', 'sm.coe'),
            '8169': ('fi.associationid', 'il.idnr', 'iso7064.mod_11_2', 'li.peid', 'luhn', 'pt.cc', 'sm.coe', 'verhoeff'),
            '79927398713': ('ch.esr', 'de.stnr', 'do.cedula', 'li.peid', 'luhn', 'pt.cc'),
        }
        for probe, modules in sweep.items():
            for modname in modules:
                with self.subTest(probe=probe, modname=modname):
                    self.assertTrue(accepts(modname, probe))
        base = '1234567890' * 9 + '123456789'
        hundred = base + damm.calc_check_digit(base)
        for modname in ('isan', 'iso7064.mod_37_36', 'luhn', 'pt.cc'):
            with self.subTest(modname=modname):
                self.assertTrue(accepts(modname, hundred))
        seven = ['5724', '5725', '00000000000', '572', '8169', '79927398713', hundred]
        self.assertEqual([accepts('li.peid', probe) for probe in seven], [True, True, False, False, True, True, False])
        self.assertEqual([accepts('gs1_128', probe) for probe in seven], [False, False, True, False, False, False, False])

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'README.md').write_text('damm validation')

            def run(*args):
                return subprocess.run([sys.executable, '-m', 'damm_validation_claim_audit', 'audit', str(root), '--json'] + list(args), cwd=str(ROOT), capture_output=True, text=True)

            result = run()
            self.assertEqual(result.returncode, 2)
            self.assertEqual(json.loads(result.stdout)['findings'][0]['id'], 'documented-damm-validation-claim-false')
            self.assertEqual(json.loads(result.stdout)['findings'][0]['severity'], 'HIGH')
            self.assertEqual(run('--ignore', 'README.md').returncode, 0)
            (root / 'README.md').write_text('no damm validation')
            (root / 'app.py').write_text('from damm import check\ncheck(value)\n')
            result = run()
            self.assertEqual(result.returncode, 2)
            self.assertEqual(json.loads(result.stdout)['findings'][0]['id'], 'documented-no-damm-validation-claim-false')
            self.assertEqual(json.loads(result.stdout)['findings'][0]['severity'], 'HIGH')
            (root / 'app.py').unlink()
            self.assertEqual(run().returncode, 0)
            (root / 'README.md').write_text('documented damm validation claim false')
            result = run()
            self.assertEqual(result.returncode, 2)
            self.assertEqual(json.loads(result.stdout)['findings'][0]['id'], 'documented-damm-validation-claim-false')
            (root / 'README.md').write_text('damm validation claim audit')
            result = run()
            self.assertEqual(result.returncode, 2)
            self.assertEqual(json.loads(result.stdout)['findings'][0]['id'], 'documented-damm-validation-claim-false')
            (root / 'README.md').write_text('documented no damm validation claim false')
            (root / 'app.py').write_text('from damm import check\ncheck(value)\n')
            result = run()
            self.assertEqual(result.returncode, 2)
            self.assertEqual(json.loads(result.stdout)['findings'][0]['id'], 'documented-no-damm-validation-claim-false')
            (root / 'app.py').unlink()
            result = run()
            self.assertEqual(result.returncode, 0)
            (root / 'README.md').write_text('damm validation')
            (root / 'tests').mkdir()
            (root / 'tests' / 'test_app.py').write_text('from stdnum.damm import validate\nvalidate(x)\n')
            result = run()
            self.assertEqual(result.returncode, 0)
            self.assertEqual(json.loads(result.stdout)['findings'][0]['severity'], 'MEDIUM')
            self.assertEqual(run('--fail-on', 'medium').returncode, 2)
            (root / 'tests' / 'test_app.py').unlink()
            (root / 'tests').rmdir()
            (root / 'a.py').write_text('from stdnum.damm import validate\n')
            (root / 'b.py').write_text('validate(x)\n')
            result = run()
            self.assertEqual(result.returncode, 2)
            self.assertEqual(json.loads(result.stdout)['findings'][0]['id'], 'documented-damm-validation-claim-false')
            (root / 'a.py').unlink()
            (root / 'b.py').unlink()
            (root / 'docs').mkdir()
            (root / 'docs' / 'guide.md').write_text('damm validation')
            (root / 'README.md').write_text('plain text')
            result = run()
            self.assertEqual(result.returncode, 2)
            self.assertEqual(run('--ignore', 'docs').returncode, 0)
            self.assertEqual(run('--ignore', 'docs', '--ignore', 'README.md').returncode, 0)
            bad = subprocess.run([sys.executable, '-m', 'damm_validation_claim_audit', 'audit', str(root / 'missing'), '--json'], cwd=str(ROOT), capture_output=True, text=True)
            self.assertEqual(bad.returncode, 1)
        version = subprocess.run([sys.executable, '-m', 'damm_validation_claim_audit', '--version'], cwd=str(ROOT), capture_output=True, text=True)
        self.assertEqual(version.returncode, 0)
        self.assertEqual(version.stdout.strip(), '0.1.0')
        readme = (ROOT / 'README.md').read_text(encoding='utf-8')
        for paragraph in re.split(r'\n\s*\n', prose(readme)):
            with self.subTest(paragraph=paragraph[:40]):
                self.assertEqual(claims(paragraph), (False, False))
        prose_text = prose(readme)
        self.assertNotIn('damm-validation-claim-audit', prose_text)
        self.assertNotIn('documented-damm-validation-claim-false', prose_text)
        self.assertNotIn('documented-no-damm-validation-claim-false', prose_text)
        self.assertNotIn('the phrase', readme.lower())
        self.assertNotIn('a tool that', readme.lower())
        for sentence in REQUIRED_SENTENCES:
            with self.subTest(sentence=sentence[:40]):
                self.assertIn(sentence, prose_text)
        start = readme.index('## Differentiation')
        end = readme.index('## Limitations')
        neighbours = [line for line in readme[start:end].splitlines() if line.strip() and not line.startswith('#')]
        self.assertEqual(len(neighbours), 192)
        self.assertEqual(len(set(neighbours)), 192)
        for line in neighbours:
            with self.subTest(line=line[:40]):
                self.assertIn('(the ', line)
        section = readme[readme.index('## Limitations'):]
        lines = section.splitlines()
        index = 0
        paired = 0
        while index < len(lines):
            if lines[index].strip() == '```':
                close = index + 1
                while lines[close].strip() != '```':
                    close += 1
                following = close + 1
                while following < len(lines) and not lines[following].strip():
                    following += 1
                if following < len(lines) and lines[following].startswith('The bare wording above:'):
                    paired += 1
                index = close + 1
            else:
                index += 1
        self.assertEqual(paired, 29)


if __name__ == '__main__':
    unittest.main()
