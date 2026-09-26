import asyncio
import uuid
import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.core.database import init_db, engine, Base


@pytest.fixture(autouse=True, scope="function")
async def setup_test_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield


@pytest.mark.asyncio
async def test_full_campaign_and_link_flow():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        # 1. Health Check
        health_res = await client.get("/health")
        assert health_res.status_code == 200
        assert health_res.json()["status"] == "healthy"

        # 2. User Registration
        register_payload = {
            "email": f"test_{uuid.uuid4().hex[:6]}@example.com",
            "password": "strongPassword123"
        }
        reg_res = await client.post("/api/v1/auth/register", json=register_payload)
        assert reg_res.status_code == 201
        user_data = reg_res.json()
        assert user_data["email"] == register_payload["email"]

        # 3. User Login
        login_res = await client.post("/api/v1/auth/login", json=register_payload)
        assert login_res.status_code == 200
        token_data = login_res.json()
        assert "access_token" in token_data
        token = token_data["access_token"]
        auth_headers = {"Authorization": f"Bearer {token}"}

        # 4. Verify /me
        me_res = await client.get("/api/v1/auth/me", headers=auth_headers)
        assert me_res.status_code == 200
        assert me_res.json()["email"] == register_payload["email"]

        # 5. Invalid URL validation test
        invalid_camp = await client.post(
            "/api/v1/campaigns/",
            json={"name": "Bad URL", "destination_url": "javascript:alert(1)"},
            headers=auth_headers
        )
        assert invalid_camp.status_code == 400

        # 6. Create a valid Campaign
        campaign_payload = {
            "name": "Jordan 4 Launch",
            "destination_url": "https://www.nike.com/launch/air-jordan-4",
            "description": "Multi-channel marketing campaign for sneaker drop"
        }
        camp_res = await client.post("/api/v1/campaigns/", json=campaign_payload, headers=auth_headers)
        assert camp_res.status_code == 201
        campaign = camp_res.json()
        campaign_id = campaign["id"]
        assert campaign["name"] == "Jordan 4 Launch"
        assert campaign["destination_url"] == "https://www.nike.com/launch/air-jordan-4"

        # 7. Create Multiple Channel Links inside this Campaign
        # Link 1: Instagram (Custom code: insta23)
        link1_payload = {
            "channel_tag": "instagram",
            "title": "Instagram Bio Link",
            "custom_code": "insta23"
        }
        l1_res = await client.post(f"/api/v1/campaigns/{campaign_id}/links", json=link1_payload, headers=auth_headers)
        assert l1_res.status_code == 201
        l1 = l1_res.json()
        assert l1["short_code"] == "insta23"
        assert l1["channel_tag"] == "instagram"
        link1_id = l1["id"]

        # Link 2: Twitter (Custom code: tw23)
        link2_payload = {
            "channel_tag": "twitter",
            "title": "Twitter Promo Post",
            "custom_code": "tw23"
        }
        l2_res = await client.post(f"/api/v1/campaigns/{campaign_id}/links", json=link2_payload, headers=auth_headers)
        assert l2_res.status_code == 201
        l2 = l2_res.json()
        assert l2["short_code"] == "tw23"

        # Link 3: Email (Auto-generated code)
        link3_payload = {
            "channel_tag": "email",
            "title": "VIP Email Blast"
        }
        l3_res = await client.post(f"/api/v1/campaigns/{campaign_id}/links", json=link3_payload, headers=auth_headers)
        assert l3_res.status_code == 201
        l3 = l3_res.json()
        assert len(l3["short_code"]) == 6

        # 8. Duplicate Custom Code Test
        duplicate_res = await client.post(
            f"/api/v1/campaigns/{campaign_id}/links",
            json={"channel_tag": "other", "custom_code": "insta23"},
            headers=auth_headers
        )
        assert duplicate_res.status_code == 400

        # 9. Test Public Redirect for Instagram link
        red_res_1 = await client.get("/insta23", headers={"User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 16_5 like Mac OS X) AppleWebKit/605.1.15", "Referer": "https://instagram.com"})
        assert red_res_1.status_code == 302
        assert red_res_1.headers["Location"] == "https://www.nike.com/launch/air-jordan-4"

        # Test Public Redirect for Twitter link
        red_res_2 = await client.get("/tw23", headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36", "Referer": "https://t.co/xyz"})
        assert red_res_2.status_code == 302
        assert red_res_2.headers["Location"] == "https://www.nike.com/launch/air-jordan-4"

        # Allow background click logger task to complete in loop
        await asyncio.sleep(0.5)

        # 10. Retrieve Campaign Attribution Analytics
        analytics_res = await client.get(f"/api/v1/analytics/campaigns/{campaign_id}", headers=auth_headers)
        assert analytics_res.status_code == 200
        stats = analytics_res.json()
        assert stats["campaign_id"] == campaign_id
        assert stats["total_clicks"] >= 2
        assert len(stats["channels"]) == 3

        # Verify channels breakdown
        channel_names = [ch["channel_tag"] for ch in stats["channels"]]
        assert "instagram" in channel_names
        assert "twitter" in channel_names
        assert "email" in channel_names

        # 11. Retrieve Single Link Analytics
        single_link_analytics = await client.get(f"/api/v1/analytics/links/{link1_id}", headers=auth_headers)
        assert single_link_analytics.status_code == 200
        single_stats = single_link_analytics.json()
        assert single_stats["link_id"] == link1_id
        assert single_stats["short_code"] == "insta23"
        assert single_stats["total_clicks"] >= 1

        # 12. Deactivate Link and verify 404
        patch_res = await client.patch(f"/api/v1/links/{link1_id}", json={"is_active": False}, headers=auth_headers)
        assert patch_res.status_code == 200
        assert patch_res.json()["is_active"] is False

        deact_red = await client.get("/insta23")
        assert deact_red.status_code == 404

        # 13. Verify CSV Export
        export_res = await client.get(f"/api/v1/analytics/campaigns/{campaign_id}/export", headers=auth_headers)
        assert export_res.status_code == 200
        assert "text/csv" in export_res.headers["content-type"]
        csv_content = export_res.text
        assert "Timestamp (UTC)" in csv_content
        assert "insta23" in csv_content
