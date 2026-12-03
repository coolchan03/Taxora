"""Synthetic arithmetic and structural tests; NOT tax-law tests."""
import unittest
import json
from dataclasses import FrozenInstanceError
from decimal import Decimal

from rule_registry import (CalculationError, Coverage, CoverageError, Evidence,
                           MissingInputs, Registry, RegistryError, Rule,
                           RulePack, Scope, Status)

SCOPE = Scope(2025, 'US-FED', '1120S')
# Reserved .invalid domain: fixture only, never a real tax authority.
EVIDENCE = Evidence('https://example.invalid/synthetic', 'arithmetic fixture', 'test_diamond')


def covered(form='SYNTHETIC', outputs=('total',)):
    return Coverage(form, Status.VERIFIED, outputs, (EVIDENCE,))


def pack(rules=None, coverage=None, scope=SCOPE, revision='r1'):
    if rules is None:
        rules = [Rule('total', ('left', 'right'), lambda d: d['left'] + d['right']),
                 Rule('right', ('base',), lambda d: d['base'] - 25),
                 Rule('base'), Rule('left', ('base',), lambda d: d['base'] + 100),
                 Rule('unused')]
    if coverage is None:
        coverage = [covered()]
    return RulePack(scope, revision, rules, coverage)


class GraphTests(unittest.TestCase):
    def test_diamond(self):
        result = pack().calculate(['SYNTHETIC'], {'base': 1000})
        self.assertEqual(result.outputs['total'], 2075)
        self.assertEqual(list(result.trace), ['base', 'left', 'right', 'total'])
        self.assertEqual(result.scope, SCOPE)
        self.assertEqual(result.revision, 'r1')

    def test_permutation_deterministic(self):
        first = pack()
        second = pack(list(reversed(tuple(first.rules.values()))))
        self.assertEqual(first.plan(['SYNTHETIC']), second.plan(['SYNTHETIC']))

    def test_union_evaluates_shared_rule_once(self):
        calls = []
        def f(d):
            calls.append(d['base'])
            return d['base']
        p = pack([Rule('base'), Rule('total', ('base',), f)],
                 [covered('A'), covered('B')])
        self.assertEqual(p.calculate(['B', 'A'], {'base': 5}).forms, ('A', 'B'))
        self.assertEqual(calls, [5])

    def test_exact_large_and_negative_cents(self):
        for base in (-10**30, 0, 10**30):
            self.assertEqual(pack().calculate(['SYNTHETIC'], {'base': base}).outputs['total'],
                             2*base+75)

    def test_missing_explicit_zero(self):
        with self.assertRaises(MissingInputs) as cm:
            pack().calculate(['SYNTHETIC'], {})
        self.assertEqual(cm.exception.names, ('base',))
        self.assertEqual(pack().calculate(['SYNTHETIC'], {'base': 0}).outputs['total'], 75)

    def test_multiple_missing_sorted(self):
        p = pack([Rule('z'), Rule('a'), Rule('total', ('z', 'a'), lambda d: 0)])
        with self.assertRaises(MissingInputs) as cm:
            p.calculate(['SYNTHETIC'], {})
        self.assertEqual(cm.exception.names, ('a', 'z'))

    def test_unknown_dependency(self):
        with self.assertRaisesRegex(RegistryError, 'unknown dependency'):
            pack([Rule('total', ('absent',), lambda d: 0)])

    def test_self_cycle(self):
        with self.assertRaisesRegex(RegistryError, 'Cyclic'):
            pack([Rule('total', ('total',), lambda d: 0)])

    def test_disconnected_cycle_rejected(self):
        with self.assertRaisesRegex(RegistryError, 'Cyclic'):
            pack([Rule('total', (), lambda d: 0), Rule('a', ('b',), lambda d: 0),
                  Rule('b', ('a',), lambda d: 0)])

    def test_deep_graph_nonrecursive(self):
        rules = [Rule('n0')]
        for i in range(1, 2001):
            prev = f'n{i-1}'
            rules.append(Rule(f'n{i}', (prev,), lambda d, p=prev: d[p]+1))
        p = pack(rules, [covered(outputs=('n2000',))])
        self.assertEqual(p.calculate(['SYNTHETIC'], {'n0': 0}).outputs['n2000'], 2000)

    def test_duplicate_node_and_dependency(self):
        with self.assertRaisesRegex(RegistryError, 'Duplicate Rule'):
            pack([Rule('total'), Rule('total')])
        with self.assertRaisesRegex(RegistryError, 'Duplicate dependency'):
            Rule('total', ('base', 'base'), lambda d: 0)

    def test_unknown_output_and_raw_input_output(self):
        for rules, msg in [([], 'unknown output'), ([Rule('total')], 'must be calculated')]:
            with self.assertRaisesRegex(RegistryError, msg):
                pack(rules)

    def test_no_float_or_coercion(self):
        for bad in (1.5, True, '100', Decimal('100'), None):
            with self.subTest(bad=bad), self.assertRaises(CalculationError):
                pack().calculate(['SYNTHETIC'], {'base': bad})
        with self.assertRaises(CalculationError):
            pack([Rule('total', (), lambda d: 1.5)]).calculate(['SYNTHETIC'], {})

    def test_no_override_or_unknown_input(self):
        for key in ('total', 'typo'):
            with self.assertRaises(CalculationError):
                pack().calculate(['SYNTHETIC'], {'base': 0, key: 1})

    def test_hidden_dependency_fails(self):
        p = pack([Rule('base'), Rule('unused'), Rule('total', ('base',), lambda d: d['unused'])])
        with self.assertRaisesRegex(CalculationError, 'total: KeyError'):
            p.calculate(['SYNTHETIC'], {'base': 0, 'unused': 9})

    def test_formula_cannot_mutate_inputs(self):
        def f(d):
            d['base'] = 1
            return 0
        p = pack([Rule('base'), Rule('total', ('base',), f)])
        with self.assertRaisesRegex(CalculationError, 'TypeError'):
            p.calculate(['SYNTHETIC'], {'base': 0})

    def test_result_and_metadata_are_read_only(self):
        p = pack()
        r = p.calculate(['SYNTHETIC'], {'base': 0})
        for mapping in (p.rules, p.coverage, r.outputs, r.trace):
            with self.assertRaises(TypeError):
                mapping['new'] = 1
        with self.assertRaises(FrozenInstanceError):
            p.revision = 'other'


