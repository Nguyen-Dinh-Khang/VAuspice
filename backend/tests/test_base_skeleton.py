"""
File: test_base_skeleton.py
Công dụng: Kiểm thử khung nền tảng (Auth JWT, parse JSON, Storage mock và các route mẫu cho 4 thành viên).
Phạm vi sử dụng: Chạy pytest kiểm tra Base v1 trong backend/tests/.
"""

import json

import pytest

from handlers import agent_handler, dashboard_handler, history_handler, ingest_handler
from handlers.response import extract_user_id, parse_json_body


def _make_event(
    route_key: str,
    user_id: str = "sub-123",
    body: dict | str | None = None,
    path_params: dict | None = None,
    query_params: dict | None = None,
) -> dict:
    return {
        "routeKey": route_key,
        "requestContext": {"authorizer": {"jwt": {"claims": {"sub": user_id}}}},
        "pathParameters": path_params or {},
        "queryStringParameters": query_params or {},
        "body": json.dumps(body) if isinstance(body, dict) else body,
    }


def test_auth_and_json_parser() -> None:
    event = _make_event("GET /api/test", user_id="user-abc", body={"hello": "world"})
    assert extract_user_id(event) == "user-abc"
    assert parse_json_body(event) == {"hello": "world"}

    with pytest.raises(ValueError):
        parse_json_body(_make_event("POST /api/test", body="{invalid"))


def test_sample_finance_and_ingest_routes(fake_storage: dict) -> None:
    presign_resp = ingest_handler.lambda_handler(
        _make_event(
            "POST /api/ingest/presign",
            body={"file_name": "bill.jpg", "content_type": "image/jpeg"},
        ),
        None,
    )
    assert presign_resp["statusCode"] == 200
    assert json.loads(presign_resp["body"])["upload_url"].startswith("https://s3.mock/put/")

    confirm_resp = ingest_handler.lambda_handler(
        _make_event(
            "POST /api/transactions/confirm",
            body={"type": "expense", "amount": 35000, "category": "Ăn uống", "date": "2026-11-25"},
        ),
        None,
    )
    assert confirm_resp["statusCode"] == 200
    assert json.loads(confirm_resp["body"])["saved"] is True

    tx_list_resp = history_handler.lambda_handler(
        _make_event("GET /api/transactions"),
        None,
    )
    assert tx_list_resp["statusCode"] == 200
    assert len(json.loads(tx_list_resp["body"])["items"]) == 1

    summary_resp = dashboard_handler.lambda_handler(
        _make_event(
            "GET /api/months/{yearMonth}/summary",
            path_params={"yearMonth": "2026-11"},
        ),
        None,
    )
    assert summary_resp["statusCode"] == 200
    assert json.loads(summary_resp["body"])["year_month"] == "2026-11"


def test_agent_handler_smoke() -> None:
    resp = agent_handler.lambda_handler(
        _make_event("POST /api/agent/chat", body={"prompt": "hi"}),
        None,
    )
    assert resp["statusCode"] == 200
    assert "tool" in json.loads(resp["body"])["reply"]
