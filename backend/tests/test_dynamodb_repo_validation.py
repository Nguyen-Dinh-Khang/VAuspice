"""
File: test_dynamodb_repo_validation.py
Công dụng: Kiểm thử input validation của tầng storage/dynamodb_repo.py.
Phạm vi sử dụng: Chạy pytest trong backend/tests/.
"""

from typing import Any

import pytest

from storage import dynamodb_repo


class _DummyTable:
    """Mock bảng DynamoDB tối giản để kiểm tra validation trước khi ghi/đọc."""

    def __init__(self) -> None:
        self.items: list[dict[str, Any]] = []

    def get_item(self, Key: dict[str, Any]) -> dict[str, Any]:
        return {}

    def put_item(self, Item: dict[str, Any]) -> dict[str, Any]:
        self.items.append(Item)
        return {}

    def query(self, **kwargs: Any) -> dict[str, Any]:
        return {"Items": []}

    def delete_item(self, Key: dict[str, Any]) -> dict[str, Any]:
        return {}


@pytest.fixture()
def mock_tables(monkeypatch: pytest.MonkeyPatch) -> tuple[_DummyTable, _DummyTable]:
    acc = _DummyTable()
    tx = _DummyTable()
    monkeypatch.setattr(dynamodb_repo, "_accounts_table", acc)
    monkeypatch.setattr(dynamodb_repo, "_transactions_table", tx)
    return acc, tx


def test_valid_writes_succeed(mock_tables: tuple[_DummyTable, _DummyTable]) -> None:
    acc, tx = mock_tables

    month = dynamodb_repo.upsert_month_record(
        "user-1",
        "2026-11",
        {"total_income": 15000000, "settlement_status": "open", "fixed_expenses": []},
    )
    assert month["PK"] == "USER#user-1"
    assert month["SK"] == "MONTH#2026-11"
    assert len(acc.items) == 1

    saved_tx = dynamodb_repo.put_transaction(
        "user-1",
        {
            "tx_id": "01JABCDEF123",
            "date": "2026-11-26",
            "type": "expense",
            "amount": 45000.5,
            "category": "Ăn uống",
        },
    )
    assert saved_tx["SK"] == "TX#2026-11-26#01JABCDEF123"
    assert len(tx.items) == 1

    savings = dynamodb_repo.upsert_savings_record(
        "user-1",
        {"short_term_balance": 1000000, "long_term_balance": 5000000},
    )
    assert savings["SK"] == "SAVINGS"


@pytest.mark.parametrize(
    "bad_user_id",
    ["", "   ", None, 123],
)
def test_invalid_user_id_raises(
    mock_tables: tuple[_DummyTable, _DummyTable], bad_user_id: Any
) -> None:
    with pytest.raises(ValueError):
        dynamodb_repo.get_user_settings(bad_user_id)


@pytest.mark.parametrize("bad_month", ["2026-13", "11-2026", "2026/11", "abc", ""])
def test_invalid_year_month_raises(
    mock_tables: tuple[_DummyTable, _DummyTable], bad_month: str
) -> None:
    with pytest.raises(ValueError):
        dynamodb_repo.get_month_record("user-1", bad_month)


def test_invalid_month_record_raises(mock_tables: tuple[_DummyTable, _DummyTable]) -> None:
    with pytest.raises(ValueError):
        dynamodb_repo.upsert_month_record("user-1", "2026-11", {"total_income": -100})

    with pytest.raises(ValueError):
        dynamodb_repo.upsert_month_record("user-1", "2026-11", {"total_income": True})

    with pytest.raises(ValueError):
        dynamodb_repo.upsert_month_record("user-1", "2026-11", {"settlement_status": "closed"})


def test_invalid_savings_raises(mock_tables: tuple[_DummyTable, _DummyTable]) -> None:
    with pytest.raises(ValueError):
        dynamodb_repo.upsert_savings_record("user-1", {"short_term_balance": 0})

    with pytest.raises(ValueError):
        dynamodb_repo.upsert_savings_record(
            "user-1", {"short_term_balance": -50, "long_term_balance": 0}
        )


@pytest.mark.parametrize(
    "bad_tx",
    [
        {"date": "2026-11-26", "type": "expense", "amount": 1000, "category": "Food"},  # thiếu tx_id
        {"tx_id": "1", "date": "2026-02-30", "type": "expense", "amount": 1000, "category": "Food"},  # ngày sai lịch
        {"tx_id": "1", "date": "2026-11-26", "type": "transfer", "amount": 1000, "category": "Food"},  # type sai
        {"tx_id": "1", "date": "2026-11-26", "type": "expense", "amount": 0, "category": "Food"},  # amount <= 0
        {"tx_id": "1", "date": "2026-11-26", "type": "expense", "amount": "1000", "category": "Food"},  # amount là str
        {"tx_id": "1", "date": "2026-11-26", "type": "expense", "amount": True, "category": "Food"},  # amount là bool
        {"tx_id": "1", "date": "2026-11-26", "type": "expense", "amount": 1000, "category": ""},  # thiếu category
    ],
)
def test_invalid_transaction_raises(
    mock_tables: tuple[_DummyTable, _DummyTable], bad_tx: dict[str, Any]
) -> None:
    with pytest.raises(ValueError):
        dynamodb_repo.put_transaction("user-1", bad_tx)


