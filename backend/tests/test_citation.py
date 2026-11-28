import unittest
from schemas.search import Citation
from services.rag_service import GroundedRAGService


class CitationProvenanceTests(unittest.TestCase):
    def test_pdf_citation_preserves_physical_page_number(self):
        cite = Citation(
            document_title="Master Services Agreement.pdf",
            version=1,
            page=4,
            section="Termination Clause",
            structural_location="p. 4 • Section: Termination Clause",
            excerpt="Either party may terminate this agreement with 30 days written notice.",
            score=0.85,
        )
        self.assertEqual(cite.page, 4)
        self.assertIn("p. 4", cite.structural_location)

    def test_docx_citation_uses_structural_hierarchy_no_synthetic_page(self):
        cite = Citation(
            document_title="Information Security Policy.docx",
            version=2,
            page=None,  # Crucial: Never synthetic page numbers for DOCX
            section="Access Control",
            structural_location="Information Security > Access Control • Para #12",
            excerpt="Access rights to systems and data shall be granted based on the principle of least privilege.",
            score=0.91,
        )
        self.assertIsNone(cite.page)
        self.assertIn("Para #12", cite.structural_location)
        self.assertIn("Access Control", cite.structural_location)

    def test_conversational_anaphora_rewriting(self):
        history = [
            {"role": "user", "content": "What are the termination notice terms in the vendor contract?"},
            {"role": "assistant", "content": "The vendor contract requires 30 days written notice for convenience."},
        ]
        rewritten = GroundedRAGService._rewrite_query("What about the liability limits?", history)
        self.assertIn("termination notice terms", rewritten.lower())
        self.assertIn("liability limits", rewritten.lower())


if __name__ == "__main__":
    unittest.main()
