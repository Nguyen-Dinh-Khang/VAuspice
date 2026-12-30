"""
File: test_agent_tools.py
Công dụng: Unit test (TDD) kiểm tra auto-discovery, schema bảo mật và thực thi Agent Tools.
Phạm vi sử dụng: Kiểm thử Giai đoạn 3.2 (mock core.analytics_service, không gọi AWS thật).
"""

from unittest.mock import patch

import agent.tools  # noqa: F401 - kích hoạt auto-discovery mọi *_tools.py
from agent.registry import ToolRegistry
from agent.tools import analytics_tools


EXPECTED_TOOLS = {
    "fetch_transactions",
    "summarize_by_category",
    "compare_months",
    "get_savings_summary",
}


class TestToolRegistryAndSchema:
    """Kiểm thử đăng ký tự động và quy tắc JSON Schema (Chương 18.4)."""

    def test_auto_discovery_registers_all_expected_tools(self) -> None:
        registered = {tool.name for tool in ToolRegistry.list_tools()}
        assert EXPECTED_TOOLS.issubset(registered)

    def test_user_id_never_exposed_in_schema_properties(self) -> None:
        for tool in ToolRegistry.list_tools():
            props = tool.schema.get("properties", {})
            assert "user_id" not in props, f"Tool {tool.name} bị lộ user_id trong schema!"
            assert tool.description.strip(), f"Tool {tool.name} thiếu description!"
            assert tool.schema.get("type") == "object"

    def test_tool_annotations_defaults_on_registry(self) -> None:
        for tool_name in EXPECTED_TOOLS:
            tool = ToolRegistry.get(tool_name)
            assert tool is not None
            assert tool.read_only is True
            assert tool.destructive is False
            assert tool.idempotent is True
            assert tool.open_world is False


class TestAnalyticsToolsExecution:
    """Kiểm thử các tool trong analytics_tools.py chỉ gọi qua core.analytics_service."""

    def test_summarize_by_category_delegates_to_core(self) -> None:
        mock_summary = {"total_amount": 150000.0, "tx_count": 2, "categories": []}
        with patch.object(
            analytics_tools,
            "summarize_by_category_service",
            return_value=mock_summary,
        ) as mock_fn:
            result = analytics_tools.summarize_by_category_tool(
                user_id="user-1",
                start_date="2026-12-01",
                end_date="2026-12-31",
                tx_type="expense",
            )

        assert result == mock_summary
        mock_fn.assert_called_once_with(
            user_id="user-1",
            start_date="2026-12-01",
            end_date="2026-12-31",
            tx_type="expense",
        )

    def test_compare_months_delegates_to_core(self) -> None:
        mock_diff = {"month_a": {}, "month_b": {}, "diff": {"expense_delta": 1000.0}}
        with patch.object(
            analytics_tools,
            "compare_months_service",
            return_value=mock_diff,
        ) as mock_fn:
            result = analytics_tools.compare_months_tool(
                user_id="user-1",
                month_a="2026-10",
                month_b="2026-11",
            )

        assert result == mock_diff
        mock_fn.assert_called_once_with(
            user_id="user-1",
            month_a="2026-10",
            month_b="2026-11",
        )

    def test_get_savings_summary_delegates_to_core(self) -> None:
        mock_savings = {"has_record": True, "savings": {"balance": 5000000}}
        with patch.object(
            analytics_tools,
            "get_savings_summary_service",
            return_value=mock_savings,
        ) as mock_fn:
            result = analytics_tools.get_savings_summary_tool(user_id="user-1")

        assert result == mock_savings
        mock_fn.assert_called_once_with(user_id="user-1")
