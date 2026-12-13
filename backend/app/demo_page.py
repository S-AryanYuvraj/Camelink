"""The simple page served at / in PUBLIC_DEMO mode.

The full dashboard is the React app in frontend/. This page exists so the
hosted demo shows real sample data and working flows without a separate
frontend build, and so the demo limits are stated where a visitor sees
them first.
"""

DEMO_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Camelink demo: which channel sent the click?</title>
<style>
  :root { color-scheme: dark; }
  * { box-sizing: border-box; }
  body { margin: 0; font-family: system-ui, -apple-system, "Segoe UI", sans-serif;
         background: #0f1419; color: #e8eef2; line-height: 1.5; }
  main { max-width: 1020px; margin: 0 auto; padding: 28px 18px 48px; }
  .badge { display: inline-block; padding: 2px 10px; border: 1px solid #2dd4bf;
           border-radius: 999px; color: #2dd4bf; font-size: 13px; font-weight: 600; }
  h1 { font-size: clamp(28px, 5vw, 42px); margin: 14px 0 8px; line-height: 1.15; }
  .sub { color: #a7b6c2; max-width: 640px; margin: 0 0 16px; }
  .note { background: #16202a; border: 1px solid #24384a; border-radius: 10px;
          padding: 12px 14px; font-size: 14px; color: #c4d3de; margin-bottom: 22px; }
  .chips { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 22px; }
  .chip { background: #16202a; border: 1px solid #24384a; border-radius: 999px;
          padding: 4px 12px; font-size: 13px; color: #c4d3de; }
  .chip b { color: #fff; }
  h2 { font-size: 19px; margin: 28px 0 10px; }
  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 14px; }
  .card { background: #141d26; border: 1px solid #24384a; border-radius: 12px; padding: 16px; }
  .card button.pick { all: unset; cursor: pointer; display: block; width: 100%; }
  .card.selected { border-color: #2dd4bf; }
  .card h3 { margin: 0 0 4px; font-size: 16px; }
  .muted { color: #93a7b5; font-size: 13px; word-break: break-all; }
  .nums { display: flex; gap: 18px; margin-top: 10px; font-size: 14px; }
  .nums b { font-size: 20px; display: block; }
  .bar-row { display: grid; grid-template-columns: 110px 1fr 86px; gap: 10px;
             align-items: center; margin: 7px 0; font-size: 14px; }
  .bar-track { background: #1d2a37; border-radius: 6px; height: 14px; overflow: hidden; }
  .bar-fill { background: #2dd4bf; height: 100%; border-radius: 6px; }
  table { width: 100%; border-collapse: collapse; font-size: 14px; }
  th, td { text-align: left; padding: 8px 6px; border-bottom: 1px solid #223443; }
  th { color: #93a7b5; font-weight: 600; }
  a { color: #2dd4bf; }
  label { display: block; font-size: 13px; color: #a7b6c2; margin: 10px 0 4px; }
  input, select { width: 100%; padding: 9px 10px; border-radius: 8px;
                  border: 1px solid #2b4257; background: #0f1821; color: #e8eef2; }
  button.action { margin-top: 14px; background: #2dd4bf; color: #06231f; border: 0;
                  padding: 10px 16px; border-radius: 8px; font-weight: 700; cursor: pointer; }
  button.ghost { margin-top: 14px; margin-left: 8px; background: transparent; color: #f0b429;
                 border: 1px solid #f0b429; padding: 9px 14px; border-radius: 8px;
                 font-weight: 600; cursor: pointer; }
  #msg { margin-top: 16px; padding: 12px 14px; border-radius: 10px; display: none; font-size: 14px; }
  #msg.ok { display: block; background: #0d2b26; border: 1px solid #2dd4bf; }
  #msg.err { display: block; background: #2e1a12; border: 1px solid #f0b429; }
  footer { margin-top: 36px; color: #93a7b5; font-size: 13px; }
  .scroll { overflow-x: auto; }
</style>
</head>
<body>
<main>
  <span class="badge">Live demo, sample data</span>
  <h1>Which channel actually sent the click?</h1>
  <p class="sub">Camelink gives one destination a separate short link per channel,
  so Instagram, email and a QR flyer each get their own click count instead of
  one blended number. The campaigns below are sample data. Click a short link,
  then refresh the numbers and watch that channel move.</p>

  <div class="note" id="limits">Public demo rules: registration is off, links here can
  only point to example.com, creation is capped and rate limited, and the sample
  data resets when the server restarts. <span id="cache-note"></span>
  The normal setup runs PostgreSQL with a Redis cache-aside redirect path, and the
  full dashboard is the React app in the repo.</div>

  <div class="chips" id="chips"><span class="chip">Loading sample data...</span></div>

  <h2>Sample campaigns</h2>
  <div class="grid" id="campaigns"></div>

  <h2 id="analytics-title">Channel analytics</h2>
  <div class="card">
    <div id="channels">Loading...</div>
    <p class="muted" id="breakdown"></p>
  </div>

  <h2>Short links in this campaign</h2>
  <div class="card scroll">
    <table>
      <thead><tr><th>Channel</th><th>Short link</th><th>Clicks</th></tr></thead>
      <tbody id="links"></tbody>
    </table>
    <button class="action" id="refresh" type="button">Refresh numbers</button>
  </div>

  <div class="grid">
    <div class="card">
      <h3 style="margin-top:0">Create a sample link</h3>
      <p class="muted">Adds a channel link to the selected campaign. Custom codes
      must start with demo- in this demo.</p>
      <label for="channel">Channel tag</label>
      <input id="channel" value="poster" maxlength="64">
      <label for="code">Custom code (optional)</label>
      <input id="code" placeholder="demo-poster" maxlength="32">
      <button class="action" id="create-link" type="button">Create link</button>
    </div>
    <div class="card">
      <h3 style="margin-top:0">Create a sample campaign</h3>
      <p class="muted">Destinations are limited to example.com here, so this demo
      cannot be used as an open shortener. Try the blocked button to see the refusal.</p>
      <label for="camp-name">Campaign name</label>
      <input id="camp-name" value="My sample campaign" maxlength="150">
      <label for="camp-url">Destination URL</label>
      <input id="camp-url" value="https://example.com/offer" maxlength="2048">
      <button class="action" id="create-campaign" type="button">Create campaign</button>
      <button class="ghost" id="try-blocked" type="button">Try a blocked destination</button>
    </div>
  </div>

  <div id="msg" aria-live="polite"></div>

  <footer>
    Built with FastAPI, SQLAlchemy and React.
    <a href="https://github.com/S-AryanYuvraj/Camelink">Source on GitHub</a> ·
    <a href="/docs">API docs</a> · <a href="/health">Health check</a>
  </footer>
</main>
<script>
const $ = (id) => document.getElementById(id);
let token = null;
let campaigns = [];
let selectedId = null;

function esc(value) {
  return String(value == null ? "" : value)
    .replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;").replaceAll("'", "&#39;");
}
function showMsg(text, ok) {
  const box = $("msg");
  box.className = ok ? "ok" : "err";
  box.innerHTML = text;
  box.scrollIntoView({ behavior: "smooth", block: "nearest" });
}
async function api(path, options) {
  const opts = options || {};
  opts.headers = Object.assign({ "Content-Type": "application/json" },
    token ? { "Authorization": "Bearer " + token } : {});
  const res = await fetch(path, opts);
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || ("Request failed: " + res.status));
  return data;
}

async function loadAll() {
  const health = await api("/health");
  $("cache-note").textContent = health.cache_backend === "redis"
    ? "Redis is attached, so redirects use the cache-aside path."
    : "This hosted copy has no Redis attached, so redirects use the in memory cache fallback and the label says so honestly.";
  if (!token) {
    const login = await api("/api/v1/auth/login", {
      method: "POST",
      body: JSON.stringify({ email: "demo@example.com", password: "demo-password" })
    });
    token = login.access_token;
  }
  campaigns = await api("/api/v1/campaigns/");
  if (!selectedId || !campaigns.some((c) => c.id === selectedId)) {
    selectedId = campaigns.length
      ? campaigns.reduce((best, c) => c.total_clicks > best.total_clicks ? c : best).id
      : null;
  }
  const totalClicks = campaigns.reduce((sum, c) => sum + c.total_clicks, 0);
  const totalLinks = campaigns.reduce((sum, c) => sum + c.total_links, 0);
  $("chips").innerHTML =
    "<span class='chip'><b>" + totalClicks + "</b> sample clicks</span>" +
    "<span class='chip'><b>" + totalLinks + "</b> channel links</span>" +
    "<span class='chip'><b>" + campaigns.length + "</b> campaigns</span>" +
    "<span class='chip'>Cache: <b>" + esc(health.cache_backend) + "</b></span>";
  $("campaigns").innerHTML = campaigns.map((c) =>
    "<div class='card" + (c.id === selectedId ? " selected" : "") + "'>" +
    "<button class='pick' type='button' data-pick='" + esc(c.id) + "'>" +
    "<h3>" + esc(c.name) + "</h3>" +
    "<div class='muted'>" + esc(c.destination_url) + "</div>" +
    "<div class='nums'><span><b>" + c.total_clicks + "</b>clicks</span>" +
    "<span><b>" + c.total_links + "</b>links</span></div>" +
    "</button></div>").join("");
  document.querySelectorAll("[data-pick]").forEach((btn) => {
    btn.addEventListener("click", () => { selectedId = btn.dataset.pick; loadAll(); });
  });
  if (!selectedId) return;
  const stats = await api("/api/v1/analytics/campaigns/" + selectedId + "?days=30");
  $("analytics-title").textContent = "Channel analytics: " + stats.campaign_name;
  const max = Math.max(1, ...stats.channels.map((ch) => ch.clicks));
  $("channels").innerHTML = stats.channels.map((ch) =>
    "<div class='bar-row'><span>" + esc(ch.channel_tag) + "</span>" +
    "<span class='bar-track'><span class='bar-fill' style='display:block;width:" +
    Math.round(ch.clicks / max * 100) + "%'></span></span>" +
    "<span>" + ch.clicks + " clicks (" + ch.share_percentage + "%)</span></div>").join("");
  const topDevice = stats.devices.length ? stats.devices[0].name : "n/a";
  const topBrowser = stats.browsers.length ? stats.browsers[0].name : "n/a";
  $("breakdown").textContent = "Total " + stats.total_clicks + " clicks, " +
    stats.unique_clicks + " unique visitors in the last 30 days. Top device: " +
    topDevice + ". Top browser: " + topBrowser + ".";
  const links = await api("/api/v1/campaigns/" + selectedId + "/links");
  $("links").innerHTML = links.map((l) =>
    "<tr><td>" + esc(l.channel_tag) + "</td><td><a target='_blank' rel='noopener' href='/" +
    esc(l.short_code) + "'>" + esc(location.host + "/" + l.short_code) + "</a></td><td>" +
    l.click_count + "</td></tr>").join("");
}

$("refresh").addEventListener("click", () =>
  loadAll().then(() => showMsg("Numbers refreshed.", true)).catch((e) => showMsg(esc(e.message), false)));

$("create-link").addEventListener("click", async () => {
  try {
    const body = { channel_tag: $("channel").value.trim() || "poster" };
    const code = $("code").value.trim();
    if (code) body.custom_code = code;
    const link = await api("/api/v1/campaigns/" + selectedId + "/links",
      { method: "POST", body: JSON.stringify(body) });
    await loadAll();
    showMsg("Created <a target='_blank' rel='noopener' href='/" + esc(link.short_code) + "'>" +
      esc(location.host + "/" + link.short_code) + "</a>. Open it, then refresh the numbers.", true);
  } catch (e) { showMsg(esc(e.message), false); }
});

async function createCampaign() {
  const camp = await api("/api/v1/campaigns/", {
    method: "POST",
    body: JSON.stringify({ name: $("camp-name").value.trim(),
                           destination_url: $("camp-url").value.trim() })
  });
  selectedId = camp.id;
  await loadAll();
  showMsg("Campaign created: " + esc(camp.name) + " pointing at " + esc(camp.destination_url) +
    ". Now add a channel link to it.", true);
}
$("create-campaign").addEventListener("click", () =>
  createCampaign().catch((e) => showMsg(esc(e.message), false)));
$("try-blocked").addEventListener("click", () => {
  $("camp-url").value = "https://google.com";
  createCampaign().catch((e) =>
    showMsg("Refused as designed: " + esc(e.message), false));
});

loadAll().catch((e) => showMsg("Could not load the demo: " + esc(e.message), false));
</script>
</body>
</html>
"""
