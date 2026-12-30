"""
File: embedder.py
Công dụng: [Người 5 - UI 3] Đóng gói Amazon Titan Text Embeddings v2 (1024 chiều, chuẩn hóa).
Phạm vi sử dụng: Tầng ai/ — dùng chung cho scripts/sync_tool_vectors.py (offline) và agent/router.py (online).
"""

import json
from typing import Any

import boto3

from config import settings

EMBEDDING_DIMENSIONS = 1024

_bedrock_client: Any = None


def _get_bedrock_client() -> Any:
    global _bedrock_client
    if _bedrock_client is None:
        _bedrock_client = boto3.client("bedrock-runtime")
    return _bedrock_client


def embed_text(
    text: str,
    *,
    bedrock_client: Any | None = None,
    dimensions: int = EMBEDDING_DIMENSIONS,
    normalize: bool = True,
) -> list[float]:
    """Chuyển đoạn văn bản thành vector embedding qua Amazon Titan Text Embeddings v2.

    Args:
        text: Văn bản đầu vào (câu hỏi người dùng hoặc mô tả tool).
        bedrock_client: Client boto3 bedrock-runtime tùy chọn (dùng để mock trong unit test).
        dimensions: Số chiều vector đầu ra (mặc định 1024).
        normalize: Chuẩn hóa vector về độ dài 1 để Cosine Similarity = dot product.
    Returns:
        Danh sách float biểu diễn vector embedding.
    """
    cleaned = text.strip()
    if not cleaned:
        raise ValueError("text để embed không được rỗng")

    client = bedrock_client if bedrock_client is not None else _get_bedrock_client()
    body = json.dumps(
        {
            "inputText": cleaned,
            "dimensions": dimensions,
            "normalize": normalize,
        }
    )
    try:
        response = client.invoke_model(
            modelId=settings.embed_model_id,
            body=body,
        )
        payload = json.loads(response["body"].read())
    except Exception as exc:
        raise RuntimeError(f"Failed to generate embedding: {exc}") from exc

    embedding = payload.get("embedding")
    if not isinstance(embedding, list) or not embedding:
        raise RuntimeError("Failed to generate embedding: invalid response payload")
    return [float(val) for val in embedding]
