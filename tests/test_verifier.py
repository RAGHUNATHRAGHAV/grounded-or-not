import unittest

from grounded_or_not.verifier import Verdict, verify


class VerifyTests(unittest.TestCase):
    def test_supported_and_unsupported(self):
        result = verify(
            "The city opened a public library in 2020.",
            ["The city opened a public library in 2020.", "The library has a rooftop pool."],
        )
        self.assertIs(result[0].verdict, Verdict.SUPPORTED)
        self.assertIs(result[1].verdict, Verdict.NOT_SUPPORTED)
        self.assertEqual(result[1].supporting_evidence, [])

    def test_fully_supported_compound_claim(self):
        reference = "Python was created by Guido van Rossum. Python was first released in 1991."
        result = verify(reference, "Python was created by Guido van Rossum and first released in 1991.")[0]
        self.assertIs(result.verdict, Verdict.SUPPORTED)
        self.assertEqual(len(result.clauses), 2)
        self.assertTrue(all(clause.verdict is Verdict.SUPPORTED for clause in result.clauses))

    def test_partially_supported_compound_claim(self):
        result = verify(
            "Python supports object-oriented programming.",
            "Python supports object-oriented programming and was created in 1980.",
        )[0]
        self.assertIs(result.verdict, Verdict.PARTIALLY_SUPPORTED)
        self.assertEqual([c.verdict for c in result.clauses], [Verdict.SUPPORTED, Verdict.NOT_SUPPORTED])

    def test_fully_unsupported_claim(self):
        result = verify("Python is a programming language.", "Python is a database management system.")[0]
        self.assertIs(result.verdict, Verdict.NOT_SUPPORTED)
        self.assertEqual(result.supporting_evidence, [])

    def test_explicit_contradiction(self):
        result = verify("Python is not a programming language.", "Python is a programming language.")[0]
        self.assertIs(result.verdict, Verdict.CONFLICTING)

    def test_supported_evidence_is_verbatim_reference_text(self):
        reference = "Python was created by Guido van Rossum. Python was first released in 1991."
        result = verify(reference, "Python was created by Guido van Rossum and first released in 1991.")[0]
        for clause in result.clauses:
            if clause.verdict is Verdict.SUPPORTED:
                self.assertTrue(clause.supporting_evidence)
                for evidence in clause.supporting_evidence:
                    self.assertIn(evidence, reference)


if __name__ == "__main__":
    unittest.main()
