"""Tests d'intégration pour les routes FastAPI."""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_health_endpoint(client: AsyncClient):
    resp = await client.get("/api/v1/health")
    assert resp.status_code == 200
    data = resp.json()
    assert "status" in data
    assert "env" in data
    assert "version" in data


@pytest.mark.asyncio
async def test_query_empty_question(client: AsyncClient):
    resp = await client.post("/api/v1/query/", json={"question": ""})
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_query_too_short(client: AsyncClient):
    resp = await client.post("/api/v1/query/", json={"question": "ab"})
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_upload_unsupported_format(client: AsyncClient):
    resp = await client.post(
        "/api/v1/documents/upload",
        files={"file": ("test.xyz", b"content", "application/octet-stream")},
    )
    assert resp.status_code == 415


@pytest.mark.asyncio
async def test_documents_list_returns_list(client: AsyncClient):
    resp = await client.get("/api/v1/documents/")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


@pytest.mark.asyncio
async def test_delete_nonexistent_document(client: AsyncClient):
    fake_id = "00000000-0000-0000-0000-000000000000"
    resp = await client.delete(f"/api/v1/documents/{fake_id}")
    assert resp.status_code == 404
