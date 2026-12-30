"""
File: test_sync_tool_vectors.py
Công dụng: Unit test (TDD) cho storage/vector_store_repo.py và scripts/sync_tool_vectors.py.
Phạm vi sử dụng: Kiểm thử Giai đoạn 3.4 (mock DynamoDB & embed_text, không gọi AWS thật).
"""

from decimal import Decimal
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from agent.registry import ToolDefinition
from scripts import sync_tool_vectors
from storage import vector_store_repo


class TestVectorStoreRepo:
    """Kiểm thử đọc/ghi vector tool vào DynamoDB (mocked)."""

    def test_upsert_tool_vectors_converts_float_to_decimal(self) -> None:
        mock_batch = MagicMock()
        mock_table = MagicMock()
        mock_table.batch_writer.return_value.__enter__.return_value = mock_batch

        records = [
            {
                "tool_name": "compare_months",
                "tier": 2,
                "module": "agent.tools.analytics_tools",
                "description": "So sánh 2 tháng",
                "model_id": "amazon.titan-embed-text-v2:0",
                "version": 1,
                "embedding": [0.25, -0.5],
            }
        ]

        count = vector_store_repo.upsert_tool_vectors(records, table=mock_table)

        assert count == 1
        written = mock_batch.put_item.call_args.kwargs["Item"]
        assert written["tool_name"] == "compare_months"
        assert written["model_id"] == "amazon.titan-embed-text-v2:0"
        assert written["version"] == 1
        assert written["embedding"] == [Decimal("0.25"), Decimal("-0.5")]

    def test_list_tool_vectors_converts_decimal_to_float(self) -> None:
        mock_table = MagicMock()
        mock_table.scan.return_value = {
            "Items": [
                {
                    "tool_name": "compare_months",
                    "description": "So sánh 2 tháng",
                    "embedding": [Decimal("0.25"), Decimal("-0.5")],
                }
            ]
        }

        items = vector_store_repo.list_tool_vectors(table=mock_table)

        assert len(items) == 1
        assert items[0]["tool_name"] == "compare_months"
        assert items[0]["embedding"] == [0.25, -0.5]
        assert all(isinstance(v, float) for v in items[0]["embedding"])


class TestSyncToolVectorsScript:
    """Kiểm thử script sync_tool_vectors.py tái sử dụng embedder & repo."""

    def test_sync_all_tools_embeds_and_upserts(self) -> None:
        fake_tool = ToolDefinition(
            name="get_savings_summary",
            description="Xem mục tiêu tiết kiệm",
            schema={"type": "object", "properties": {}},
            tier=1,
            module="agent.tools.analytics_tools",
            handler=lambda user_id: {},
        )
        with (
            patch.object(sync_tool_vectors.ToolRegistry, "list_tools", return_value=[fake_tool]),
            patch.object(sync_tool_vectors, "embed_text", return_value=[0.5, 0.5]) as mock_embed,
            patch.object(sync_tool_vectors, "upsert_tool_vectors", return_value=1) as mock_upsert,
        ):
            synced = sync_tool_vectors.sync_all_tools(version=2)

        assert synced == 1
        mock_embed.assert_called_once_with("get_savings_summary: Xem mục tiêu tiết kiệm")
        records = mock_upsert.call_args.args[0]
        assert records[0]["tool_name"] == "get_savings_summary"
        assert records[0]["version"] == 2
        assert records[0]["embedding"] == [0.5, 0.5]