def test_invalid_query_dates_raises(mock_tables: tuple[_DummyTable, _DummyTable]) -> None:
    with pytest.raises(ValueError):
        dynamodb_repo.list_transactions_between("user-1", "2026-11-30", "2026-11-01")

    with pytest.raises(ValueError):
        dynamodb_repo.list_transactions_by_prefix("user-1", "2026/11")


def test_query_pagination_and_get_transaction_across_pages(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    pages = [
        {"Items": [], "LastEvaluatedKey": {"PK": "USER#user-1", "SK": "TX#2026-11-20#0"}},
        {
            "Items": [
                {
                    "PK": "USER#user-1",
                    "SK": "TX#2026-11-19#tx-target",
                    "tx_id": "tx-target",
                    "date": "2026-11-19",
                    "type": "expense",
                    "amount": 50000,
                    "category": "Ăn uống",
                }
            ]
        },
    ]

    class _PagedTable(_DummyTable):
        def __init__(self) -> None:
            super().__init__()
            self.calls = 0

        def query(self, **kwargs: Any) -> dict[str, Any]:
            idx = self.calls
            self.calls += 1
            return pages[idx]

    tx_table = _PagedTable()
    monkeypatch.setattr(dynamodb_repo, "_transactions_table", tx_table)

    found = dynamodb_repo.get_transaction("user-1", "tx-target")
    assert found is not None
    assert found["tx_id"] == "tx-target"
    assert tx_table.calls == 2

    tx_table.calls = 0
    listed = dynamodb_repo.list_transactions_by_prefix("user-1", "2026-11")
    assert len(listed) == 1
    assert tx_table.calls == 2


def test_update_transaction_and_transactional_month_updates(
    mock_tables: tuple[_DummyTable, _DummyTable],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class _DummyDdbClient:
        def __init__(self) -> None:
            self.calls: list[list[dict[str, Any]]] = []

        def transact_write_items(self, TransactItems: list[dict[str, Any]]) -> dict[str, Any]:
            self.calls.append(TransactItems)
            return {}

    dummy_client = _DummyDdbClient()
    monkeypatch.setattr(dynamodb_repo, "_ddb_client", dummy_client)

    tx = {
        "tx_id": "01JABCDEF123",
        "date": "2026-11-26",
        "type": "expense",
        "amount": 45000,
        "category": "Ăn uống",
    }
    dynamodb_repo.update_transaction("user-1", tx, old_date="2026-11-25")
    assert len(dummy_client.calls) == 1
    assert "Delete" in dummy_client.calls[0][0]
    assert dummy_client.calls[0][0]["Delete"]["Key"]["SK"]["S"] == "TX#2026-11-25#01JABCDEF123"
    assert "Put" in dummy_client.calls[0][1]

    dynamodb_repo.transact_upsert_transaction_with_month(
        "user-1",
        tx,
        {"total_expense": 45000, "tx_count": 1},
    )
    assert len(dummy_client.calls) == 2
    month_update = dummy_client.calls[1][-1]["Update"]
    assert month_update["Key"]["SK"]["S"] == "MONTH#2026-11"
    assert "ADD total_expense :d_total_expense, tx_count :d_tx_count" in month_update["UpdateExpression"]

    with pytest.raises(ValueError):
        dynamodb_repo.transact_upsert_transaction_with_month(
            "user-1",
            tx,
            {"total_expense": 45000},
            old_date="2026-10-31",
        )

    assert dynamodb_repo.transact_delete_transaction_with_month(
        "user-1",
        "2026-11-26",
        "01JABCDEF123",
        {"total_expense": -45000, "tx_count": -1},
    )
    assert len(dummy_client.calls) == 3
    assert "Delete" in dummy_client.calls[2][0]
    assert "Update" in dummy_client.calls[2][1]


def test_transaction_tags_and_nullable_note(
    mock_tables: tuple[_DummyTable, _DummyTable],
) -> None:
    saved = dynamodb_repo.put_transaction(
        "user-1",
        {
            "tx_id": "01JABCDEF999",
            "date": "2026-11-26",
            "type": "expense",
            "amount": 35000,
            "category": "Ăn uống",
            "tags": ["đồ ăn sáng", "công ty"],
            "note": None,
        },
    )
    assert saved["tags"] == ["đồ ăn sáng", "công ty"]
    assert saved["note"] is None

    with pytest.raises(ValueError):
        dynamodb_repo.put_transaction(
            "user-1",
            {
                "tx_id": "01JABCDEF998",
                "date": "2026-11-26",
                "type": "expense",
                "amount": 35000,
                "category": "Ăn uống",
                "tags": ["đồ ăn sáng", "  "],
            },
        )