class CoverageTests(unittest.TestCase):
    def test_fail_closed_for_unverified_and_unknown(self):
        p = pack(coverage=[covered(), Coverage('P', Status.PARTIAL, ('total',), limitation='gap'),
                           Coverage('U', Status.UNIMPLEMENTED, limitation='no rules')])
        for name in ('P', 'U', 'UNKNOWN'):
            with self.subTest(name=name), self.assertRaises(CoverageError):
                p.calculate(['SYNTHETIC', name], {'base': 1})

    def test_partial_request_never_runs_verified_form(self):
        calls = []
        p = pack([Rule('total', (), lambda d: calls.append(1) or 0)],
                 [covered(), Coverage('P', Status.PARTIAL, limitation='gap')])
        with self.assertRaises(CoverageError):
            p.calculate(['SYNTHETIC', 'P'], {})
        self.assertEqual(calls, [])

    def test_metadata_requires_evidence_and_limitations(self):
        for args in [('A', Status.VERIFIED, ('total',)), ('A', Status.PARTIAL),
                     ('A', Status.UNIMPLEMENTED, ('total',))]:
            with self.assertRaises(RegistryError):
                Coverage(*args)
        with self.assertRaises(RegistryError):
            Evidence('http://example.invalid', 'section', 'test')

    def test_duplicate_and_empty_requests(self):
        with self.assertRaisesRegex(RegistryError, 'Duplicate Coverage'):
            pack(coverage=[covered(), covered()])
        for names in ([], ['SYNTHETIC', 'SYNTHETIC'], 'SYNTHETIC'):
            with self.assertRaises(RegistryError):
                pack().plan(names)

    def test_no_historical_fallback(self):
        r = Registry([pack()])
        for scope in (Scope(2024, 'US-FED', '1120S'), Scope(2025, 'US-TX', '1120S'),
                      Scope(2025, 'US-FED', '1065')):
            with self.assertRaises(CoverageError):
                r.get(scope, 'r1')
        with self.assertRaises(CoverageError):
            r.get(SCOPE, 'r2')

    def test_multiple_revisions_explicit(self):
        first, second = pack(), pack(revision='r2')
        r = Registry([second, first])
        self.assertIs(r.get(SCOPE, 'r1'), first)
        self.assertIs(r.get(SCOPE, 'r2'), second)
        self.assertEqual([x[1] for x in r.inventory()], ['r1', 'r2'])
        with self.assertRaises(RegistryError):
            Registry([first, first])

    def test_scope_validation(self):
        for year in (2009, 10000, True, 2025.0):
            with self.assertRaises(RegistryError):
                Scope(year, 'US-FED', '1120S')
        with self.assertRaises(RegistryError):
            Scope(2025, 'FEDERAL', '1120S')
        self.assertEqual(Scope(2010, 'US-LA/ORLEANS', '1120').year, 2010)

    def test_machine_readable_manifest(self):
        p = pack(coverage=[covered(), Coverage("P", Status.PARTIAL, limitation="gap")])
        r = Registry([p])
        manifest = json.loads(json.dumps(r.manifest()))
        package = manifest["packages"][0]
        self.assertEqual(manifest["schema_version"], 1)
        self.assertEqual(package["tax_year"], 2025)
        self.assertEqual(package["forms"][0]["status"], "partial")
        self.assertEqual(package["forms"][1]["evidence"][0]["test_id"], "test_diamond")
        self.assertEqual(Registry().manifest(), {"schema_version": 1, "packages": []})
        self.assertEqual(r.manifest(), Registry([pack(list(reversed(tuple(p.rules.values()))),
                         list(reversed(tuple(p.coverage.values()))))]).manifest())

    def test_empty_registry_reports_no_coverage(self):
        self.assertEqual(Registry().inventory(), ())
        with self.assertRaises(CoverageError):
            Registry().get(SCOPE, 'r1')


if __name__ == '__main__':
    unittest.main()
