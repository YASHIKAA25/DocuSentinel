import json
import unittest
from unittest.mock import MagicMock, patch
from uuid import uuid4

from core.security import Principal
from schemas.search import Citation, SearchResponse, SearchResult
from services.llm import LLMResult
from services.rag_service import GroundedRAGService


class GroundedRAGTests(unittest.TestCase):
    @patch("services.rag_service.get_settings")
    @patch("services.rag_service.LLMProvider.chat")
    @patch("services.rag_service.SearchService.search")
    def test_rrf_rank_score_is_not_compared_to_embedding_threshold(
        self, search_mock, chat_mock, settings_mock
    ):
        chunk_id = uuid4()
        citation = Citation(
            chunk_id=chunk_id,
            document_id=uuid4(),
            document_title="Synthetic agreement",
            version=1,
            excerpt="Either party may terminate with 15 days written notice.",
            score=round(2 / 61, 4),
        )
        search_mock.return_value = SearchResponse(
            query="termination notice",
            results=[SearchResult(
                citation=citation,
                keyword_score=1.0,
                semantic_score=0.6,
                fused_score=2 / 61,
                match_reason="keyword and semantic match",
            )],
            retrieval_mode="hybrid_rrf",
            latency_ms=1.0,
        )
        chat_mock.return_value = LLMResult(
            text=json.dumps({
                "answer": "The agreement requires 15 days written notice.",
                "confidence": 0.9,
                "insufficient_evidence": False,
                "citation_ids": [str(chunk_id)],
            }),
            model="test-model",
            latency_ms=2.0,
            demo_mode=False,
        )
        settings_mock.return_value = MagicMock(retrieval_min_score=0.035)

        answer = GroundedRAGService.answer_question(
            db=MagicMock(),
            query="What is the termination notice?",
            principal=Principal("user", "user@example.test", str(uuid4()), str(uuid4()), "VIEWER"),
        )

        self.assertFalse(answer.insufficient_evidence)
        self.assertEqual(answer.citations[0].chunk_id, chunk_id)
        chat_mock.assert_called_once()


if __name__ == "__main__":
    unittest.main()
