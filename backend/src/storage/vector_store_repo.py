"""
File: vector_store_repo.py
Công dụng: [Người 1 / Người 5] Đọc/ghi vector embedding của Agent Tool trên bảng DynamoDB FinanceToolVectors.
Phạm vi sử dụng: Tầng storage/ — phục vụ scripts/sync_tool_vectors.py (offline) và agent/router.py (online).

LƯU Ý HẠ TẦNG (TODO AWS SETUP):
- Tạo bảng DynamoDB theo biến môi trường `settings.tool_vectors_table` (mặc định: FinanceToolVectors)
  với Partition Key: `tool_name` (String).
- Cấp quyền IAM: `dynamodb:BatchWriteItem` / `dynamodb:PutItem` (khi sync) và `dynamodb:Scan` (cho Lambda đọc 20-50 dòng).
"""

from decimal import Decimal
from typing import Any

import boto3

from config import settings

_table: Any = None


def _get_table() -> Any:
    global _table
    if _table is None:
        dynamodb = boto3.resource("dynamodb")
        _table = dynamodb.Table(settings.tool_vectors_table)
    return _table


def upsert_tool_vectors(
    records: list[dict[str, Any]],
    *,
    table: Any | None = None,
) -> int:
    """Ghi/cập nhật hàng loạt record vector tool vào DynamoDB (chuyển float -> Decimal).

    Args:
        records: Danh sách dict gồm tool_name, tier, module, description, model_id, version, embedding.
        table: Đối tượng boto3 Table tùy chọn (dùng để mock trong unit test).
    Returns:
        Số lượng record đã ghi.
    """
    target_table = table if table is not None else _get_table()
    with target_table.batch_writer() as batch:
        for record in records:
            item = dict(record)
            item["embedding"] = [Decimal(str(val)) for val in record["embedding"]]
            batch.put_item(Item=item)
    return len(records)


def list_tool_vectors(*, table: Any | None = None) -> list[dict[str, Any]]:
    """Đọc toàn bộ vector tool từ bảng FinanceToolVectors (chuyển Decimal -> float).

    Args:
        table: Đối tượng boto3 Table tùy chọn (dùng để mock trong unit test).
    Returns:
        Danh sách record vector tool đã sẵn sàng để tính Cosine Similarity.
    """
    target_table = table if table is not None else _get_table()
    response = target_table.scan()
    raw_items = response.get("Items", [])
    results: list[dict[str, Any]] = []
    for item in raw_items:
        converted = dict(item)
        converted["embedding"] = [float(val) for val in item.get("embedding", [])]
        results.append(converted)
    return results
