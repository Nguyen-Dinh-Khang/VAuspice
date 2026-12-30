"""
File: router.py
Công dụng: [Người 5 - UI 3] Semantic Tool Router — lọc Top-K tool bằng Cosine Similarity trên FinanceToolVectors.
Phạm vi sử dụng: Tầng agent/ (nhận câu hỏi người dùng -> trả về Top-K ToolDefinition cho Orchestrator).
"""

import math
from typing import Any, Callable

import agent.tools  # noqa: F401 - đảm bảo ToolRegistry đã được nạp đủ các *_tools.py
from agent.registry import ToolDefinition, ToolRegistry
from ai.embedder import embed_text
from storage import vector_store_repo

DEFAULT_TOP_K = 3
DEFAULT_MIN_SCORE = 0.2

# Cache vector tool trong RAM để tái sử dụng trên warm container của AWS Lambda (20-50 tool).
_cached_vectors: list[dict[str, Any]] | None = None


def cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    """Tính Cosine Similarity giữa 2 vector số thực.

    Args:
        vec_a: Vector thứ nhất.
        vec_b: Vector thứ hai.
    Returns:
        Điểm tương đồng trong [-1.0, 1.0]; trả 0.0 nếu vector rỗng hoặc độ dài bằng 0.
    """
    if not vec_a or not vec_b or len(vec_a) != len(vec_b):
        return 0.0
    dot = sum(a * b for a, b in zip(vec_a, vec_b))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def _load_tool_vectors(refresh_cache: bool = False) -> list[dict[str, Any]]:
    global _cached_vectors
    if _cached_vectors is None or refresh_cache:
        _cached_vectors = vector_store_repo.list_tool_vectors()
    return _cached_vectors


def route_tools(
    query: str,
    *,
    top_k: int = DEFAULT_TOP_K,
    min_score: float = DEFAULT_MIN_SCORE,
    embed_fn: Callable[[str], list[float]] | None = None,
    vectors: list[dict[str, Any]] | None = None,
    refresh_cache: bool = False,
) -> list[ToolDefinition]:
    """Định tuyến câu hỏi người dùng tới Top-K Agent Tool phù hợp nhất.

    Args:
        query: Câu hỏi gốc của người dùng (hoặc sub-query từ Orchestrator).
        top_k: Số lượng tool tối đa trả về (mặc định 3).
        min_score: Ngưỡng Cosine Similarity tối thiểu (dưới ngưỡng sẽ loại bỏ để tránh tool rác).
        embed_fn: Hàm embed tùy chọn (dùng để mock trong unit test).
        vectors: Danh sách vector tool tùy chọn (dùng để mock trong unit test).
        refresh_cache: True để buộc đọc lại từ DynamoDB thay vì dùng cache RAM.
    Returns:
        Danh sách ToolDefinition được sắp xếp giảm dần theo điểm tương đồng.
    """
    cleaned = query.strip()
    if not cleaned or top_k <= 0:
        return []

    embedder = embed_fn if embed_fn is not None else embed_text
    query_vector = embedder(cleaned)
    tool_vectors = vectors if vectors is not None else _load_tool_vectors(refresh_cache)

    scored: list[tuple[float, ToolDefinition]] = []
    for record in tool_vectors:
        tool_name = record.get("tool_name")
        if not isinstance(tool_name, str):
            continue
        tool_def = ToolRegistry.get(tool_name)
        if tool_def is None:
            continue
        score = cosine_similarity(query_vector, record.get("embedding", []))
        if score >= min_score:
            scored.append((score, tool_def))

    scored.sort(key=lambda item: item[0], reverse=True)
    return [tool_def for _score, tool_def in scored[:top_k]]
