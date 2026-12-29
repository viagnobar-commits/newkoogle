"""Personal Server Subscription Manager UI (/subscribe) with 1-Click Presets & RTSP/SAT>IP support."""


def render_subscribe_html(
    version: str = "6.0.0",
    ffmpeg_ok: bool = False,
    streamlink_status: dict | None = None,
    live_only: bool = True,
) -> str:
    ffmpeg_badge = (
        "✅ FFmpeg 감지됨 (RTSP/SAT>IP 지원)"
        if ffmpeg_ok
        else "ℹ️ FFmpeg 미설치 (기본 HLS 재생)"
    )
    sl_ok = bool((streamlink_status or {}).get("any_available", False))
    sl_badge = (
        "✅ Streamlink 감지됨 (유튜브/트위치/플랫폼 라이브 지원)"
        if sl_ok
        else "⚠️ Streamlink 미설치 (유튜브/트위치 재생 시 pip install streamlink 필요)"
    )
    live_checked = "checked" if live_only else ""
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>개인 인터넷 TV v{version} · 구독 및 시스템 관리</title>
  <style>
    :root {{
      --bg: #07090f;
      --card: #111827;
      --border: rgba(255,255,255,0.1);
      --accent: #38bdf8;
      --text: #f8fafc;
      --muted: #94a3b8;
      --danger: #ef4444;
      --ok: #4ade80;
    }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      background: var(--bg);
      color: var(--text);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Noto Sans KR", sans-serif;
      padding: 24px 16px 60px;
      max-width: 960px;
      margin: 0 auto;
      line-height: 1.5;
    }}
    .topbar {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 18px;
      gap: 12px;
      flex-wrap: wrap;
    }}
    .topbar h1 {{ font-size: 22px; }}
    .nav-links {{ display: flex; gap: 8px; flex-wrap: wrap; }}
    .nav-links a {{
      color: var(--text);
      text-decoration: none;
      background: rgba(56, 189, 248, 0.16);
      border: 1px solid rgba(56, 189, 248, 0.35);
      padding: 8px 14px;
      border-radius: 10px;
      font-size: 13px;
      font-weight: 700;
    }}
    .sys-bar {{
      background: rgba(255,255,255,0.04);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 10px 14px;
      font-size: 12px;
      color: var(--muted);
      margin-bottom: 18px;
      display: flex;
      justify-content: space-between;
      flex-wrap: wrap;
      gap: 8px;
    }}
    .preset-grid {{
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 12px;
      margin-top: 10px;
    }}
    @media (max-width: 760px) {{ .preset-grid {{ grid-template-columns: 1fr; }} }}
    .preset-card {{
      background: rgba(255,255,255,0.03);
      border: 1px solid rgba(56, 189, 248, 0.25);
      border-radius: 14px;
      padding: 14px;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      gap: 10px;
    }}
    .preset-card h3 {{ font-size: 14px; color: #7dd3fc; }}
    .preset-card p {{ font-size: 12px; color: var(--muted); }}
    .grid {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 16px;
      margin: 18px 0;
    }}
    @media (max-width: 760px) {{ .grid {{ grid-template-columns: 1fr; }} }}
    .card {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 18px;
      padding: 20px;
    }}
    .card h2 {{ font-size: 16px; margin-bottom: 10px; color: var(--accent); }}
    label {{ display: block; font-size: 12px; color: var(--muted); margin: 10px 0 4px; }}
    input[type="text"], input[type="url"], select, textarea {{
      width: 100%;
      background: #07090f;
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 10px 12px;
      color: var(--text);
      font-size: 13px;
    }}
    textarea {{ min-height: 78px; resize: vertical; }}
    .check-row {{
      display: flex;
      align-items: center;
      gap: 8px;
      margin-top: 10px;
      font-size: 12px;
      color: #cbd5e1;
    }}
    button {{
      border: none;
      border-radius: 10px;
      padding: 10px 16px;
      font-weight: 700;
      cursor: pointer;
      font-size: 13px;
    }}
    .btn-primary {{ background: var(--accent); color: #000; margin-top: 14px; width: 100%; }}
    .btn-sm {{ padding: 6px 10px; font-size: 12px; background: rgba(255,255,255,0.1); color: var(--text); }}
    .btn-danger {{ background: rgba(239, 68, 68, 0.22); color: #fca5a5; }}
    .list-item {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      padding: 12px;
      border-radius: 12px;
      background: rgba(255,255,255,0.03);
      border: 1px solid rgba(255,255,255,0.06);
      margin-top: 10px;
    }}
    .list-item .meta {{ min-width: 0; flex: 1; }}
    .list-item .title {{ font-weight: 700; font-size: 14px; }}
    .list-item .url {{ font-size: 12px; color: var(--muted); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
    .msg {{ margin-top: 10px; font-size: 13px; color: var(--ok); min-height: 18px; }}
    .msg.err {{ color: #fca5a5; }}
  </style>
</head>
<body>
  <div class="topbar">
    <h1>📡 개인 인터넷 TV · 채널 구독 관리</h1>
    <div class="nav-links">
      <a href="/tv">📺 TV 화면 열기</a>
      <a href="/remote">📱 리모컨 열기</a>
      <a href="/epg.xml" target="_blank">🗂 XMLTV 편성표</a>
    </div>
  </div>

  <div class="sys-bar">
    <span>버전: <b style="color:var(--text);">v{version}</b> (업그레이드 호환)</span>
    <span>{sl_badge}</span>
    <span>{ffmpeg_badge}</span>
    <label style="display:inline-flex;align-items:center;gap:6px;margin:0;cursor:pointer;color:var(--text);">
      <input id="live-only-toggle" type="checkbox" {live_checked} onchange="toggleLiveOnly(this.checked)" />
      <span>🔴 실시간 방송 전용 모드 (로컬 샘플 숨김)</span>
    </label>
  </div>

  <div class="card">
    <h2>⚡ 1클릭 추천 공개 채널 팩 (즉시 테스트)</h2>
    <p style="font-size:12px;color:var(--muted);">공개된 무료 인터넷 방송(iptv-org, Free-TV) 및 공식 HLS 테스트 스트림을 한 번에 불러옵니다.</p>
    <div id="preset-grid" class="preset-grid">불러오는 중...</div>
    <div id="preset-msg" class="msg"></div>
  </div>

  <div class="grid">
    <div class="card">
      <h2>1. 단일 실시간 채널 추가 (.m3u8 / 유튜브 / 트위치 / RTSP)</h2>
      <label>채널 이름</label>
      <input id="ch-name" type="text" placeholder="예: 공개 뉴스 채널 또는 SAT>IP 위성" />
      <label>스트림 주소 (HLS .m3u8, 유튜브 /live, 트위치, 데일리모션, rtsp://)</label>
      <input id="ch-url" type="url" placeholder="https://.../playlist.m3u8" />
      <label>카테고리</label>
      <input id="ch-cat" type="text" placeholder="예: 뉴스 / 음악 / 자연캠 / 게임 / 위성FTA" />
      <div class="check-row">
        <input id="ch-proxy" type="checkbox" checked />
        <span>CORS 차단 우회용 서버 프록시 경유 (외부 HLS 권장)</span>
      </div>
      <button class="btn-primary" onclick="addChannel()">+ 채널 구독 추가</button>
      <div id="ch-msg" class="msg"></div>
    </div>

    <div class="card">
      <h2>2. M3U / M3U8 플레이리스트 구독</h2>
      <label>구독 목록 이름</label>
      <input id="pl-name" type="text" placeholder="예: 한국 공개 방송 목록" />
      <label>M3U 플레이리스트 URL (권장)</label>
      <input id="pl-url" type="url" placeholder="https://.../playlist.m3u" />
      <label>또는 M3U 텍스트 직접 붙여넣기</label>
      <textarea id="pl-raw" placeholder="#EXTM3U&#10;#EXTINF:-1,채널명&#10;https://.../stream.m3u8"></textarea>
      <div class="check-row">
        <input id="pl-proxy" type="checkbox" checked />
        <span>플레이리스트 내 채널에 서버 프록시 적용</span>
      </div>
      <div class="check-row">
        <input id="pl-working-only" type="checkbox" checked />
        <span>시청 가능한(정상 연결) 채널만 필터링해서 가져오기</span>
      </div>
      <button class="btn-primary" onclick="addPlaylist()">+ M3U 플레이리스트 불러오기</button>
      <div id="pl-msg" class="msg"></div>
    </div>
  </div>

  <div class="card" style="margin-bottom:20px;">
    <h2>📰 하단 실시간 뉴스 티커 설정 (우측 → 좌측 스크롤)</h2>
    <div class="check-row" style="margin-top:4px;margin-bottom:10px;">
      <input id="tk-enabled" type="checkbox" checked />
      <span>TV 화면 맨 하단에 실시간 뉴스 티커 표시 (단축키: T)</span>
    </div>
    <div class="grid" style="margin-bottom:0;">
      <div>
        <label>추천 뉴스 RSS 피드 선택</label>
        <select id="tk-preset" onchange="onSelectRssPreset()">
          <option value="">-- 직접 입력 또는 아래에서 선택 --</option>
        </select>
        <label>RSS 뉴스 피드 주소 (URL)</label>
        <input id="tk-rss" type="url" placeholder="https://news.google.com/rss?hl=ko&gl=KR&ceid=KR:ko" />
        <label>흐름 속도</label>
        <select id="tk-speed">
          <option value="slow">느리게</option>
          <option value="normal" selected>보통 (권장)</option>
          <option value="fast">빠르게</option>
        </select>
      </div>
      <div>
        <label>나만의 공지 / 커스텀 자막 문구 (한 줄에 하나씩, 선택)</label>
        <textarea id="tk-custom" style="min-height:132px;" placeholder="예: 오늘 밤 9시 특별 생방송 시청 예약&#10;우리집 개인 인터넷 TV 실시간 가동 중"></textarea>
      </div>
    </div>
    <div style="display:flex;gap:10px;margin-top:12px;flex-wrap:wrap;">
      <button class="btn-primary" style="flex:1;margin-top:0;" onclick="saveTickerConfig()">💾 뉴스 티커 저장 및 즉시 반영</button>
      <button class="btn-sm" style="padding:10px 16px;" onclick="refreshTickerNow()">🔄 뉴스 지금 새로고침</button>
    </div>
    <div id="tk-msg" class="msg"></div>
  </div>

  <div class="card">
    <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;">
      <h2 style="margin:0;">📋 현재 구독 중인 채널 및 플레이리스트</h2>
      <div style="display:flex;gap:8px;flex-wrap:wrap;">
        <button class="btn-sm" style="background:rgba(56,189,248,0.2);color:#7dd3fc;" onclick="checkChannels(false)">🩺 연결 상태 점검</button>
        <button class="btn-sm" style="background:rgba(239,68,68,0.22);color:#fca5a5;" onclick="checkChannels(true)">🔄 실패 채널 재점검</button>
      </div>
    </div>
    <div id="check-result" style="max-height:360px;overflow-y:auto;margin-top:10px;font-size:12px;"></div>
    <input id="channel-filter" placeholder="채널 검색" oninput="filterChannels()" style="margin-top:10px;width:100%;">
    <div id="sub-list" style="max-height:420px;overflow-y:auto;margin-top:8px;color:var(--muted);font-size:13px;">불러오는 중...</div>
  </div>

  <script>
    async function loadPresets() {{
      const res = await fetch("/api/presets");
      const data = await res.json();
      const grid = document.getElementById("preset-grid");
      const list = data.presets || [];
      if (!list.length) {{
        grid.innerHTML = "<div style='color:var(--muted);font-size:12px;'>등록된 프리셋이 없습니다.</div>";
        return;
      }}
      grid.innerHTML = list.map(p => `
        <div class="preset-card">
          <div>
            <h3>${{esc(p.name)}}</h3>
            <p style="margin-top:4px;">${{esc(p.description || "")}}</p>
          </div>
          <button class="btn-primary" style="margin-top:0;" onclick="applyPreset('${{p.id}}')">+ 1클릭 불러오기</button>
        </div>
      `).join("");
    }}

    async function applyPreset(id) {{
      const msg = document.getElementById("preset-msg");
      msg.className = "msg";
      msg.textContent = "시청 가능한 채널만 골라서 불러오는 중입니다 (약 5~10초 소요)...";
      const res = await fetch("/api/presets/apply", {{
        method: "POST",
        headers: {{ "Content-Type": "application/json" }},
        body: JSON.stringify({{ id }})
      }});
      const d = await res.json();
      if (res.ok) {{
        msg.textContent = "✅ 프리셋 채널이 추가되었습니다! TV 화면과 리모컨에 즉시 반영됩니다.";
        loadSubscriptions();
      }} else {{
        msg.className = "msg err";
        msg.textContent = "❌ " + (d.error || "불러오기 실패 (인터넷 연결 확인)");
      }}
    }}

    let channelStatus = new Map();
    function esc(v) {{ return String(v ?? "").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;").replace(/'/g,"&#39;"); }}
    function filterChannels() {{
      const q = document.getElementById("channel-filter").value.toLowerCase();
      document.querySelectorAll("#sub-list .list-item").forEach(el => el.style.display = el.textContent.toLowerCase().includes(q) ? "" : "none");
    }}
    async function loadSubscriptions() {{
      const res = await fetch("/api/subscriptions");
      const data = await res.json();
      const box = document.getElementById("sub-list");
      const items = [];

      (data.playlists || []).forEach(pl => {{
        items.push(`
          <div class="list-item">
            <div class="meta">
              <div class="title">📂 [M3U] ${{esc(pl.name)}} (${{(pl.channels || []).length}}개 채널)</div>
              <div class="url">${{esc(pl.url || "직접 붙여넣기")}}</div>
            </div>
            <div style="display:flex;gap:6px;">
              ${{pl.url ? `<button class="btn-sm" onclick="refreshPl('${{pl.id}}')">🔄 새로고침</button>` : ""}}
              <button class="btn-sm btn-danger" onclick="delItem('playlist','${{pl.id}}')">삭제</button>
            </div>
          </div>
        `);
      }});

      (data.channels || []).forEach(ch => {{
        items.push(`
          <div class="list-item">
            <div class="meta">
              <div class="title">${{channelStatus.has(ch.url) ? (channelStatus.get(ch.url) ? "🟢" : "🔴") : "⚪"}} ${{esc(ch.name)}} <span style="color:var(--muted);font-size:12px;">${{ch.name.includes(ch.category || "") ? "" : esc(ch.category)}}</span></div>
              <div class="url">${{esc(ch.url)}}</div>
            </div>
            <button class="btn-sm btn-danger" onclick="delItem('channel','${{ch.id}}')">삭제</button>
          </div>
        `);
      }});

      box.innerHTML = items.length ? items.join("") : "아직 등록된 외부 구독 채널이 없습니다. 위 프리셋이나 .m3u8 주소를 추가해 보세요.";
      filterChannels();
    }}

    async function addChannel() {{
      const msg = document.getElementById("ch-msg");
      msg.className = "msg";
      msg.textContent = "등록 중...";
      const res = await fetch("/api/subscriptions/channel", {{
        method: "POST",
        headers: {{ "Content-Type": "application/json" }},
        body: JSON.stringify({{
          name: document.getElementById("ch-name").value,
          url: document.getElementById("ch-url").value,
          category: document.getElementById("ch-cat").value,
          use_proxy: document.getElementById("ch-proxy").checked
        }})
      }});
      const d = await res.json();
      if (res.ok) {{
        msg.textContent = "✅ 채널이 추가되었습니다! TV 화면에 자동 반영됩니다.";
        document.getElementById("ch-name").value = "";
        document.getElementById("ch-url").value = "";
        loadSubscriptions();
      }} else {{
        msg.className = "msg err";
        msg.textContent = "❌ " + (d.error || "등록 실패");
      }}
    }}

    async function addPlaylist() {{
      const msg = document.getElementById("pl-msg");
      msg.className = "msg";
      const workingOnly = document.getElementById("pl-working-only").checked;
      msg.textContent = workingOnly ? "M3U 목록을 불러와 시청 가능한 채널만 선별하는 중..." : "M3U 목록을 불러오는 중...";
      const res = await fetch("/api/subscriptions/playlist", {{
        method: "POST",
        headers: {{ "Content-Type": "application/json" }},
        body: JSON.stringify({{
          name: document.getElementById("pl-name").value,
          url: document.getElementById("pl-url").value,
          raw_text: document.getElementById("pl-raw").value,
          use_proxy: document.getElementById("pl-proxy").checked,
          only_working: workingOnly
        }})
      }});
      const d = await res.json();
      if (res.ok) {{
        const dropped = d.playlist.dropped_count || 0;
        msg.textContent = dropped > 0
          ? `✅ 시청 가능한 ${{d.playlist.channels.length}}개 채널을 추가했습니다! (불통 ${{dropped}}개 자동 제외)`
          : `✅ ${{d.playlist.channels.length}}개 채널을 불러왔습니다!`;
        document.getElementById("pl-name").value = "";
        document.getElementById("pl-url").value = "";
        document.getElementById("pl-raw").value = "";
        loadSubscriptions();
      }} else {{
        msg.className = "msg err";
        msg.textContent = "❌ " + (d.error || "불러오기 실패");
      }}
    }}

    async function refreshPl(id) {{
      await fetch("/api/subscriptions/refresh", {{
        method: "POST",
        headers: {{ "Content-Type": "application/json" }},
        body: JSON.stringify({{ id }})
      }});
      loadSubscriptions();
    }}

    async function delItem(type, id) {{
      if (!confirm("선택한 구독을 삭제할까요?")) return;
      await fetch("/api/subscriptions/delete", {{
        method: "POST",
        headers: {{ "Content-Type": "application/json" }},
        body: JSON.stringify({{ type, id, confirm: true }})
      }});
      loadSubscriptions();
    }}

    async function checkChannels(autoPrune = false) {{
      const box = document.getElementById("check-result");
      box.innerHTML = autoPrune
        ? '<span style="color:var(--muted);">⏳ 실패 채널을 재점검합니다 (삭제하지 않음)...</span>'
        : '<span style="color:var(--muted);">⏳ 구독 채널 연결 상태를 점검하는 중입니다...</span>';
      try {{
        const res = await fetch("/api/subscriptions/check", {{
          method: "POST",
          headers: {{ "Content-Type": "application/json" }},
          body: JSON.stringify({{ retry_failed: Boolean(autoPrune), auto_prune: false }})
        }});
        const d = await res.json();
        const rows = d.results || [];
        if (rows.length === 0) {{
          box.innerHTML = '<span style="color:var(--muted);">점검할 실시간 구독 채널이 없습니다.</span>';
          return;
        }}
        const okCount = rows.filter(r => r.ok).length;
        const pruned = d.pruned || {{}};
        const summary = autoPrune
          ? `재점검 완료: ${{okCount}}/${{rows.length}}개 연결 정상 · 삭제 없음`
          : `점검 완료: 총 ${{rows.length}}개 중 ${{okCount}}개 채널 연결 정상 (영상 재생 미검증)`;
        const html = rows.map(r => `
          <div style="display:flex;justify-content:space-between;gap:8px;padding:6px 10px;border-radius:8px;background:rgba(255,255,255,0.03);margin-top:4px;">
            <span>${{r.ok ? "🟢" : "🔴"}} <b>CH ${{r.number}}</b> · ${{esc(r.name)}}</span>
            <span style="color:${{r.ok ? "var(--ok)" : "#fca5a5"}};">${{esc(r.reason)}}</span>
          </div>
        `).join("");
        box.innerHTML = `<div style="margin-bottom:6px;font-weight:700;color:var(--accent);">${{summary}}</div>` + html;
        channelStatus = new Map(rows.map(r => [r.url, r.ok]));
        await loadSubscriptions();
      }} catch (e) {{
        box.innerHTML = '<span style="color:#fca5a5;">❌ 점검 중 오류가 발생했습니다.</span>';
      }}
    }}

    async function toggleLiveOnly(val) {{
      await fetch("/api/config/live_only", {{
        method: "POST",
        headers: {{ "Content-Type": "application/json" }},
        body: JSON.stringify({{ live_only: val }})
      }});
      alert(val ? "🔴 실시간 방송 전용 모드로 전환되었습니다." : "📁 로컬 미디어 파일도 채널에 함께 표시됩니다.");
    }}

    async function loadTickerConfig() {{
      try {{
        const res = await fetch("/api/ticker");
        const d = await res.json();
        document.getElementById("tk-enabled").checked = Boolean(d.enabled);
        document.getElementById("tk-speed").value = d.speed || "normal";
        document.getElementById("tk-rss").value = d.rss_url || "";
        document.getElementById("tk-custom").value = (d.custom_items || []).join("\\n");
        const sel = document.getElementById("tk-preset");
        if (d.presets && sel.options.length <= 1) {{
          d.presets.forEach(p => {{
            const opt = document.createElement("option");
            opt.value = p.url;
            opt.textContent = p.name;
            sel.appendChild(opt);
          }});
        }}
        sel.value = d.rss_url || "";
      }} catch (e) {{}}
    }}

    function onSelectRssPreset() {{
      const v = document.getElementById("tk-preset").value;
      if (v) document.getElementById("tk-rss").value = v;
    }}

    async function saveTickerConfig() {{
      const msg = document.getElementById("tk-msg");
      msg.className = "msg";
      msg.textContent = "저장 및 뉴스 불러오는 중...";
      const customLines = document.getElementById("tk-custom").value
        .split(/\\r?\\n/)
        .map(s => s.trim())
        .filter(Boolean);
      const res = await fetch("/api/ticker/config", {{
        method: "POST",
        headers: {{ "Content-Type": "application/json" }},
        body: JSON.stringify({{
          enabled: document.getElementById("tk-enabled").checked,
          speed: document.getElementById("tk-speed").value,
          rss_url: document.getElementById("tk-rss").value.trim(),
          custom_items: customLines,
          refresh: true
        }})
      }});
      const d = await res.json();
      if (res.ok) {{
        const cnt = (d.ticker && d.ticker.items) ? d.ticker.items.length : 0;
        msg.textContent = `✅ 반영 완료! 현재 ${{cnt}}개 뉴스/자막 항목이 TV 하단에 표시됩니다.`;
      }} else {{
        msg.className = "msg err";
        msg.textContent = "❌ 저장 실패";
      }}
    }}

    async function refreshTickerNow() {{
      const msg = document.getElementById("tk-msg");
      msg.className = "msg";
      msg.textContent = "최신 뉴스를 새로고침 중...";
      const res = await fetch("/api/ticker/refresh", {{ method: "POST", headers: {{ "Content-Type": "application/json" }}, body: "{{}}" }});
      const d = await res.json();
      if (res.ok) {{
        const cnt = (d.ticker && d.ticker.items) ? d.ticker.items.length : 0;
        msg.textContent = `🔄 새로고침 완료 (${{cnt}}개 항목)`;
      }}
    }}

    loadPresets();
    loadTickerConfig();
    loadSubscriptions();
  </script>
</body>
</html>"""
