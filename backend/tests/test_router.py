"""
File: test_router.py
Công dụng: Unit test (TDD) cho agent/router.py (Dense Retrieval, Top-K, min_score & Recall@K).
Phạm vi sử dụng: Kiểm thử Giai đoạn 3.5 (mock embed_text & vector_store_repo, không gọi AWS thật).
"""

import pytest

import agent.tools  # noqa: F401 - kích hoạt auto-discovery 4 tool
from agent import router


FAKE_TOOL_VECTORS = [
    {"tool_name": "fetch_transactions", "embedding": [1.0, 0.0, 0.0, 0.0]},
    {"tool_name": "summarize_by_category", "embedding": [0.0, 1.0, 0.0, 0.0]},
    {"tool_name": "compare_months", "embedding": [0.0, 0.0, 1.0, 0.0]},
    {"tool_name": "get_savings_summary", "embedding": [0.0, 0.0, 0.0, 1.0]},
]


class TestCosineSimilarity:
    """Kiểm thử hàm cosine_similarity."""

    def test_identical_vectors_return_one(self) -> None:
        assert router.cosine_similarity([1.0, 0.0], [1.0, 0.0]) == pytest.approx(1.0)

    def test_orthogonal_vectors_return_zero(self) -> None:
        assert router.cosine_similarity([1.0, 0.0], [0.0, 1.0]) == pytest.approx(0.0)

    def test_zero_or_empty_vector_returns_zero(self) -> None:
        assert router.cosine_similarity([0.0, 0.0], [1.0, 0.0]) == 0.0
        assert router.cosine_similarity([], []) == 0.0


class TestRouteTools:
    """Kiểm thử Semantic Tool Routing (Top-K & ngưỡng min_score)."""

    def test_returns_top_k_sorted_by_similarity_desc(self) -> None:
        selected = router.route_tools(
            query="so sánh chi tiêu tháng 10 và 11",
            top_k=2,
            min_score=0.2,
            embed_fn=lambda _q: [0.1, 0.3, 0.95, 0.0],
            vectors=FAKE_TOOL_VECTORS,
        )

        names = [tool.name for tool in selected]
        assert names == ["compare_months", "summarize_by_category"]

    def test_returns_empty_list_when_below_min_score(self) -> None:
        selected = router.route_tools(
            query="thời tiết hôm nay thế nào?",
            top_k=3,
            min_score=0.6,
            embed_fn=lambda _q: [0.05, 0.05, 0.05, 0.05],
            vectors=FAKE_TOOL_VECTORS,
        )

        assert selected == []

    def test_blank_query_returns_empty_without_embedding(self) -> None:
        called = False

        def _fake_embed(_q: str) -> list[float]:
            nonlocal called
            called = True
            return [1.0, 0.0, 0.0, 0.0]

        selected = router.route_tools("   ", embed_fn=_fake_embed, vectors=FAKE_TOOL_VECTORS)

        assert selected == []
        assert called is False

    def test_recall_at_k_on_sample_golden_queries(self) -> None:
        golden_cases = [
            ("cho tôi xem các khoản chi ngày hôm qua", [0.95, 0.1, 0.0, 0.0], "fetch_transactions"),
            ("tiền ăn uống chiếm bao nhiêu %", [0.1, 0.95, 0.0, 0.0], "summarize_by_category"),
            ("tháng này tiêu nhiều hơn tháng trước không", [0.0, 0.2, 0.95, 0.0], "compare_months"),
            ("tôi đã tiết kiệm được bao nhiêu rồi", [0.0, 0.0, 0.1, 0.95], "get_savings_summary"),
        ]
        hits = 0
        for query, query_vec, expected_tool in golden_cases:
            selected = router.route_tools(
                query=query,
                top_k=2,
                min_score=0.2,
                embed_fn=lambda _q, v=query_vec: v,
                vectors=FAKE_TOOL_VECTORS,
            )
            if expected_tool in {tool.name for tool in selected}:
                hits += 1

        recall_at_2 = hits / len(golden_cases)
        assert recall_at_2 == 1.0
