import asyncio
import uuid

import pytest
from httpx import ASGITransport, AsyncClient

from app.core.database import Base, engine
from app.main import app
from app.services.cache import cache


@pytest.fixture(autouse=True, scope="function")
async def setup_test_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    cache._memory_cache.clear()
    yield


async def _client_with_campaign(client: AsyncClient):
    email = f"core_{uuid.uuid4().hex[:8]}@example.com"
    payload = {"email": email, "password": "strongPassword123"}
    assert (await client.post("/api/v1/auth/register", json=payload)).status_code == 201
    login = await client.post("/api/v1/auth/login", json=payload)
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    campaign = await client.post(
        "/api/v1/campaigns/",
        json={"name": "Core", "destination_url": "https://example.com/landing"},
        headers=headers,
    )
    assert campaign.status_code == 201
    return headers, campaign.json()["id"]


async def _make_link(client, headers, campaign_id, channel, code):
    res = await client.post(
        f"/api/v1/campaigns/{campaign_id}/links",
        json={"channel_tag": channel, "custom_code": code},
        headers=headers,
    )
    assert res.status_code == 201
    return res.json()


@pytest.mark.asyncio
async def test_protected_routes_require_auth():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        assert (await client.get("/api/v1/campaigns/")).status_code == 401
        assert (await client.get("/api/v1/auth/me")).status_code == 401
        export = await client.get("/api/v1/analytics/campaigns/any-id/export")
        assert export.status_code == 401


@pytest.mark.asyncio
async def test_redirect_unknown_code_404():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        assert (await client.get("/does-not-exist")).status_code == 404


@pytest.mark.asyncio
async def test_redirect_uses_cache_and_deactivation_invalidates_it():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        headers, campaign_id = await _client_with_campaign(client)
        link = await _make_link(client, headers, campaign_id, "instagram", "cachetest1")

        first = await client.get("/cachetest1")
        assert first.status_code == 302
        # Second hit is served from the cache populated by the first.
        assert await cache.get("link:cachetest1") is not None
        assert (await client.get("/cachetest1")).status_code == 302

        patch = await client.patch(
            f"/api/v1/links/{link['id']}", json={"is_active": False}, headers=headers
        )
        assert patch.status_code == 200
        assert await cache.get("link:cachetest1") is None
        assert (await client.get("/cachetest1")).status_code == 404


@pytest.mark.asyncio
async def test_inactive_campaign_blocks_redirect_after_link_reactivation():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        headers, campaign_id = await _client_with_campaign(client)
        link = await _make_link(client, headers, campaign_id, "email", "inactive1")
        assert (await client.get("/inactive1")).status_code == 302

        update = await client.put(
            f"/api/v1/campaigns/{campaign_id}",
            json={"is_active": False},
            headers=headers,
        )
        assert update.status_code == 200
        assert (await client.get("/inactive1")).status_code == 404

        # Reactivating the link must not resurrect a cached redirect while
        # its campaign is inactive.
        patch = await client.patch(
            f"/api/v1/links/{link['id']}", json={"is_active": True}, headers=headers
        )
        assert patch.status_code == 200
        assert (await client.get("/inactive1")).status_code == 404


@pytest.mark.asyncio
async def test_analytics_channels_sorted_by_clicks_and_csv_export():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        headers, campaign_id = await _client_with_campaign(client)
        await _make_link(client, headers, campaign_id, "instagram", "topchan1")
        await _make_link(client, headers, campaign_id, "email", "topchan2")

        # Newest link is email, but instagram gets more clicks, so it must
        # be reported first (top channel).
        for _ in range(3):
            assert (await client.get("/topchan1")).status_code == 302
        assert (await client.get("/topchan2")).status_code == 302
        await asyncio.sleep(0.5)

        analytics = await client.get(
            f"/api/v1/analytics/campaigns/{campaign_id}", headers=headers
        )
        assert analytics.status_code == 200
        channels = analytics.json()["channels"]
        assert channels[0]["channel_tag"] == "instagram"
        assert channels[0]["clicks"] >= 3

        export = await client.get(
            f"/api/v1/analytics/campaigns/{campaign_id}/export", headers=headers
        )
        assert export.status_code == 200
        assert "topchan1" in export.text
