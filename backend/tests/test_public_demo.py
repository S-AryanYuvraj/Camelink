"""Public demo mode: sample data works, abuse paths are refused.

These tests flip settings.PUBLIC_DEMO on at runtime, which is exactly how
the guards read it on every request.
"""

import pytest
from httpx import ASGITransport, AsyncClient

from app.core.config import settings
from app.core.database import Base, engine
from app.main import app
from app.services import demo as demo_service
from app.services.cache import cache
from app.services.demo import DEMO_EMAIL, DEMO_PASSWORD, demo_destination_allowed


@pytest.fixture(autouse=True)
async def demo_mode(monkeypatch):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    cache._memory_cache.clear()
    cache._is_redis_available = False
    cache._initialized = True  # skip the Redis ping, memory cache only
    demo_service._ready = False
    monkeypatch.setattr(settings, "PUBLIC_DEMO", True)
    yield
    demo_service._ready = False
    cache._memory_cache.clear()


def make_client():
    return AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    )


async def demo_headers(client):
    res = await client.post(
        "/api/v1/auth/login",
        json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD},
    )
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_demo_destination_allowlist():
    assert demo_destination_allowed("https://example.com/launch")
    assert demo_destination_allowed("https://www.example.com/pricing")
    assert not demo_destination_allowed("https://google.com")
    assert not demo_destination_allowed("https://example.com.evil.com")
    assert not demo_destination_allowed("https://evil-example.com")
    assert not demo_destination_allowed("https://user:pass@example.com")
    assert not demo_destination_allowed("https://example.com:8443/x")
    assert not demo_destination_allowed("javascript:alert(1)")


async def test_registration_disabled_and_only_demo_login():
    async with make_client() as client:
        reg = await client.post(
            "/api/v1/auth/register",
            json={"email": "visitor@example.com", "password": "strongPassword123"},
        )
        assert reg.status_code == 403

        other = await client.post(
            "/api/v1/auth/login",
            json={"email": "visitor@example.com", "password": "strongPassword123"},
        )
        assert other.status_code == 403

        headers = await demo_headers(client)
        me = await client.get("/api/v1/auth/me", headers=headers)
        assert me.status_code == 200
        assert me.json()["email"] == DEMO_EMAIL


async def test_seeded_sample_data_and_analytics():
    async with make_client() as client:
        page = await client.get("/")
        assert page.status_code == 200
        assert "Which channel actually sent the click?" in page.text

        health = await client.get("/health")
        assert health.json()["public_demo"] is True
        assert health.json()["cache_backend"] == "in-memory fallback"

        headers = await demo_headers(client)
        campaigns = (await client.get("/api/v1/campaigns/", headers=headers)).json()
        assert len(campaigns) == 2
        assert sum(c["total_clicks"] for c in campaigns) == 188
        assert sum(c["total_links"] for c in campaigns) == 6

        stats = (
            await client.get(
                f"/api/v1/analytics/campaigns/{campaigns[0]['id']}", headers=headers
            )
        ).json()
        assert stats["total_clicks"] > 0
        clicks = [ch["clicks"] for ch in stats["channels"]]
        assert clicks == sorted(clicks, reverse=True)

        redirect = await client.get("/demo-insta")
        assert redirect.status_code == 302
        assert redirect.headers["location"] == "https://example.com/launch"


async def test_arbitrary_destination_refused_example_allowed():
    async with make_client() as client:
        headers = await demo_headers(client)
        blocked = await client.post(
            "/api/v1/campaigns/",
            json={"name": "Spam", "destination_url": "https://google.com"},
            headers=headers,
        )
        assert blocked.status_code == 403

        sneaky = await client.post(
            "/api/v1/campaigns/",
            json={"name": "Spam", "destination_url": "https://example.com.evil.com/x"},
            headers=headers,
        )
        assert sneaky.status_code == 403

        allowed = await client.post(
            "/api/v1/campaigns/",
            json={"name": "Mine", "destination_url": "https://example.com/offer"},
            headers=headers,
        )
        assert allowed.status_code == 201, allowed.text


