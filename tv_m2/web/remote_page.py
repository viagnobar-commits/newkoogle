"""Smartphone Web Remote Control UI (/remote) with 2-way SSE Sync & Now Playing Bar."""


def render_remote_html() -> str:
    return """<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
  <title>TV 웹 리모컨 v5</title>
  <style>
    :root {
      --bg: #0b0f19;
      --card: #161d2f;
      --btn: #232d45;
      --btn-active: #38bdf8;
      --text: #f8fafc;
      --muted: #94a3b8;
      --danger: #ef4444;
      --gold: #facc15;
    }
    * { box-sizing: border-box; margin: 0; padding: 0; -webkit-tap-highlight-color: transparent; }
    body {
      background: var(--bg);
      color: var(--text);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Noto Sans KR", sans-serif;
      display: flex;
      justify-content: center;
      min-height: 100vh;
      padding: 14px;
    }
    .shell {
      width: 100%;
      max-width: 400px;
      background: var(--card);
      border-radius: 26px;
      padding: 18px;
      border: 1px solid rgba(255,255,255,0.08);
      box-shadow: 0 20px 50px rgba(0,0,0,0.5);
    }
    .header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 10px;
    }
    .header h1 { font-size: 17px; font-weight: 800; }
    .status-dot { font-size: 12px; color: #4ade80; }
    .now-playing {
      background: rgba(56, 189, 248, 0.10);
      border: 1px solid rgba(56, 189, 248, 0.28);
      border-radius: 14px;
      padding: 10px 12px;
      margin-bottom: 12px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      font-size: 12px;
      gap: 8px;
    }
    .now-playing .np-ch { font-weight: 700; color: #7dd3fc; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .now-playing .np-vol { color: var(--muted); flex-shrink: 0; }
    button {
      border: none;
      background: var(--btn);
      color: var(--text);
      border-radius: 14px;
      font-size: 14px;
      font-weight: 700;
      cursor: pointer;
      transition: transform 0.08s ease, background 0.12s ease;
    }
    button:active { transform: scale(0.95); background: var(--btn-active); color: #000; }
    .pin-box {
      display: flex;
      flex-direction: column;
      gap: 12px;
      padding: 24px 0;
      text-align: center;
    }
    .pin-box input {
      background: #0b0f19;
      border: 1px solid rgba(255,255,255,0.2);
      color: var(--text);
      font-size: 28px;
      letter-spacing: 10px;
      text-align: center;
      padding: 14px;
      border-radius: 14px;
    }
    .pin-btn { padding: 14px; background: var(--btn-active); color: #000; font-size: 16px; }
    .top-row {
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 8px;
      margin-bottom: 12px;
    }
    .top-row button { padding: 12px 6px; font-size: 13px; }
    .btn-power { background: rgba(239, 68, 68, 0.22); color: #fca5a5; }
    .rockers {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 10px;
      margin-bottom: 14px;
    }
    .rocker-col {
      background: rgba(255,255,255,0.04);
      border-radius: 18px;
      padding: 8px;
      display: flex;
      flex-direction: column;
      gap: 8px;
      text-align: center;
    }
    .rocker-col span { font-size: 11px; color: var(--muted); }
    .rocker-col button { padding: 12px; font-size: 18px; }
    .dpad {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 8px;
      max-width: 230px;
      margin: 0 auto 14px;
    }
    .dpad button { height: 52px; font-size: 17px; }
    .dpad .ok-btn { background: var(--btn-active); color: #000; border-radius: 50%; }
    .numpad {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 8px;
      margin-bottom: 12px;
    }
    .numpad button { padding: 11px; }
    .sleep-row {
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 6px;
      margin-bottom: 12px;
    }
    .sleep-row button { padding: 8px 4px; font-size: 12px; background: rgba(255,255,255,0.06); }
    .text-send {
      display: flex;
      gap: 8px;
      margin-bottom: 12px;
    }
    .text-send input {
      flex: 1;
      background: #0b0f19;
      border: 1px solid rgba(255,255,255,0.16);
      border-radius: 12px;
      padding: 10px 12px;
      color: var(--text);
      font-size: 13px;
    }
    .text-send button { padding: 10px 14px; background: var(--btn-active); color: #000; }
    .ch-tools {
      display: flex;
      gap: 6px;
      margin-bottom: 8px;
    }
    .ch-tools input {
      flex: 1;
      background: #0b0f19;
      border: 1px solid rgba(255,255,255,0.14);
      border-radius: 10px;
      padding: 7px 10px;
      color: var(--text);
      font-size: 12px;
    }
    .ch-tools button { padding: 7px 10px; font-size: 12px; }
    .ch-tools button.active { background: var(--gold); color: #000; }
    .channels-quick {
      display: flex;
      flex-direction: column;
      gap: 6px;
      max-height: 180px;
      overflow-y: auto;
    }
    .channels-quick button {
      text-align: left;
      padding: 9px 12px;
      font-size: 13px;
      background: rgba(255,255,255,0.05);
      display: flex;
      justify-content: space-between;
      align-items: center;
    }
    .channels-quick button.current {
      border: 1px solid var(--btn-active);
      background: rgba(56, 189, 248, 0.14);
    }
  </style>
</head>
<body>
  <div class="shell">
    <div class="header">
      <h1>📱 스마트 TV 리모컨</h1>
      <div class="status-dot" id="conn-status">🔒 PIN 필요</div>
    </div>

    <div id="pin-view" class="pin-box">
      <div style="color:var(--muted);font-size:14px;">TV 화면 좌측 상단의 4자리 PIN 번호를 입력하세요</div>
      <input id="pin-input" type="tel" maxlength="4" placeholder="0000" />
      <button class="pin-btn" onclick="pairPin()">TV 연결하기</button>
      <div id="pin-error" style="color:var(--danger);font-size:13px;"></div>
    </div>

    <div id="remote-view" style="display:none;">
      <div class="now-playing">
        <div class="np-ch" id="np-ch">📺 채널 연결 중...</div>
        <div class="np-vol" id="np-vol">🔊 70</div>
      </div>

      <div class="top-row">
        <button class="btn-power" onclick="cmd('POWER')">⏻ 전원</button>
        <button onclick="cmd('GUIDE')">📺 편성표</button>
        <button onclick="cmd('MUTE')">🔇 음소거</button>
        <button onclick="cmd('ASPECT')">📐 비율</button>
      </div>

      <div class="rockers">
        <div class="rocker-col">
          <button onclick="cmd('VOL_UP')">+</button>
          <span>볼륨 (VOL)</span>
          <button onclick="cmd('VOL_DOWN')">-</button>
        </div>
        <div class="rocker-col">
          <button onclick="cmd('CH_UP')">▲</button>
          <span>채널 (CH)</span>
          <button onclick="cmd('CH_DOWN')">▼</button>
        </div>
      </div>

      <div class="dpad">
        <button onclick="cmd('PREV_CH')" style="font-size:12px;">↩ 이전</button>
        <button onclick="cmd('DPAD_UP')">▲</button>
        <button onclick="cmd('FAV_TOGGLE')" style="font-size:14px;color:var(--gold);">★ 즐겨</button>
        <button onclick="cmd('DPAD_LEFT')">◀</button>
        <button class="ok-btn" onclick="cmd('OK')">OK</button>
        <button onclick="cmd('DPAD_RIGHT')">▶</button>
        <button onclick="cmd('BACK')" style="font-size:12px;">뒤로</button>
        <button onclick="cmd('DPAD_DOWN')">▼</button>
        <button onclick="cmd('TICKER_TOGGLE')" style="font-size:12px;">📰 자막</button>
      </div>

      <div class="numpad">
        <button onclick="cmd('CH_NUM', 1)">1</button>
        <button onclick="cmd('CH_NUM', 2)">2</button>
        <button onclick="cmd('CH_NUM', 3)">3</button>
        <button onclick="cmd('CH_NUM', 4)">4</button>
        <button onclick="cmd('CH_NUM', 5)">5</button>
        <button onclick="cmd('CH_NUM', 6)">6</button>
        <button onclick="cmd('CH_NUM', 7)">7</button>
        <button onclick="cmd('CH_NUM', 8)">8</button>
        <button onclick="cmd('CH_NUM', 9)">9</button>
      </div>

      <div class="sleep-row">
        <button onclick="cmd('SLEEP', 0)">⏰ 끔</button>
        <button onclick="cmd('SLEEP', 30)">⏰ 30분</button>
        <button onclick="cmd('SLEEP', 60)">⏰ 60분</button>
        <button onclick="cmd('SLEEP', 90)">⏰ 90분</button>
      </div>

      <div class="text-send">
        <input id="tv-text" type="text" placeholder="TV 화면에 메시지 전송..." />
        <button onclick="sendText()">전송</button>
      </div>

      <div class="ch-tools">
        <input id="ch-search" type="text" placeholder="빠른 채널 검색..." oninput="renderQuickChannels()" />
        <button id="fav-filter-btn" onclick="toggleFavFilter()">★만</button>
        <a href="/subscribe" target="_blank" style="text-decoration:none;"><button type="button" style="background:rgba(56,189,248,0.2);color:#7dd3fc;">+구독</button></a>
      </div>
      <div id="channels-quick" class="channels-quick"></div>
    </div>
  </div>

  <script>
    let savedPin = sessionStorage.getItem("tv_pin") || "";
    let cachedState = null;
    let onlyFav = false;
    let evtSource = null;

    async function pairPin() {
      const pin = document.getElementById("pin-input").value.trim();
      const res = await fetch("/api/pair", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ pin })
      });
      if (res.ok) {
        savedPin = pin;
        sessionStorage.setItem("tv_pin", pin);
        showRemote();
      } else {
        document.getElementById("pin-error").textContent = "PIN 번호가 일치하지 않습니다.";
      }
    }

    function toggleFavFilter() {
      onlyFav = !onlyFav;
      document.getElementById("fav-filter-btn").classList.toggle("active", onlyFav);
      renderQuickChannels();
    }

    function syncRemoteState(state) {
      cachedState = state;
      const channels = state.channels || [];
      const cur = channels[state.channel_index];
      document.getElementById("np-ch").textContent = state.power
        ? (cur ? `${cur.favorite ? "★ " : ""}CH ${cur.number} · ${cur.name}` : "채널 없음")
        : "⏻ 대기 모드 (Standby)";
      document.getElementById("np-vol").textContent = state.muted ? "🔇 음소거" : `🔊 ${state.volume}`;
      renderQuickChannels();
    }

    function renderQuickChannels() {
      const box = document.getElementById("channels-quick");
      const q = (document.getElementById("ch-search").value || "").trim().toLowerCase();
      const channels = (cachedState && cachedState.channels) || [];
      const curIdx = cachedState ? cachedState.channel_index : -1;
      box.innerHTML = "";
      channels.forEach((ch, idx) => {
        if (onlyFav && !ch.favorite) return;
        if (q && !ch.name.toLowerCase().includes(q)) return;
        const b = document.createElement("button");
        if (idx === curIdx) b.className = "current";
        const badge = ch.type === "live" ? "🔴" : "📁";
        const star = ch.favorite ? "★ " : "";
        b.innerHTML = `<span>${star}${badge} CH ${ch.number} · ${ch.name}</span><span style="color:var(--muted);font-size:11px;">${ch.category || ""}</span>`;
        b.onclick = () => cmd("CH_NUM", ch.number);
        box.appendChild(b);
      });
    }

    async function showRemote() {
      document.getElementById("pin-view").style.display = "none";
      document.getElementById("remote-view").style.display = "block";
      document.getElementById("conn-status").textContent = "🟢 연결됨";

      const res = await fetch("/api/state");
      const state = await res.json();
      syncRemoteState(state);

      if (!evtSource) {
        evtSource = new EventSource("/api/events");
        evtSource.onmessage = (e) => {
          const data = JSON.parse(e.data);
          if (data.payload) syncRemoteState(data.payload);
        };
      }
    }

    async function cmd(action, value = null) {
      const res = await fetch("/api/remote", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ pin: savedPin, action, value })
      });
      if (res.status === 401) {
        sessionStorage.removeItem("tv_pin");
        location.reload();
        return;
      }
      const data = await res.json();
      if (data.state) syncRemoteState(data.state);
    }

    function sendText() {
      const el = document.getElementById("tv-text");
      if (!el.value.trim()) return;
      cmd("TEXT_INPUT", el.value.trim());
      el.value = "";
    }

    if (savedPin) {
      fetch("/api/pair", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ pin: savedPin })
      }).then(r => { if (r.ok) showRemote(); });
    }
  </script>
</body>
</html>"""
