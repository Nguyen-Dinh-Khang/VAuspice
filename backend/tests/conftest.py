"""
File: conftest.py
Công dụng: Cấu hình PYTHONPATH và cung cấp in-memory mock cho tầng storage/ khi chạy pytest.
Phạm vi sử dụng: Toàn bộ unit tests trong backend/tests/.
"""

import os
import sys
from pathlib import Path
from typing import Any

import pytest

os.environ.setdefault("AWS_DEFAULT_REGION", "ap-southeast-1")

SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))


@pytest.fixture()
def fake_storage(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """Mock toàn bộ dynamodb_repo và s3_media_repo bằng bộ nhớ RAM cho mỗi test."""
    from storage import dynamodb_repo, s3_media_repo

    months: dict[tuple[str, str], dict[str, Any]] = {}
    settings_store: dict[str, dict[str, Any]] = {}
    savings_store: dict[str, dict[str, Any]] = {}
    tx_store: dict[tuple[str, str, str], dict[str, Any]] = {}

    def get_month_record(user_id: str, year_month: str) -> dict[str, Any] | None:
        return months.get((user_id, year_month))

    def upsert_month_record(
        user_id: str, year_month: str, record: dict[str, Any]
    ) -> dict[str, Any]:
        item = {**record, "PK": f"USER#{user_id}", "SK": f"MONTH#{year_month}", "year_month": year_month}
        months[(user_id, year_month)] = item
        return item

    def list_month_records(user_id: str, limit: int = 24) -> list[dict[str, Any]]:
        rows = [v for (uid, _), v in months.items() if uid == user_id]
        rows.sort(key=lambda r: r["year_month"], reverse=True)
        return rows[:limit]

    def get_user_settings(user_id: str) -> dict[str, Any] | None:
        return settings_store.get(user_id)

    def update_user_settings(user_id: str, data: dict[str, Any]) -> dict[str, Any]:
        item = {**data, "PK": f"USER#{user_id}", "SK": "PROFILE"}
        settings_store[user_id] = item
        return item

    def get_savings_record(user_id: str) -> dict[str, Any] | None:
        return savings_store.get(user_id)

    def upsert_savings_record(user_id: str, data: dict[str, Any]) -> dict[str, Any]:
        item = {**data, "PK": f"USER#{user_id}", "SK": "SAVINGS"}
        savings_store[user_id] = item
        return item

    def put_transaction(user_id: str, tx: dict[str, Any]) -> dict[str, Any]:
        item = {**tx, "PK": f"USER#{user_id}", "SK": f"TX#{tx['date']}#{tx['tx_id']}"}
        tx_store[(user_id, tx["date"], tx["tx_id"])] = item
        return item

    def list_transactions_by_prefix(user_id: str, date_prefix: str) -> list[dict[str, Any]]:
        rows = [
            v
            for (uid, d, _), v in tx_store.items()
            if uid == user_id and d.startswith(date_prefix)
        ]
        rows.sort(key=lambda r: (r["date"], r["tx_id"]), reverse=True)
        return rows

    def list_transactions_between(
        user_id: str, start_date: str, end_date: str
    ) -> list[dict[str, Any]]:
        rows = [
            v
            for (uid, d, _), v in tx_store.items()
            if uid == user_id and start_date <= d <= end_date
        ]
        rows.sort(key=lambda r: (r["date"], r["tx_id"]), reverse=True)
        return rows

    def get_transaction(
        user_id: str, tx_id: str, date: str | None = None
    ) -> dict[str, Any] | None:
        if date:
            return tx_store.get((user_id, date, tx_id))
        for (uid, _, tid), v in tx_store.items():
            if uid == user_id and tid == tx_id:
                return v
        return None

    def delete_transaction(user_id: str, date: str, tx_id: str) -> bool:
        tx_store.pop((user_id, date, tx_id), None)
        return True

    monkeypatch.setattr(dynamodb_repo, "get_month_record", get_month_record)
    monkeypatch.setattr(dynamodb_repo, "upsert_month_record", upsert_month_record)
    monkeypatch.setattr(dynamodb_repo, "list_month_records", list_month_records)
    monkeypatch.setattr(dynamodb_repo, "get_user_settings", get_user_settings)
    monkeypatch.setattr(dynamodb_repo, "update_user_settings", update_user_settings)
    monkeypatch.setattr(dynamodb_repo, "get_savings_record", get_savings_record)
    monkeypatch.setattr(dynamodb_repo, "upsert_savings_record", upsert_savings_record)
    monkeypatch.setattr(dynamodb_repo, "put_transaction", put_transaction)
    monkeypatch.setattr(dynamodb_repo, "list_transactions_by_prefix", list_transactions_by_prefix)
    monkeypatch.setattr(dynamodb_repo, "list_transactions_between", list_transactions_between)
    monkeypatch.setattr(dynamodb_repo, "get_transaction", get_transaction)
    monkeypatch.setattr(dynamodb_repo, "update_transaction", put_transaction)
    monkeypatch.setattr(dynamodb_repo, "delete_transaction", delete_transaction)

    monkeypatch.setattr(
        s3_media_repo,
        "create_presigned_put",
        lambda s3_key, content_type, expires_in=300: f"https://s3.mock/put/{s3_key}",
    )
    monkeypatch.setattr(
        s3_media_repo,
        "create_presigned_get",
        lambda s3_key, expires_in=300: f"https://s3.mock/get/{s3_key}",
    )

    return {
        "months": months,
        "settings": settings_store,
        "savings": savings_store,
        "transactions": tx_store,
    }
