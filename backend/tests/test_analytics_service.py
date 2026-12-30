"""
File: test_analytics_service.py
Công dụng: Unit test (TDD) cho các hàm read-only trong core/analytics_service.py.
Phạm vi sử dụng: Kiểm thử Giai đoạn 3.1 (mock storage.dynamodb_repo, không gọi AWS thật).
"""

from unittest.mock import patch

import pytest

from core import analytics_service


class TestSummarizeByCategory:
    """Kiểm thử hàm summarize_by_category."""

    def test_groups_and_sorts_by_total_desc(self) -> None:
        mock_txs = [
            {"type": "expense", "category": "food", "amount": 50000},
            {"type": "expense", "category": "transport", "amount": 30000},
            {"type": "expense", "category": "food", "amount": 70000},
            {"type": "income", "category": "salary", "amount": 10000000},
        ]
        with patch.object(
            analytics_service.dynamodb_repo,
            "list_transactions_between",
            return_value=mock_txs,
        ):
            result = analytics_service.summarize_by_category(
                user_id="user-1",
                start_date="2026-12-01",
                end_date="2026-12-31",
                tx_type="expense",
            )

        assert result["total_amount"] == 150000.0
        assert result["tx_count"] == 3
        assert result["categories"][0]["category"] == "food"
        assert result["categories"][0]["total"] == 120000.0
        assert result["categories"][0]["count"] == 2
        assert result["categories"][0]["percentage"] == 80.0
        assert result["categories"][1]["category"] == "transport"
        assert result["categories"][1]["percentage"] == 20.0

    def test_empty_transactions_returns_zero_summary(self) -> None:
        with patch.object(
            analytics_service.dynamodb_repo,
            "list_transactions_between",
            return_value=[],
        ):
            result = analytics_service.summarize_by_category(
                user_id="user-1",
                start_date="2026-12-01",
                end_date="2026-12-31",
            )

        assert result["total_amount"] == 0.0
        assert result["tx_count"] == 0
        assert result["categories"] == []

    def test_invalid_date_format_raises_value_error(self) -> None:
        with pytest.raises(ValueError):
            analytics_service.summarize_by_category(
                user_id="user-1",
                start_date="01-12-2026",
                end_date="2026-12-31",
            )


class TestCompareMonths:
    """Kiểm thử hàm compare_months."""

    def test_computes_diff_and_percentage(self) -> None:
        records = {
            "2026-10": {"total_income": 10000000, "total_expense": 5000000},
            "2026-11": {"total_income": 12000000, "total_expense": 6000000},
        }
        with patch.object(
            analytics_service.dynamodb_repo,
            "get_month_record",
            side_effect=lambda _uid, month: records.get(month),
        ):
            result = analytics_service.compare_months("user-1", "2026-10", "2026-11")

        assert result["month_a"]["total_expense"] == 5000000.0
        assert result["month_b"]["total_expense"] == 6000000.0
        assert result["diff"]["expense_delta"] == 1000000.0
        assert result["diff"]["expense_pct_change"] == 20.0
        assert result["diff"]["income_delta"] == 2000000.0
        assert result["diff"]["income_pct_change"] == 20.0

    def test_handles_missing_month_without_zero_division(self) -> None:
        with patch.object(
            analytics_service.dynamodb_repo,
            "get_month_record",
            side_effect=lambda _uid, month: (
                None if month == "2026-10" else {"total_income": 5000000, "total_expense": 2000000}
            ),
        ):
            result = analytics_service.compare_months("user-1", "2026-10", "2026-11")

        assert result["month_a"]["total_expense"] == 0.0
        assert result["diff"]["expense_delta"] == 2000000.0
        assert result["diff"]["expense_pct_change"] is None
        assert result["diff"]["income_pct_change"] is None

    def test_invalid_month_format_raises_value_error(self) -> None:
        with pytest.raises(ValueError):
            analytics_service.compare_months("user-1", "2026/10", "2026-11")


class TestGetSavingsSummary:
    """Kiểm thử hàm get_savings_summary."""

    def test_returns_savings_record_when_present(self) -> None:
        mock_record = {"balance": 5000000, "goal": 20000000}
        with patch.object(
            analytics_service.dynamodb_repo,
            "get_savings_record",
            return_value=mock_record,
        ):
            result = analytics_service.get_savings_summary("user-1")

        assert result["has_record"] is True
        assert result["savings"] == mock_record

    def test_returns_empty_summary_when_missing(self) -> None:
        with patch.object(
            analytics_service.dynamodb_repo,
            "get_savings_record",
            return_value=None,
        ):
            result = analytics_service.get_savings_summary("user-1")

        assert result["has_record"] is False
        assert result["savings"] == {}
