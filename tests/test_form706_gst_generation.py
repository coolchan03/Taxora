"""GST generation assignment and skip persons (taxora/form706_gst_generation.py), from the i706 (Rev. 9-2025)
rules and examples."""
import unittest

from taxora.form706_gst_generation import generation, is_skip_person, trust_is_skip_person

CHILD = {"kind": "family", "generations_from_grandparent": 3}
GRANDCHILD = {"kind": "family", "generations_from_grandparent": 4}


class GenerationTests(unittest.TestCase):
    def test_family_lines(self):
        self.assertEqual([generation(p) for p in (CHILD, GRANDCHILD)], [1, 2])
        niece = {"kind": "family", "generations_from_grandparent": 3}
        grandniece = {"kind": "family", "generations_from_grandparent": 4}
        self.assertEqual((is_skip_person(niece), is_skip_person(grandniece)), (False, True))
        self.assertEqual(generation({"kind": "married_to", "married_to_generation": 2}), 2)
        self.assertEqual(generation({"kind": "spouse"}), 0)
        self.assertFalse(is_skip_person({"kind": "charity"}))

    def test_birth_date_bands(self):
        b = "1950-03-01"
        cases = {"1962-09-01": 0, "1962-09-02": 1, "1987-09-01": 1, "1987-09-02": 2, "2012-09-01": 2,
                 "2012-09-02": 3, "1940-01-01": 0}
        for birth, gen in cases.items():
            with self.subTest(birth=birth):
                self.assertEqual(generation({"kind": "unrelated", "birth_date": birth}, transferor_birth=b), gen)

    def test_predeceased_parent(self):
        # A grandchild whose parent (the transferor's child) died first moves up to generation 1.
        g = dict(GRANDCHILD, predeceased_parent={"lineal_descendant_of_transferor": True,
                                                 "transferor_has_living_descendants": True,
                                                 "youngest_living_ancestor_generation": None})
        self.assertEqual(generation(g), 1)
        # A grandniece moves up only when the transferor has no living lineal descendants.
        gn = {"kind": "family", "generations_from_grandparent": 4,
              "predeceased_parent": {"lineal_descendant_of_transferor": False,
                                     "transferor_has_living_descendants": True,
                                     "youngest_living_ancestor_generation": None}}
        self.assertEqual(generation(gn), 2)
        gn["predeceased_parent"]["transferor_has_living_descendants"] = False
        self.assertEqual(generation(gn), 1)

    def test_audit_cases(self):
        # A spouse is always in the transferor's generation; the birth-date rule is only for the unplaced.
        with self.assertRaises(ValueError):
            generation({"kind": "spouse", "birth_date": "1995-01-01"}, transferor_birth="1950-01-01")
        # A step-grandchild (spouse's grandchild) whose parent died first also moves up (section 2651(e)(1)).
        sg = {"kind": "spouse_family", "generations_from_grandparent": 4,
              "predeceased_parent": {"lineal_descendant_of_transferor": True,
                                     "transferor_has_living_descendants": True,
                                     "youngest_living_ancestor_generation": None}}
        self.assertEqual(generation(sg), 1)

    def test_trusts(self):
        # i706 example 1: a life estate to a child with remainder to grandchildren is not a skip person.
        self.assertFalse(trust_is_skip_person(interest_holders=[CHILD], future_beneficiaries=[GRANDCHILD]))
        self.assertTrue(trust_is_skip_person(interest_holders=[GRANDCHILD]))
        self.assertTrue(trust_is_skip_person(interest_holders=[], future_beneficiaries=[GRANDCHILD]))
        self.assertFalse(trust_is_skip_person(interest_holders=[GRANDCHILD], charitable_remainder=True))


if __name__ == "__main__":
    unittest.main()
