"""
File: test_embedder.py
Công dụng: Unit test (TDD) cho module ai/embedder.py (Titan Text Embeddings v2).
Phạm vi sử dụng: Kiểm thử Giai đoạn 3.3 (mock Bedrock client, không gọi AWS thật).
"""

import io
import json
from unittest.mock import MagicMock

import pytest

from ai import embedder


class TestEmbedText:
    """Kiểm thử hàm embed_text."""

    def test_invokes_bedrock_with_1024_dim_normalized_payload(self) -> None:
        fake_vector = [0.1] * 1024
        mock_client = MagicMock()
        mock_client.invoke_model.return_value = {
            "body": io.BytesIO(json.dumps({"embedding": fake_vector}).encode("utf-8"))
        }

        result = embedder.embed_text(
            "Tháng này tôi tiêu bao nhiêu tiền ăn uống?",
            bedrock_client=mock_client,
        )

        assert result == fake_vector
        assert len(result) == 1024
        call_kwargs = mock_client.invoke_model.call_args.kwargs
        body = json.loads(call_kwargs["body"])
        assert body["inputText"] == "Tháng này tôi tiêu bao nhiêu tiền ăn uống?"
        assert body["dimensions"] == 1024
        assert body["normalize"] is True

    def test_blank_text_raises_value_error(self) -> None:
        mock_client = MagicMock()
        with pytest.raises(ValueError):
            embedder.embed_text("   ", bedrock_client=mock_client)
        mock_client.invoke_model.assert_not_called()

    def test_invalid_bedrock_response_raises_runtime_error(self) -> None:
        mock_client = MagicMock()
        mock_client.invoke_model.return_value = {
            "body": io.BytesIO(json.dumps({"wrong_key": []}).encode("utf-8"))
        }
        with pytest.raises(RuntimeError):
            embedder.embed_text("so sánh chi tiêu", bedrock_client=mock_client)

    def test_bedrock_client_error_wrapped_as_runtime_error(self) -> None:
        mock_client = MagicMock()
        mock_client.invoke_model.side_effect = Exception("bedrock timeout")
        with pytest.raises(RuntimeError, match="Failed to generate embedding"):
            embedder.embed_text("tiết kiệm", bedrock_client=mock_client)