async def test_link_rules_and_sample_data_is_read_only():
    async with make_client() as client:
        headers = await demo_headers(client)
        campaigns = (await client.get("/api/v1/campaigns/", headers=headers)).json()
        launch = next(c for c in campaigns if c["destination_url"].endswith("/launch"))
        campaign_id = launch["id"]
        links = (
            await client.get(f"/api/v1/campaigns/{campaign_id}/links", headers=headers)
        ).json()

        # Custom codes must carry the demo- prefix.
        bad_code = await client.post(
            f"/api/v1/campaigns/{campaign_id}/links",
            json={"channel_tag": "poster", "custom_code": "google"},
            headers=headers,
        )
        assert bad_code.status_code == 403

        good = await client.post(
            f"/api/v1/campaigns/{campaign_id}/links",
            json={"channel_tag": "poster", "custom_code": "demo-poster"},
            headers=headers,
        )
        assert good.status_code == 201, good.text
        redirect = await client.get("/demo-poster")
        assert redirect.status_code == 302
        assert redirect.headers["location"] == "https://example.com/launch"

        # Sample data cannot be edited, deactivated or deleted by visitors.
        patch = await client.patch(
            f"/api/v1/links/{links[0]['id']}",
            json={"is_active": False},
            headers=headers,
        )
        assert patch.status_code == 403
        delete_link = await client.delete(
            f"/api/v1/links/{links[0]['id']}", headers=headers
        )
        assert delete_link.status_code == 403
        update_campaign = await client.put(
            f"/api/v1/campaigns/{campaign_id}",
            json={"destination_url": "https://google.com"},
            headers=headers,
        )
        assert update_campaign.status_code == 403
        delete_campaign = await client.delete(
            f"/api/v1/campaigns/{campaign_id}", headers=headers
        )
        assert delete_campaign.status_code == 403


async def test_demo_caps(monkeypatch):
    async with make_client() as client:
        headers = await demo_headers(client)
        campaigns = (await client.get("/api/v1/campaigns/", headers=headers)).json()

        monkeypatch.setattr(settings, "DEMO_MAX_CAMPAIGNS", len(campaigns))
        capped = await client.post(
            "/api/v1/campaigns/",
            json={"name": "One more", "destination_url": "https://example.com/x"},
            headers=headers,
        )
        assert capped.status_code == 403
        assert "cap" in capped.json()["detail"].lower()

        monkeypatch.setattr(settings, "DEMO_MAX_LINKS", 6)  # seeded link count
        capped_link = await client.post(
            f"/api/v1/campaigns/{campaigns[0]['id']}/links",
            json={"channel_tag": "poster", "custom_code": "demo-extra"},
            headers=headers,
        )
        assert capped_link.status_code == 403
        assert "cap" in capped_link.json()["detail"].lower()


async def test_demo_rate_limits(monkeypatch):
    monkeypatch.setattr(settings, "DEMO_CREATE_RATE_LIMIT", 2)
    monkeypatch.setattr(settings, "DEMO_REDIRECT_RATE_LIMIT", 2)
    async with make_client() as client:
        headers = await demo_headers(client)
        campaigns = (await client.get("/api/v1/campaigns/", headers=headers)).json()
        campaign_id = campaigns[0]["id"]
        for code in ("demo-one", "demo-two"):
            res = await client.post(
                f"/api/v1/campaigns/{campaign_id}/links",
                json={"channel_tag": "poster", "custom_code": code},
                headers=headers,
            )
            assert res.status_code == 201, res.text
        third = await client.post(
            f"/api/v1/campaigns/{campaign_id}/links",
            json={"channel_tag": "poster", "custom_code": "demo-three"},
            headers=headers,
        )
        assert third.status_code == 429

        assert (await client.get("/demo-insta")).status_code == 302
        assert (await client.get("/demo-insta")).status_code == 302
        assert (await client.get("/demo-insta")).status_code == 429
