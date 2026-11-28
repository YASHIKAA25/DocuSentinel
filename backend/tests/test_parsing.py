import unittest
from services.chunking import SemanticChunker
from services.parsing import DocumentBlock, DocumentParser, ParsedDocument


class ParsingAndProvenanceTests(unittest.TestCase):
    def test_pdf_parsing_retains_physical_page_numbers(self):
        parsed = ParsedDocument(
            blocks=[
                DocumentBlock(block_type="heading", text="Section 1: Information Security", page_number=1, section_heading="Section 1"),
                DocumentBlock(block_type="paragraph", text="Policies are reviewed annually.", page_number=1, section_heading="Section 1"),
                DocumentBlock(block_type="heading", text="Section 2: Incident Response", page_number=2, section_heading="Section 2"),
                DocumentBlock(block_type="paragraph", text="Incidents are logged within 24 hours.", page_number=2, section_heading="Section 2"),
            ],
            page_count=2,
            plain_text="Section 1: Information Security\nPolicies are reviewed annually.\nSection 2: Incident Response\nIncidents are logged within 24 hours.",
        )

        chunks = SemanticChunker.chunk_document(parsed, max_characters=150)
        self.assertEqual(len(chunks), 2)
        self.assertEqual(chunks[0].page_number, 1)
        self.assertEqual(chunks[1].page_number, 2)
        self.assertIn("logged within 24 hours", chunks[1].content)

    def test_docx_parsing_does_not_invent_virtual_pages(self):
        parsed = ParsedDocument(
            blocks=[
                DocumentBlock(
                    block_type="paragraph",
                    text="Network firewalls restrict untrusted inbound traffic.",
                    page_number=None,  # No virtual page numbers
                    section_heading="Network Security",
                    structural_location="Security Architecture > Network Security • Para #3",
                )
            ],
            page_count=1,
            plain_text="Network firewalls restrict untrusted inbound traffic.",
        )

        chunks = SemanticChunker.chunk_document(parsed)
        self.assertIsNone(chunks[0].page_number)
        self.assertIn("Para #3", chunks[0].structural_location)


if __name__ == "__main__":
    unittest.main()
