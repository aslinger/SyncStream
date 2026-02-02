import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app

pytestmark = pytest.mark.asyncio


async def test_create_event_success(monkeypatch):
    """
    Test the API endpoint by mocking the SQS client.
    This runs WITHOUT LocalStack needed.
    """

    async def mock_send_message(*args, **kwargs):
        return {"MessageId": "mock-123"}

    from app.aws_client import get_sqs_client

    class MockSQS:
        async def send_message(self, **kwargs):
            return {"MessageId": "mock-id"}

    async def mock_get_sqs():
        yield MockSQS()

    app.dependency_overrides[get_sqs_client] = mock_get_sqs

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.post(
            "/events",
            json={"payload": {"user": "test_user"}, "event_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6"}
        )

    assert response.status_code == 202
    data = response.json()
    assert data["status"] == "enqueued"

    app.dependency_overrides = {}