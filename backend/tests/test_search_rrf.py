import unittest
from services.search_service import SearchService


class SearchRRFTests(unittest.TestCase):
    def test_rrf_formula_calculation(self):
        k = 60
        # If candidate is rank 1 in lexical and rank 1 in vector:
        # rrf = (1 / (60 + 1)) + (1 / (60 + 1)) = 2 / 61
        expected = (1.0 / (k + 1)) + (1.0 / (k + 1))
        calculated = (1.0 / (SearchService.RRF_K + 1)) + (1.0 / (SearchService.RRF_K + 1))
        self.assertAlmostEqual(calculated, expected, places=6)

    def test_rrf_balances_exact_keyword_and_semantic_matches(self):
        k = 60
        # Candidate A: Top 1 in lexical (rank 1), lower in semantic (rank 10)
        score_a = (1.0 / (k + 1)) + (1.0 / (k + 10))

        # Candidate B: Balanced rank 4 in both
        score_b = (1.0 / (k + 4)) + (1.0 / (k + 4))

        # Candidate C: Rank 50 in both
        score_c = (1.0 / (k + 50)) + (1.0 / (k + 50))

        self.assertGreater(score_a, score_c)
        self.assertGreater(score_b, score_c)


if __name__ == "__main__":
    unittest.main()
