"""Responsive 10-foot & Mobile Touch TV Viewer UI (/tv) v5."""


def render_tv_html(remote_url: str, pin: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no, viewport-fit=cover" />
  <meta name="mobile-web-app-capable" content="yes" />
  <meta name="apple-mobile-web-app-capable" content="yes" />
  <title>Personal Internet TV v6.13 Preview 15</title>
  <script src="https://cdn.jsdelivr.net/npm/hls.js@1.5.18"></script>
  <script>
    if (typeof Hls === "undefined") {{
      document.write('<script src="https://unpkg.com/hls.js@1.5.18/dist/hls.min.js"><' + '/script>');
    }}
  </script>
  <style>
    :root {{
      --bg: #07090f;
      --panel: rgba(15, 20, 32, 0.90);
      --accent: #38bdf8;
      --accent-glow: rgba(56, 189, 248, 0.35);
      --live: #ef4444;
      --gold: #facc15;
      --text: #f8fafc;
      --muted: #94a3b8;
    }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; -webkit-tap-highlight-color: transparent; }}
    body {{
      background: var(--bg);
      color: var(--text);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Noto Sans KR", sans-serif;
      overflow: hidden;
      height: 100vh;
      height: 100dvh;
      width: 100vw;
      user-select: none;
      touch-action: manipulation;
    }}
    #tv-stage {{
      position: relative;
      width: 100vw;
      height: 100vh;
      height: 100dvh;
      background: #000;
      display: flex;
      align-items: center;
      justify-content: center;
    }}
    video {{
      width: 100%;
      height: 100%;
      object-fit: contain;
      background: #000;
    }}
    video.cover-mode {{ object-fit: cover; }}
    .watermark {{
      position: absolute;
      top: max(16px, env(safe-area-inset-top));
      right: max(16px, env(safe-area-inset-right));
      background: rgba(7, 9, 15, 0.72);
      backdrop-filter: blur(10px);
      border: 1px solid rgba(255,255,255,0.12);
      padding: 8px 14px;
      border-radius: 12px;
      text-align: right;
      z-index: 20;
    }}
    .watermark .ch-badge {{ font-size: 16px; font-weight: 700; color: var(--accent); }}
    .watermark .clock {{ font-size: 12px; color: var(--muted); margin-top: 2px; }}
    .pairing-badge {{
      position: absolute;
      top: max(16px, env(safe-area-inset-top));
      left: max(16px, env(safe-area-inset-left));
      background: rgba(7, 9, 15, 0.78);
      backdrop-filter: blur(10px);
      border: 1px solid rgba(56, 189, 248, 0.35);
      padding: 8px 14px;
      border-radius: 12px;
      z-index: 20;
      font-size: 13px;
      line-height: 1.55;
      max-width: calc(100vw - 180px);
    }}
    .pairing-badge strong {{ color: var(--accent); font-size: 15px; letter-spacing: 2px; }}
    .pairing-badge a, .pairing-badge button.mini-btn {{
      color: #7dd3fc;
      text-decoration: none;
      font-weight: 700;
      margin-left: 6px;
      padding: 2px 8px;
      border-radius: 6px;
      background: rgba(56, 189, 248, 0.16);
      border: none;
      cursor: pointer;
      font-size: 12px;
      display: inline-block;
    }}
    .num-osd {{
      position: absolute;
      top: 84px;
      right: 32px;
      background: rgba(15, 23, 42, 0.92);
      border: 2px solid var(--accent);
      color: var(--accent);
      font-size: 36px;
      font-weight: 900;
      padding: 8px 20px;
      border-radius: 14px;
      z-index: 45;
      display: none;
    }}
    .num-osd.visible {{ display: block; }}
    .osd-banner {{
      position: absolute;
      bottom: 84px;
      left: 36px;
      right: 36px;
      background: var(--panel);
      backdrop-filter: blur(14px);
      border: 1px solid rgba(255,255,255,0.14);
      border-radius: 18px;
      padding: 18px 24px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      z-index: 30;
      opacity: 0;
      transform: translateY(18px);
      transition: opacity 0.25s ease, transform 0.25s ease;
      pointer-events: none;
    }}
    .osd-banner.visible {{ opacity: 1; transform: translateY(0); }}
    .osd-left .ch-num {{ font-size: 13px; font-weight: 700; color: var(--accent); letter-spacing: 1px; }}
    .osd-left .ch-num.is-live {{ color: #fca5a5; }}
    .osd-left .ch-name {{ font-size: 24px; font-weight: 800; margin: 4px 0; }}
    .osd-left .ch-prog {{ font-size: 14px; color: var(--muted); }}
    .osd-right {{
      text-align: right;
      font-size: 13px;
      color: var(--muted);
      max-width: 340px;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }}
    .volume-osd {{
      position: absolute;
      right: 24px;
      top: 50%;
      transform: translateY(-50%);
      background: var(--panel);
      border: 1px solid rgba(255,255,255,0.14);
      border-radius: 16px;
      padding: 16px 12px;
      width: 64px;
      text-align: center;
      z-index: 35;
      opacity: 0;
      transition: opacity 0.2s ease;
      pointer-events: none;
    }}
    .volume-osd.visible {{ opacity: 1; }}
    .vol-track {{
      width: 8px;
      height: 120px;
      background: rgba(255,255,255,0.15);
      border-radius: 99px;
      margin: 10px auto;
      position: relative;
      overflow: hidden;
    }}
    .vol-fill {{
      position: absolute;
      bottom: 0;
      left: 0;
      right: 0;
      background: var(--accent);
      border-radius: 99px;
      transition: height 0.15s ease;
    }}
    .touch-controls {{
      position: absolute;
      bottom: max(14px, env(safe-area-inset-bottom));
      left: 50%;
      transform: translateX(-50%);
      background: rgba(11, 15, 25, 0.84);
      backdrop-filter: blur(14px);
      border: 1px solid rgba(255,255,255,0.16);
      border-radius: 999px;
      padding: 6px 10px;
      display: flex;
      align-items: center;
      gap: 6px;
      z-index: 35;
      transition: opacity 0.25s ease, transform 0.25s ease;
      max-width: 96vw;
      overflow-x: auto;
      scrollbar-width: none;
    }}
    .touch-controls::-webkit-scrollbar {{ display: none; }}
    body.ticker-on .touch-controls {{
      bottom: max(48px, calc(44px + env(safe-area-inset-bottom)));
    }}
    body.ticker-on .osd-banner {{
      bottom: 108px;
    }}
    .touch-controls.hidden {{
      opacity: 0;
      pointer-events: none;
      transform: translateX(-50%) translateY(16px);
    }}
    .news-ticker-bar {{
      position: absolute;
      left: 0;
      right: 0;
      bottom: 0;
      height: 36px;
      background: rgba(7, 10, 18, 0.90);
      backdrop-filter: blur(12px);
      border-top: 1px solid rgba(56, 189, 248, 0.38);
      display: flex;
      align-items: center;
      z-index: 32;
      overflow: hidden;
    }}
    .news-ticker-bar.hidden {{
      display: none;
    }}
    .ticker-badge {{
      flex-shrink: 0;
      height: 100%;
      padding: 0 14px;
      background: linear-gradient(90deg, #dc2626, #b91c1c);
      color: #fff;
      font-size: 12px;
      font-weight: 800;
      display: flex;
      align-items: center;
      gap: 6px;
      letter-spacing: 0.5px;
      z-index: 2;
      box-shadow: 4px 0 14px rgba(0,0,0,0.45);
    }}
    .ticker-viewport {{
      flex: 1;
      overflow: hidden;
      position: relative;
      height: 100%;
      display: flex;
      align-items: center;
    }}
    .ticker-track {{
      display: inline-flex;
      align-items: center;
      white-space: nowrap;
      will-change: transform;
      animation: tickerScroll var(--ticker-duration, 55s) linear infinite;
    }}
    .news-ticker-bar:hover .ticker-track {{
      animation-play-state: paused;
    }}
    @keyframes tickerScroll {{
      0% {{ transform: translateX(0); }}
      100% {{ transform: translateX(-50%); }}
    }}
    .ticker-item {{
      display: inline-flex;
      align-items: center;
      font-size: 14px;
      font-weight: 600;
      color: #f1f5f9;
      padding-right: 36px;
    }}
    .ticker-sep {{
      color: var(--accent);
      margin-right: 12px;
      font-weight: 800;
    }}
    .tc-btn {{
      border: none;
      background: rgba(255,255,255,0.08);
      color: var(--text);
      border-radius: 999px;
      padding: 9px 12px;
      font-size: 13px;
      font-weight: 700;
      cursor: pointer;
      white-space: nowrap;
      flex-shrink: 0;
    }}
    .tc-btn:active {{ background: var(--accent); color: #000; }}
    .tc-btn.primary {{ background: rgba(56, 189, 248, 0.22); color: #7dd3fc; }}
    .tc-btn.danger {{ background: rgba(239, 68, 68, 0.22); color: #fca5a5; }}
    .guide-overlay {{
      position: absolute;
      inset: 0;
      background: rgba(6, 9, 16, 0.94);
      backdrop-filter: blur(18px);
      z-index: 40;
      padding: 28px 40px;
      display: none;
      flex-direction: column;
    }}
    .guide-overlay.open {{ display: flex; }}
    .guide-header {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 14px;
      border-bottom: 1px solid rgba(255,255,255,0.12);
      padding-bottom: 12px;
      gap: 12px;
      flex-wrap: wrap;
    }}
    .guide-header h1 {{ font-size: 24px; }}
    .guide-toolbar {{
      display: flex;
      gap: 8px;
      margin-bottom: 14px;
      flex-wrap: wrap;
      align-items: center;
    }}
    .filter-tab {{
      border: 1px solid rgba(255,255,255,0.14);
      background: rgba(255,255,255,0.06);
      color: var(--text);
      padding: 7px 14px;
      border-radius: 999px;
      font-size: 13px;
      font-weight: 700;
      cursor: pointer;
    }}
    .filter-tab.active {{ background: var(--accent); color: #000; border-color: var(--accent); }}
    .guide-search {{
      flex: 1;
      min-width: 180px;
      background: #0b0f19;
      border: 1px solid rgba(255,255,255,0.18);
      border-radius: 999px;
      padding: 8px 14px;
      color: var(--text);
      font-size: 13px;
    }}
    .guide-close-btn {{
      border: none;
      background: rgba(255,255,255,0.12);
      color: var(--text);
      padding: 8px 14px;
      border-radius: 10px;
      font-weight: 700;
      cursor: pointer;
      font-size: 14px;
    }}
    .guide-list {{ display: flex; flex-direction: column; gap: 10px; overflow-y: auto; padding-bottom: 20px; }}
    .guide-item {{
      display: grid;
      grid-template-columns: 76px 96px 200px 1fr 110px 44px;
      align-items: center;
      gap: 12px;
      padding: 14px 18px;
      border-radius: 14px;
      background: rgba(255,255,255,0.04);
      border: 2px solid transparent;
      cursor: pointer;
      transition: all 0.15s ease;
    }}
    .guide-item.focused, .guide-item:hover {{
      background: rgba(56, 189, 248, 0.14);
      border-color: var(--accent);
      box-shadow: 0 0 20px var(--accent-glow);
    }}
    .guide-item .num {{ font-size: 20px; font-weight: 800; color: var(--accent); }}
    .guide-item .badge {{
      font-size: 11px;
      font-weight: 700;
      padding: 4px 8px;
      border-radius: 999px;
      text-align: center;
      background: rgba(56, 189, 248, 0.15);
      color: var(--accent);
    }}
    .guide-item .badge.live {{ background: rgba(239, 68, 68, 0.2); color: #fca5a5; }}
    .guide-item .name {{ font-size: 16px; font-weight: 700; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
    .guide-item .prog {{ font-size: 14px; color: #cbd5e1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
    .guide-item .time {{ font-size: 13px; color: var(--muted); text-align: right; }}
    .fav-btn {{ background: transparent; border: none; font-size: 20px; cursor: pointer; color: var(--muted); padding: 4px; }}
    .fav-btn.active {{ color: var(--gold); }}
    .standby-screen {{
      position: absolute;
      inset: 0;
      background: #020305;
      z-index: 60;
      display: none;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      color: var(--muted);
      gap: 12px;
      text-align: center;
      padding: 24px;
    }}
    .standby-screen.active {{ display: flex; }}
    .standby-wake-btn {{
      margin-top: 8px;
      border: 1px solid var(--accent);
      background: rgba(56, 189, 248, 0.16);
      color: var(--accent);
      padding: 12px 24px;
      border-radius: 999px;
      font-size: 15px;
      font-weight: 700;
      cursor: pointer;
    }}
    .toast-msg {{
      position: absolute;
      top: 86px;
      left: 50%;
      transform: translateX(-50%);
      background: rgba(15, 23, 42, 0.94);
      border: 1px solid var(--accent);
      padding: 10px 18px;
      border-radius: 999px;
      font-size: 14px;
      z-index: 50;
      opacity: 0;
      transition: opacity 0.25s ease;
      pointer-events: none;
      max-width: 90vw;
      text-align: center;
    }}
    .toast-msg.visible {{ opacity: 1; }}
    .unmute-hint {{
      position: absolute;
      bottom: 155px;
      left: 50%;
      transform: translateX(-50%);
      background: rgba(234, 179, 8, 0.94);
      color: #000;
      font-weight: 700;
      padding: 10px 18px;
      border-radius: 999px;
      z-index: 45;
      cursor: pointer;
      display: none;
      font-size: 13px;
      white-space: nowrap;
    }}
    .center-overlay {{
      position: absolute;
      inset: 0;
      display: none;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      gap: 14px;
      background: rgba(7, 9, 15, 0.72);
      backdrop-filter: blur(8px);
      z-index: 42;
      padding: 24px;
      text-align: center;
    }}
    .center-overlay.visible {{ display: flex; }}
    .center-overlay .co-title {{ font-size: 20px; font-weight: 800; color: var(--text); }}
    .center-overlay .co-desc {{ font-size: 14px; color: var(--muted); max-width: 440px; line-height: 1.5; }}
    .center-overlay .co-actions {{ display: flex; gap: 10px; flex-wrap: wrap; justify-content: center; }}
    .center-overlay .co-btn {{
      border: none;
      border-radius: 999px;
      padding: 12px 22px;
      font-size: 14px;
      font-weight: 800;
      cursor: pointer;
      background: var(--accent);
      color: #000;
    }}
    .center-overlay .co-btn.secondary {{
      background: rgba(255,255,255,0.12);
      color: var(--text);
    }}
    @media (max-width: 768px) {{
      .pairing-badge {{
        top: max(10px, env(safe-area-inset-top));
        left: max(10px, env(safe-area-inset-left));
        padding: 6px 10px;
        font-size: 11px;
        max-width: calc(100vw - 130px);
      }}
      .pairing-badge .desktop-only {{ display: none; }}
      .watermark {{
        top: max(10px, env(safe-area-inset-top));
        right: max(10px, env(safe-area-inset-right));
        padding: 6px 10px;
      }}
      .watermark .ch-badge {{ font-size: 13px; }}
      .watermark .clock {{ font-size: 11px; }}
      .osd-banner {{
        left: 12px;
        right: 12px;
        bottom: 74px;
        padding: 12px 14px;
        flex-direction: column;
        align-items: flex-start;
        gap: 6px;
      }}
      .osd-left .ch-name {{ font-size: 18px; }}
      .osd-left .ch-prog {{ font-size: 12px; }}
      .osd-right {{ display: none; }}
      .guide-overlay {{ padding: 16px; }}
      .guide-header h1 {{ font-size: 18px; }}
      .guide-header .desktop-only {{ display: none; }}
      .guide-item {{ grid-template-columns: 58px 1fr 38px; gap: 6px 10px; padding: 12px; }}
      .guide-item .badge {{ grid-column: 1; font-size: 10px; }}
      .guide-item .name {{ grid-column: 2; font-size: 15px; }}
      .guide-item .fav-btn {{ grid-column: 3; grid-row: 1 / span 2; }}
      .guide-item .prog {{ grid-column: 1 / span 2; font-size: 12px; }}
      .guide-item .time {{ display: none; }}
    }}
  </style>
</head>
<body>
  <div id="tv-stage">
    <video id="tv-player" autoplay muted playsinline></video>
    <canvas id="test-pattern-canvas" style="display:none;width:100%;height:100%;object-fit:contain;background:#000;"></canvas>
    <iframe id="yt-embed-player" style="display:none;width:100%;height:100%;border:none;background:#000;" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen></iframe>

    <div class="pairing-badge">
      <div>
        📱 <span class="desktop-only">리모컨: <b>{remote_url}</b></span>
        <button class="mini-btn" onclick="copyRemoteUrl()">🔗 리모컨 주소복사</button>
        <button class="mini-btn" style="background:rgba(56,189,248,0.2);color:#7dd3fc;" onclick="selectYoutubeMenu('news')">📰 유튜브 뉴스</button>
        <button class="mini-btn" style="background:rgba(74,222,128,0.2);color:#86efac;" onclick="selectYoutubeMenu('nature')">🌿 유튜브 자연</button>
        <button class="mini-btn" style="background:rgba(250,204,21,0.2);color:#fde047;" onclick="playBuiltInTestBroadcast()">📺 시험용 방송</button>
        <button class="mini-btn" onclick="loadKrPreset()">🇰🇷 한국방송 불러오기</button>
        <a href="/subscribe" target="_blank">📡 구독 관리</a>
      </div>
      <div>🔑 PIN: <strong id="pin-display">{pin}</strong> <span id="sleep-badge" style="color:#facc15;font-weight:700;"></span> <span class="desktop-only">&nbsp;|&nbsp; ↑↓ 채널 · ←→ 볼륨 · 0 이전채널 · G 편성표</span></div>
    </div>

    <div class="watermark">
      <div class="ch-badge" id="wm-ch">CH 1</div>
      <div class="clock" id="wm-clock">--:--:--</div>
    </div>

    <div id="num-osd" class="num-osd"></div>

    <div id="center-overlay" class="center-overlay">
      <div id="co-title" class="co-title">📺 TV 재생 준비 중</div>
      <div id="co-desc" class="co-desc"></div>
      <div class="co-actions">
        <a id="official-live-link" class="co-btn" style="display:none" target="_blank" rel="noopener noreferrer">공식 방송 페이지 (Chrome 권장)</a>
        <button class="co-btn" onclick="retryCurrentBroadcast()">▶ 재생 / 다시 시도</button>
        <button id="btn-yt-embed" class="co-btn secondary" style="display:none;background:rgba(239,68,68,0.22);color:#fca5a5;" onclick="switchToYoutubeEmbed()">🎬 유튜브 공식 플레이어로 보기</button>
        <button class="co-btn secondary" onclick="sendLocalCommand('CH_UP')">⏭ 다음 채널</button>
        <button class="co-btn secondary" style="background:rgba(56,189,248,0.22);color:#7dd3fc;" onclick="runQuickDiag()">🩺 연결 점검</button>
        <button class="co-btn secondary" style="background:rgba(250,204,21,0.22);color:#fde047;" onclick="playBuiltInTestBroadcast()">📺 시험용 방송 보기</button>
        <button class="co-btn secondary" style="background:rgba(239,68,68,0.22);color:#fca5a5;" onclick="pruneCurrentBrokenChannel()">🗑 채널 삭제 (확인 필요)</button>
      </div>
    </div>

    <div id="unmute-hint" class="unmute-hint" onclick="enableAudio()">
      🔊 브라우저 정책으로 음소거됨 (터치하여 소리 켜기)
    </div>

    <div id="toast-msg" class="toast-msg"></div>

    <div id="osd-banner" class="osd-banner">
      <div class="osd-left">
        <div class="ch-num" id="osd-num">CH 01 · LIVE</div>
        <div class="ch-name" id="osd-name">채널 로딩 중...</div>
        <div class="ch-prog" id="osd-prog">편성 정보를 불러오는 중입니다</div>
      </div>
      <div class="osd-right">
        <div>XMLTV EPG 연동됨</div>
        <div id="osd-file" style="margin-top:4px;"></div>
      </div>
    </div>

    <div id="volume-osd" class="volume-osd">
      <div id="vol-icon">🔊</div>
      <div class="vol-track"><div id="vol-fill" class="vol-fill" style="height:70%"></div></div>
      <div id="vol-text" style="font-size:13px;font-weight:700;">70</div>
    </div>

    <div id="touch-controls" class="touch-controls">
      <button class="tc-btn" onclick="sendLocalCommand('PREV_CH')">↩ 이전</button>
      <button class="tc-btn" onclick="sendLocalCommand('CH_DOWN')">◀ CH-</button>
      <button class="tc-btn primary" onclick="sendLocalCommand('GUIDE')">📺 편성표</button>
      <button class="tc-btn" onclick="sendLocalCommand('CH_UP')">CH+ ▶</button>
      <button class="tc-btn" onclick="sendLocalCommand('VOL_DOWN')">🔉-</button>
      <button class="tc-btn" onclick="sendLocalCommand('VOL_UP')">🔊+</button>
      <button class="tc-btn" onclick="sendLocalCommand('MUTE')">🔇</button>
      <button class="tc-btn" onclick="sendLocalCommand('ASPECT')">📐 비율</button>
      <button class="tc-btn" onclick="sendLocalCommand('TICKER_TOGGLE')">📰 자막</button>
      <button class="tc-btn" onclick="toggleFullscreen()">⛶ 전체</button>
      <button class="tc-btn" onclick="saveSpeedReport()">속도 진단</button>
      <button class="tc-btn danger" onclick="sendLocalCommand('POWER')">⏻</button>
    </div>

    <div id="news-ticker-bar" class="news-ticker-bar">
      <div class="ticker-badge" id="ticker-badge">🔴 실시간 뉴스</div>
      <div class="ticker-viewport">
        <div class="ticker-track" id="ticker-track">
          <span class="ticker-item"><span class="ticker-sep">◆</span>실시간 뉴스 피드를 불러오는 중입니다...</span>
          <span class="ticker-item"><span class="ticker-sep">◆</span>실시간 뉴스 피드를 불러오는 중입니다...</span>
        </div>
      </div>
    </div>

    <div id="guide-overlay" class="guide-overlay">
      <div class="guide-header">
        <div>
          <h1>📺 TV 채널 편성표</h1>
          <span class="desktop-only" style="color:var(--muted);font-size:13px;">↑/↓ 이동 · ←/→ 필터 · Enter 시청 · G/Esc 닫기</span>
        </div>
        <button class="guide-close-btn" onclick="sendLocalCommand('BACK')">✕ 닫기</button>
      </div>
      <div class="guide-toolbar">
        <button class="filter-tab active" data-filter="all" onclick="setFilter('all', this)">전체</button>
        <button class="filter-tab" data-filter="fav" onclick="setFilter('fav', this)">★ 즐겨찾기</button>
        <button class="filter-tab" data-filter="live" onclick="setFilter('live', this)">🔴 LIVE</button>
        <button class="filter-tab" data-filter="yt_news" onclick="setFilter('yt_news', this)">📰 유튜브 뉴스</button>
        <button class="filter-tab" data-filter="yt_nature" onclick="setFilter('yt_nature', this)">🌿 유튜브 자연</button>
        <button class="filter-tab" data-filter="local" onclick="setFilter('local', this)">📁 로컬</button>
        <input id="guide-search" class="guide-search" type="text" placeholder="채널 이름 검색..." oninput="renderGuide()" />
      </div>
      <div id="guide-list" class="guide-list"></div>
    </div>

    <div id="standby-screen" class="standby-screen">
      <div style="font-size:48px;">⏻</div>
      <div style="font-size:20px;color:#e2e8f0;">TV 대기 모드 (Standby)</div>
      <div>리모컨의 전원 버튼(또는 P 키)을 눌러 다시 켜세요</div>
      <button class="standby-wake-btn" onclick="sendLocalCommand('POWER')">⏻ TV 전원 켜기</button>
    </div>
  </div>

  <script>
    const REMOTE_URL = "{remote_url}";
    const FILTERS = ["all", "fav", "live", "yt_news", "yt_nature", "local"];
    const player = document.getElementById("tv-player");
    const tvStage = document.getElementById("tv-stage");
    const osdBanner = document.getElementById("osd-banner");
    const volOsd = document.getElementById("volume-osd");
    const numOsd = document.getElementById("num-osd");
    const guideOverlay = document.getElementById("guide-overlay");
    const guideList = document.getElementById("guide-list");
    const standbyScreen = document.getElementById("standby-screen");
    const toastMsg = document.getElementById("toast-msg");
    const unmuteHint = document.getElementById("unmute-hint");
    const touchControls = document.getElementById("touch-controls");
    const newsTickerBar = document.getElementById("news-ticker-bar");
    const tickerTrack = document.getElementById("ticker-track");
    const tickerBadge = document.getElementById("ticker-badge");

    let tvState = null;
    let epgData = null;
    let focusedChannelNumber = 1;
    let guideFilter = "all";
    let osdTimer = null;
    let volTimer = null;
    let toastTimer = null;
    let controlsTimer = null;
    let numBuffer = "";
    let numTimer = null;
    let currentChannelKey = "";
    const centerOverlay = document.getElementById("center-overlay");
    const testCanvas = document.getElementById("test-pattern-canvas");
    const ytEmbedPlayer = document.getElementById("yt-embed-player");
    const btnYtEmbed = document.getElementById("btn-yt-embed");
    let currentYoutubeEmbedUrl = "";
    let testCanvasTimer = null;
    let hlsInstance = null;
    let autoplayMuted = true;
    let consecutiveFailures = 0;
    let autoSkipTimer = null;
    let stallTimer = null;

    function updateClock() {{
      const now = new Date();
      document.getElementById("wm-clock").textContent = now.toLocaleTimeString("ko-KR", {{ hour12: false }});
    }}
    setInterval(updateClock, 1000);
    updateClock();

    function isYoutubeCategory(ch, kind) {{
      const cat = (ch.category || "").toLowerCase();
      const name = (ch.name || "").toLowerCase();
      if (kind === "news") {{
        return cat.includes("뉴스") || cat.includes("news") || name.includes("뉴스") || name.includes("france 24") || name.includes("dw news") || name.includes("euronews");
      }}
      if (kind === "nature") {{
        return cat.includes("자연") || cat.includes("우주") || cat.includes("nature") || name.includes("자연") || name.includes("nature") || name.includes("nasa");
      }}
      return false;
    }}

    async function selectYoutubeMenu(kind) {{
      const label = kind === "news" ? "📰 유튜브 뉴스" : "🌿 유튜브 자연";
      const presetId = kind === "news" ? "youtube-news-pack" : "youtube-nature-pack";
      let matches = (tvState && tvState.channels) ? tvState.channels.filter(c => isYoutubeCategory(c, kind)) : [];
      if (!matches.length) {{
        showToast(`${{label}} 채널을 불러오는 중...`);
        try {{
          const res = await fetch("/api/presets/apply", {{
            method: "POST",
            headers: {{ "Content-Type": "application/json" }},
            body: JSON.stringify({{ id: presetId }})
          }});
          if (res.ok) {{
            const stateRes = await fetch("/api/state");
            tvState = await stateRes.json();
            matches = (tvState.channels || []).filter(c => isYoutubeCategory(c, kind));
          }}
        }} catch (e) {{}}
      }}
      if (!matches.length) {{
        showToast(`⚠️ ${{label}} 채널을 찾을 수 없습니다.`);
        return;
      }}
      setFilter(kind === "news" ? "yt_news" : "yt_nature", null);
      const curCh = tvState && tvState.channels ? tvState.channels[tvState.channel_index] : null;
      const curPos = curCh ? matches.findIndex(c => c.number === curCh.number) : -1;
      const target = curPos >= 0 ? matches[(curPos + 1) % matches.length] : matches[0];
      showToast(`${{label}} · CH ${{target.number}} ${{target.name}}`);
      sendLocalCommand("CH_NUM", target.number);
    }}

    async function loadKrPreset() {{
      showToast("📡 한국 공개 방송 목록을 불러오는 중...");
      try {{
        const res = await fetch("/api/presets/apply", {{
          method: "POST",
          headers: {{ "Content-Type": "application/json" }},
          body: JSON.stringify({{ id: "kr-public-iptv" }})
        }});
        const d = await res.json();
        if (res.ok) {{
          showToast("✅ 한국 공개 방송 불러오기 완료! 편성표(G)나 CH+로 시청하세요.");
        }} else {{
          showToast("⚠️ 불러오기 실패: " + (d.error || "인터넷 연결 확인"));
        }}
      }} catch (e) {{
        showToast("⚠️ 서버 연결 오류");
      }}
    }}

    function copyRemoteUrl() {{
      if (navigator.clipboard) {{
        navigator.clipboard.writeText(REMOTE_URL).then(() => showToast("🔗 리모컨 주소 복사됨: " + REMOTE_URL));
      }} else {{
        showToast("리모컨 주소: " + REMOTE_URL);
      }}
    }}

    function showTouchControls() {{
      touchControls.classList.remove("hidden");
      clearTimeout(controlsTimer);
      controlsTimer = setTimeout(() => touchControls.classList.add("hidden"), 4500);
    }}

    function toggleFullscreen() {{
      if (!document.fullscreenElement) {{
        (document.documentElement.requestFullscreen || tvStage.requestFullscreen).call(document.documentElement).catch(() => {{}});
      }} else {{
        document.exitFullscreen().catch(() => {{}});
      }}
    }}

    let touchStartY = null;
    tvStage.addEventListener("touchstart", (e) => {{
      if (e.target.closest("#guide-overlay") || e.target.closest("#touch-controls") || e.target.closest(".pairing-badge")) return;
      touchStartY = e.touches[0].clientY;
      showTouchControls();
    }}, {{ passive: true }});

    tvStage.addEventListener("touchend", (e) => {{
      if (touchStartY === null) return;
      const dy = e.changedTouches[0].clientY - touchStartY;
      touchStartY = null;
      if (Math.abs(dy) > 65 && !(tvState && tvState.guide_open)) {{
        sendLocalCommand(dy < 0 ? "CH_UP" : "CH_DOWN");
      }}
    }}, {{ passive: true }});

    player.addEventListener("click", () => {{
      if (player.paused && tvState && tvState.power && currentChannelKey !== "__BUILTIN_TEST__") {{
        manualPlayCurrent();
      }} else if (autoplayMuted && !(tvState && tvState.muted)) {{
        enableAudio();
      }}
    }});

    tvStage.addEventListener("mousemove", showTouchControls);
    showTouchControls();

    function showOsd() {{
      osdBanner.classList.add("visible");
      clearTimeout(osdTimer);
      osdTimer = setTimeout(() => osdBanner.classList.remove("visible"), 4000);
    }}

    function showVolOsd() {{
      volOsd.classList.add("visible");
      clearTimeout(volTimer);
      volTimer = setTimeout(() => volOsd.classList.remove("visible"), 2200);
    }}

    function showToast(msg) {{
      toastMsg.textContent = msg;
      toastMsg.classList.add("visible");
      clearTimeout(toastTimer);
      toastTimer = setTimeout(() => toastMsg.classList.remove("visible"), 3800);
    }}

    function officialYoutubeUrl(ch) {{
      try {{
        const u = new URL(ch.url);
        if (u.protocol === "https:" && !u.username && !u.password && ["www.youtube.com", "youtube.com", "m.youtube.com", "youtu.be"].includes(u.hostname)) return u.href;
      }} catch (e) {{}}
      return "";
    }}
    function retryCurrentBroadcast() {{
      const ch = tvState && tvState.channels[tvState.channel_index];
      if (ch && tvState.power) loadChannelStream(ch, tvState);
    }}
    function showCenterOverlay(title, desc) {{
      document.getElementById("co-title").textContent = title;
      document.getElementById("co-desc").textContent = desc || "";
      const link = document.getElementById("official-live-link");
      const ch = tvState && tvState.channels[tvState.channel_index];
      const official = ch ? officialYoutubeUrl(ch) : "";
      link.style.display = official ? "inline-block" : "none";
      if (official) link.href = official; else link.removeAttribute("href");
      centerOverlay.classList.add("visible");
    }}

    function hideCenterOverlay() {{
      centerOverlay.classList.remove("visible");
    }}

    function scheduleAutoSkip(failedCh) {{
      clearTimeout(autoSkipTimer);
      if (!tvState || !tvState.channels || tvState.channels.length <= 1) return;
      showCenterOverlay("⚠️ 방송 연결 실패", "채널을 보존합니다. 다시 시도하거나 다음 채널을 선택하세요.");
      return;
      consecutiveFailures += 1;
      if (consecutiveFailures >= tvState.channels.length) {{
        showToast("⚠️ 외부 실시간 채널에 연결할 수 없어 시험용 방송 화면으로 전환합니다.");
        playBuiltInTestBroadcast();
        return;
      }}
      showToast(`⏭ 연결되지 않는 채널(${{failedCh.name}}) 건너뛰는 중...`);
      autoSkipTimer = setTimeout(() => {{
        if (tvState && tvState.channels[tvState.channel_index] && tvState.channels[tvState.channel_index].url === failedCh.url) {{
          sendLocalCommand("CH_UP");
        }}
      }}, 2000);
    }}

    async function runQuickDiag() {{
      showCenterOverlay("🩺 실시간 채널 연결 점검 중...", "등록된 채널들이 현재 PC에서 접속 가능한지 확인하고 있습니다 (최대 8초)...");
      try {{
        const res = await fetch("/api/subscriptions/check", {{
          method: "POST",
          headers: {{ "Content-Type": "application/json" }},
          body: JSON.stringify({{ auto_prune: false }})
        }});
        const d = await res.json();
        const rows = d.results || [];
        const okRows = rows.filter(r => r.ok);
        if (!rows.length) {{
          showCenterOverlay("🩺 점검 결과", "등록된 실시간 채널이 없습니다. '📺 시험용 방송 보기' 또는 '📡 구독 관리'를 이용해 주세요.");
          return;
        }}
        if (!okRows.length) {{
          const firstErr = rows[0] ? `${{rows[0].name}}: ${{rows[0].reason}}` : "연결 실패";
          showCenterOverlay("⚠️ 모든 외부 채널 연결 실패 (0/" + rows.length + ")", "방화벽·백신·네트워크가 외부 방송 접속을 차단하고 있을 수 있습니다. (" + firstErr + ")");
          return;
        }}
        const firstOk = okRows[0];
        showToast(`🟢 ${{okRows.length}}개 채널 정상! CH ${{firstOk.number}} (${{firstOk.name}})로 이동합니다.`);
        hideCenterOverlay();
        sendLocalCommand("CH_NUM", firstOk.number);
      }} catch (e) {{
        showCenterOverlay("⚠️ 점검 오류", "서버와 통신하지 못했습니다.");
      }}
    }}

    async function pruneCurrentBrokenChannel() {{
      if (!tvState || !tvState.channels) return;
      const ch = tvState.channels[tvState.channel_index];
      if (!ch || !ch.url) return;
      if (!confirm("이 채널을 삭제할까요?")) return;
      clearTimeout(autoSkipTimer);
      const res = await fetch("/api/subscriptions/prune_one", {{
        method: "POST",
        headers: {{ "Content-Type": "application/json" }},
        body: JSON.stringify({{ url: ch.url, confirm: true }})
      }});
      if (res.ok) {{
        showToast(`🗑 '${{ch.name}}' 채널을 목록에서 삭제했습니다.`);
        hideCenterOverlay();
      }}
    }}

    player.addEventListener("playing", () => {{
      consecutiveFailures = 0;
      clearTimeout(autoSkipTimer);
      clearTimeout(stallTimer);
      hideCenterOverlay();
    }});
    player.addEventListener("canplay", () => {{
      if (player.readyState >= 2 && !player.paused) {{
        hideCenterOverlay();
      }}
    }});

    function enableAudio() {{
      autoplayMuted = false;
      player.muted = tvState ? tvState.muted : false;
      unmuteHint.style.display = "none";
      if (player.paused && tvState && tvState.power) {{
        player.play().catch(() => {{}});
      }}
    }}

    function manualPlayCurrent() {{
      autoplayMuted = false;
      player.muted = tvState ? tvState.muted : false;
      unmuteHint.style.display = "none";
      hideCenterOverlay();
      // If stream is already loaded/attached, play synchronously inside click gesture so Chrome allows it immediately
      if (hlsInstance || player.currentSrc || player.src) {{
        const p = player.play();
        if (p && typeof p.catch === "function") {{
          p.catch(() => {{
            player.muted = true;
            autoplayMuted = true;
            player.play().then(() => {{
              unmuteHint.style.display = "block";
            }}).catch(() => {{
              if (tvState && tvState.channels && tvState.channels[tvState.channel_index]) {{
                loadChannelStream(tvState.channels[tvState.channel_index], tvState);
              }}
            }});
          }});
        }}
        return;
      }}
      if (tvState && tvState.channels && tvState.channels[tvState.channel_index]) {{
        loadChannelStream(tvState.channels[tvState.channel_index], tvState);
      }}
    }}

    player.addEventListener("playing", () => {{
      hideCenterOverlay();
      if (autoplayMuted && !(tvState && tvState.muted)) {{
        unmuteHint.style.display = "block";
      }}
    }});

    player.addEventListener("error", () => {{
      if (tvState && tvState.power && currentChannelKey) {{
        showCenterOverlay("⚠️ 영상을 재생할 수 없습니다", "파일 형식이 지원되지 않거나 스트림 주소에 연결할 수 없습니다. 다음 채널로 이동하거나 다시 시도해 보세요.");
      }}
    }});

    function setFilter(f, btn) {{
      guideFilter = f;
      document.querySelectorAll(".filter-tab").forEach(el => {{
        el.classList.toggle("active", el.dataset.filter === f);
      }});
      const filtered = getFilteredChannels();
      if (filtered.length > 0 && !filtered.some(c => c.number === focusedChannelNumber)) {{
        focusedChannelNumber = filtered[0].number;
      }}
      renderGuide();
    }}

    function getFilteredChannels() {{
      if (!tvState || !tvState.channels) return [];
      const q = (document.getElementById("guide-search").value || "").trim().toLowerCase();
      return tvState.channels.filter(ch => {{
        if (guideFilter === "fav" && !ch.favorite) return false;
        if (guideFilter === "live" && ch.type !== "live") return false;
        if (guideFilter === "yt_news" && !isYoutubeCategory(ch, "news")) return false;
        if (guideFilter === "yt_nature" && !isYoutubeCategory(ch, "nature")) return false;
        if (guideFilter === "local" && ch.type !== "local") return false;
        if (q && !ch.name.toLowerCase().includes(q)) return false;
        return true;
      }});
    }}

    function findCurrentProgramme(channelId) {{
      if (!epgData || !epgData.programmes) return null;
      const nowSec = Math.floor(Date.now() / 1000);
      return (
        epgData.programmes.find(p => p.channel === channelId && p.start_ts <= nowSec && nowSec < p.stop_ts) ||
        epgData.programmes.find(p => p.channel === channelId) ||
        null
      );
    }}

    function renderGuide() {{
      if (!tvState || !tvState.channels) return;
      guideList.innerHTML = "";
      const filtered = getFilteredChannels();

      if (filtered.length === 0) {{
        guideList.innerHTML = '<div style="color:var(--muted);padding:24px;text-align:center;">표시할 채널이 없습니다.</div>';
        return;
      }}

      filtered.forEach((ch) => {{
        const prog = findCurrentProgramme(ch.id);
        const isLive = ch.type === "live";
        const item = document.createElement("div");
        const isFocused = ch.number === focusedChannelNumber;
        item.className = "guide-item" + (isFocused ? " focused" : "");
        item.innerHTML = `
          <div class="num">CH ${{String(ch.number).padStart(2, "0")}}</div>
          <div class="badge ${{isLive ? "live" : ""}}">${{isLive ? "🔴 LIVE" : "📁 로컬"}}</div>
          <div class="name">${{ch.name}}</div>
          <div class="prog">${{prog ? prog.title : ch.name}}</div>
          <div class="time">${{isLive ? "실시간" : (prog ? prog.start_label + "~" + prog.stop_label : "24H")}}</div>
          <button class="fav-btn ${{ch.favorite ? "active" : ""}}" title="즐겨찾기">${{ch.favorite ? "★" : "☆"}}</button>
        `;
        item.querySelector(".fav-btn").onclick = (ev) => {{
          ev.stopPropagation();
          sendLocalCommand("FAV_TOGGLE", ch.number);
        }};
        item.onclick = () => sendLocalCommand("CH_NUM", ch.number);
        guideList.appendChild(item);
        if (isFocused) {{
          item.scrollIntoView({{ block: "nearest" }});
        }}
      }});
    }}

    function buildProxyUrl(ch) {{
      let u = "/api/proxy?url=" + encodeURIComponent(ch.url);
      if (ch.user_agent) u += "&ua=" + encodeURIComponent(ch.user_agent);
      if (ch.referer) u += "&ref=" + encodeURIComponent(ch.referer);
      return u;
    }}

    async function resolvePlayableUrl(ch, forceProxy = null) {{
      if (ch.stream_type === "streamlink" || officialYoutubeUrl(ch)) {{
        showToast("🎬 유튜브/플랫폼 실시간 스트림 연결 중...");
        const useProxy = forceProxy !== null ? forceProxy : true;
        const res = await fetch("/api/streamlink/resolve", {{
          method: "POST",
          headers: {{ "Content-Type": "application/json" }},
          body: JSON.stringify({{ url: ch.url, use_proxy: useProxy, local_hls: true }})
        }});
        const d = await res.json();
        if (!res.ok) {{
          const err = new Error(d.error || "플랫폼 스트림 연결 실패");
          err.installing = Boolean(d.installing);
          throw err;
        }}
        return {{ url: d.url, mode: d.mode || "hls_url", isHls: d.is_hls !== undefined ? Boolean(d.is_hls) : true, embedUrl: d.embed_url || "", usedProxy: useProxy }};
      }}
      if (ch.stream_type === "rtsp" || ch.stream_type === "transcode_local") {{
        showToast("⚙️ FFmpeg 실시간 HLS 변환 시작 중...");
        const res = await fetch("/api/transcode/start", {{
          method: "POST",
          headers: {{ "Content-Type": "application/json" }},
          body: JSON.stringify({{ url: ch.url }})
        }});
        const d = await res.json();
        if (!res.ok) {{
          throw new Error(d.error || "FFmpeg 변환 실패");
        }}
        return {{ url: d.hls_url, isHls: true, usedProxy: false }};
      }}
      const useProxy = forceProxy !== null ? forceProxy : true;
      const isHlsGuess = ch.stream_type === "hls" || (ch.type === "live" && !/\\.(mp4|webm|mov|m4v)(\\?|$)/i.test(ch.url));
      if (ch.type === "live" && useProxy) {{
        return {{ url: buildProxyUrl(ch), isHls: isHlsGuess, usedProxy: true }};
      }}
      return {{ url: ch.url, isHls: isHlsGuess, usedProxy: false }};
    }}

    function safeStartPlay() {{
      player.muted = (tvState && tvState.muted) || autoplayMuted;
      const p = player.play();
      if (p && typeof p.catch === "function") {{
        p.catch((err) => {{
          if (err && err.name === "AbortError") return;
          player.muted = true;
          autoplayMuted = true;
          player.play().then(() => {{
            hideCenterOverlay();
            if (!(tvState && tvState.muted)) {{
              unmuteHint.style.display = "block";
            }}
          }}).catch((err2) => {{
            if (err2 && err2.name === "AbortError") return;
            showCenterOverlay("▶ TV 시청을 시작하려면 눌러주세요", "브라우저 자동 재생 제한으로 일시 정지되었습니다. 아래 '재생' 버튼을 눌러주세요.");
          }});
        }});
      }}
    }}

    function stopYoutubeEmbed() {{
      if (ytEmbedPlayer) {{
        ytEmbedPlayer.style.display = "none";
        if (ytEmbedPlayer.src && ytEmbedPlayer.src !== "about:blank") {{
          ytEmbedPlayer.src = "about:blank";
        }}
      }}
    }}

    function switchToYoutubeEmbed(embedUrl = null) {{
      const targetUrl = embedUrl || currentYoutubeEmbedUrl;
      if (!targetUrl) return false;
      clearTimeout(stallTimer);
      clearTimeout(autoSkipTimer);
      stopTestPattern();
      if (hlsInstance) {{
        hlsInstance.destroy();
        hlsInstance = null;
      }}
      player.pause();
      player.style.display = "none";
      hideCenterOverlay();
      unmuteHint.style.display = "none";
      ytEmbedPlayer.src = targetUrl;
      ytEmbedPlayer.style.display = "block";
      consecutiveFailures = 0;
      showToast("🎬 유튜브 공식 플레이어로 재생합니다 (음소거 시 화면 좌하단 스피커를 누르세요)");
      return true;
    }}

    function stopTestPattern() {{
      if (testCanvasTimer) {{
        clearInterval(testCanvasTimer);
        testCanvasTimer = null;
      }}
      testCanvas.style.display = "none";
      stopYoutubeEmbed();
      player.style.display = "block";
    }}

    function startCanvasTestPattern(reason = "내장 시험용 방송 화면") {{
      stopTestPattern();
      if (hlsInstance) {{
        hlsInstance.destroy();
        hlsInstance = null;
      }}
      player.pause();
      player.style.display = "none";
      testCanvas.style.display = "block";
      hideCenterOverlay();
      const ctx2d = testCanvas.getContext("2d");
      testCanvas.width = 1280;
      testCanvas.height = 720;
      const bars = ["#e2e8f0", "#facc15", "#22d3ee", "#4ade80", "#e879f9", "#ef4444", "#3b82f6"];
      const draw = () => {{
        const w = testCanvas.width;
        const h = testCanvas.height;
        const bw = w / bars.length;
        bars.forEach((c, i) => {{
          ctx2d.fillStyle = c;
          ctx2d.fillRect(i * bw, 0, bw + 1, h * 0.72);
        }});
        ctx2d.fillStyle = "#0b0f19";
        ctx2d.fillRect(0, h * 0.72, w, h * 0.28);
        ctx2d.fillStyle = "#38bdf8";
        ctx2d.font = "bold 38px sans-serif";
        ctx2d.textAlign = "center";
        ctx2d.fillText("PERSONAL INTERNET TV · 시험용 방송 테스트 화면 (정상 작동)", w / 2, h * 0.82);
        ctx2d.fillStyle = "#f8fafc";
        ctx2d.font = "24px monospace";
        ctx2d.fillText(reason + "  |  " + new Date().toLocaleTimeString("ko-KR", {{ hour12: false }}), w / 2, h * 0.90);
      }};
      draw();
      testCanvasTimer = setInterval(draw, 1000);
    }}

    function playBuiltInTestBroadcast() {{
      clearTimeout(autoSkipTimer);
      stopTestPattern();
      hideCenterOverlay();
      if (hlsInstance) {{
        hlsInstance.destroy();
        hlsInstance = null;
      }}
      playbackGeneration++;
      clearTimeout(stallTimer);
      currentChannelKey = "__BUILTIN_TEST__";
      document.getElementById("wm-ch").textContent = "TEST · 시험용 방송";
      document.getElementById("osd-num").textContent = "TEST · 내장 시험용 방송";
      document.getElementById("osd-name").textContent = "시험용 방송 화면 (로컬/컬러바)";
      document.getElementById("osd-prog").textContent = "인터넷/외부 스트림과 무관하게 TV 화면 동작을 확인합니다.";
      showOsd();
      player.loop = true;
      player.src = "/media/01_Sample_News_24.mp4";
      player.onerror = () => startCanvasTestPattern("로컬 샘플 대신 내장 컬러바 표시");
      player.play().then(() => {{
        showToast("📺 내장 시험용 방송(샘플 영상)을 재생합니다.");
      }}).catch(() => {{
        player.muted = true;
        player.play().then(() => {{
          unmuteHint.style.display = "block";
          showToast("📺 내장 시험용 방송(음소거)을 재생합니다.");
        }}).catch(() => startCanvasTestPattern("실시간 컬러바 테스트 패턴"));
      }});
    }}

    let playbackGeneration = 0;

    let speedCurrent = null;
    const speedHistory = [];
    function beginSpeed(ch, retry) {{
      if (retry && speedCurrent && speedCurrent.status === 'pending') {{ speedCurrent.retries++; return; }}
      if (speedCurrent && speedCurrent.status === 'pending') speedCurrent.status = 'interrupted';
      speedCurrent = {{channel: String(ch.number), name: String(ch.name), started: performance.now(), date: new Date().toISOString(), status: 'pending', resolveMs: null, firstFrameMs: null, playingMs: null, stalls: 0, stallMs: 0, stallStart: null, retries: 0, frameMethod: null}};
      speedHistory.push(speedCurrent);
      if (speedHistory.length > 100) speedHistory.shift();
    }}
    player.addEventListener('playing', () => {{
      const r = speedCurrent;
      if (!r || r.status === 'interrupted' || r.status === 'failed' || r.status === 'unmeasured') return;
      const t = performance.now();
      if (r.playingMs === null) {{
        r.playingMs = Math.round(t-r.started);
        r.status = 'playing';
        if (typeof player.requestVideoFrameCallback === 'function') {{
          const g = playbackGeneration;
          player.requestVideoFrameCallback(() => {{ if (speedCurrent === r && g === playbackGeneration) {{ r.firstFrameMs = Math.round(performance.now()-r.started); r.frameMethod = 'video frame callback'; }} }});
        }}
      }}
      if (r.stallStart !== null) {{ r.stallMs += t-r.stallStart; r.stallStart = null; }}
    }});
    player.addEventListener('waiting', () => {{
      const r = speedCurrent;
      if (r && r.status === 'playing' && r.stallStart === null && !player.paused) {{ r.stalls++; r.stallStart = performance.now(); }}
    }});
    function saveSpeedReport() {{
      const lines = ['PersonalTV Preview 15 speed diagnostic', new Date().toISOString(), 'Times in ms; playing event is not proof of displayed frame. CPU, RAM and broadcast-origin latency not measured.'];
      for (const r of speedHistory) {{
        const {{started, stallStart, ...out}} = r;
        out.stallMs = Math.round(r.stallMs + (stallStart === null || r !== speedCurrent ? 0 : performance.now()-stallStart));
        lines.push(JSON.stringify(out));
      }}
      const url = URL.createObjectURL(new Blob([lines.join('\\n')], {{type:'text/plain;charset=utf-8'}}));
      const a = document.createElement('a'); a.href=url; a.download='TV-speed-'+new Date().toISOString().replace(/[:.]/g,'-')+'.txt'; document.body.appendChild(a); a.click(); a.remove(); setTimeout(()=>URL.revokeObjectURL(url),10000);
    }}

    async function loadChannelStream(ch, state, forceProxy = null, isRetry = false) {{
      const generation = ++playbackGeneration;
      beginSpeed(ch, isRetry);
      const active = () => generation === playbackGeneration && tvState && tvState.power && currentChannelKey === `${{ch.number}}::${{ch.url}}::${{ch.use_proxy}}`;
      const fail = (reason) => {{
        if (!active()) return;
        clearTimeout(stallTimer);
        console.warn("TV playback:", ch.number, reason);
        if (!isRetry && ch.type === "live" && ch.stream_type !== "rtsp") {{
          loadChannelStream(ch, state, !(forceProxy !== null ? forceProxy : true), true);
          return;
        }}
        if (speedCurrent) speedCurrent.status = "failed";
        // Keep the error visible and let the viewer choose the official player or page.
        showCenterOverlay("⚠️ 방송 재생 실패", reason + " · 채널은 보존됩니다. 다시 시도하거나 다음 채널을 선택하세요.");
      }};
      stopTestPattern();
      clearTimeout(stallTimer);
      if (!isRetry) {{
        currentYoutubeEmbedUrl = "";
        if (btnYtEmbed) btnYtEmbed.style.display = "none";
      }}
      showCenterOverlay("📡 방송 신호 수신 중...", `CH ${{ch.number}} · ${{ch.name}} 연결을 시도하고 있습니다...`);
      if (hlsInstance) {{
        hlsInstance.destroy();
        hlsInstance = null;
      }}
      player.onloadedmetadata = null;
      player.onerror = null;
      player.pause();
      player.removeAttribute("src");
      player.load();

      let resolved;
      try {{
        resolved = await resolvePlayableUrl(ch, forceProxy);
      }} catch (err) {{
        fail(err.message || "방송 주소 확인 실패");
        return;
      }}
      if (!active()) return;
      if (speedCurrent) speedCurrent.resolveMs = Math.round(performance.now()-speedCurrent.started);
      stallTimer = setTimeout(() => {{
        if (active() && (player.readyState < 2 || player.paused)) fail("첫 영상 수신 시간 초과 (45초)");
      }}, 45000);

      if (resolved.embedUrl) {{
        currentYoutubeEmbedUrl = resolved.embedUrl;
        if (btnYtEmbed) btnYtEmbed.style.display = "inline-block";
      }}
      if (resolved.mode === "youtube_embed" && resolved.embedUrl) {{
        if (speedCurrent) speedCurrent.status = "unmeasured";
        switchToYoutubeEmbed(resolved.embedUrl);
        return;
      }}
      const playUrl = resolved.url;
      if (resolved.isHls && resolved.usedProxy && playUrl.startsWith("/api/proxy?")) {{
        try {{
          const probe = await fetch(playUrl, {{cache: "no-store", signal: AbortSignal.timeout(20000)}});
          if (!probe.ok) throw new Error("서버 프록시 HTTP " + probe.status);
          const manifest = await probe.text();
          if (!manifest.trimStart().startsWith("#EXTM3U")) throw new Error("서버 응답이 HLS 재생 목록이 아닙니다");
        }} catch (err) {{ fail(err.message); return; }}
        if (!active()) return;
      }}
      if (ch.type === "live" || resolved.isHls) {{
        player.loop = false;
        if (resolved.isHls) {{
          if (typeof Hls !== "undefined" && Hls.isSupported()) {{
            let mediaRecovered = false;
            hlsInstance = new Hls({{
              enableWorker: true,
              lowLatencyMode: false,
              manifestLoadingTimeOut: 15000,
              levelLoadingTimeOut: 15000,
              fragLoadingTimeOut: 20000
            }});
            hlsInstance.attachMedia(player);
            hlsInstance.loadSource(playUrl);
            hlsInstance.on(Hls.Events.MANIFEST_PARSED, () => {{
              showCenterOverlay("⏳ 영상 화면을 불러오는 중...", `CH ${{ch.number}} · ${{ch.name}} 첫 화면 수신 대기 중...`);
              safeStartPlay();
            }});
            hlsInstance.on(Hls.Events.ERROR, (event, data) => {{
              if (!active() || !data.fatal) return;
              if (data.type === Hls.ErrorTypes.MEDIA_ERROR && !mediaRecovered) {{
                mediaRecovered = true;
                hlsInstance.recoverMediaError();
                return;
              }}
              fail(`HLS ${{data.type}} / ${{data.details}}${{data.response ? " HTTP " + data.response.code : ""}}`);
            }});
            return;
          }} else if (player.canPlayType("application/vnd.apple.mpegurl")) {{
            player.src = playUrl;
          }} else {{
            showCenterOverlay("⚠️ HLS 플레이어를 불러오지 못했습니다", "인터넷 연결 또는 브라우저 HLS 지원 여부를 확인하세요.");
            return;
          }}
        }} else {{
          player.src = playUrl;
        }}
        player.onerror = () => fail("영상 오류 코드 " + (player.error ? player.error.code : "unknown"));
        safeStartPlay();
      }} else {{
        player.loop = true;
        player.src = playUrl;
        player.onloadedmetadata = () => {{
          try {{
            if (player.duration && isFinite(player.duration) && player.duration > 1) {{
              player.currentTime = state.server_uptime % player.duration;
            }}
          }} catch (e) {{}}
          safeStartPlay();
        }};
        player.load();
      }}
    }}

    function applyState(state, triggerAction = null) {{
      tvState = state;
      standbyScreen.classList.toggle("active", !state.power);
      player.classList.toggle("cover-mode", state.aspect_mode === "cover");
      const showTicker = state.power && Boolean(state.ticker_enabled);
      newsTickerBar.classList.toggle("hidden", !showTicker);
      document.body.classList.toggle("ticker-on", showTicker);

      const sleepBadge = document.getElementById("sleep-badge");
      if (state.sleep_remaining_sec > 0) {{
        const m = Math.ceil(state.sleep_remaining_sec / 60);
        sleepBadge.textContent = `⏰ ${{m}}분 후 꺼짐`;
      }} else {{
        sleepBadge.textContent = "";
      }}

      if (!state.power) {{
        playbackGeneration++;
        currentChannelKey = "";
        if (speedCurrent) {{ if (speedCurrent.stallStart !== null) {{ speedCurrent.stallMs += performance.now()-speedCurrent.stallStart; speedCurrent.stallStart = null; }} speedCurrent.status = "interrupted"; }}
        clearTimeout(stallTimer);
        player.pause();
        return;
      }}

      const ch = state.channels[state.channel_index];
      if (ch) {{
        const isLive = ch.type === "live";
        document.getElementById("wm-ch").textContent = `${{ch.favorite ? "★ " : ""}}CH ${{ch.number}} · ${{["ch_starter_akamai", "ch_starter_unified"].includes(ch.id) ? "[시험용] " : ""}}${{ch.name}}`;
        const osdNumEl = document.getElementById("osd-num");
        osdNumEl.textContent = isLive
          ? `CH ${{String(ch.number).padStart(2, "0")}} · 🔴 LIVE 실시간 구독`
          : `CH ${{String(ch.number).padStart(2, "0")}} · VIRTUAL LINEAR LIVE`;
        osdNumEl.classList.toggle("is-live", isLive);
        document.getElementById("osd-name").textContent = ch.name;
        const prog = findCurrentProgramme(ch.id);
        document.getElementById("osd-prog").textContent = prog
          ? `${{prog.start_label}}~${{prog.stop_label}} | ${{prog.title}}`
          : (isLive ? "실시간 스트리밍 채널" : "개인 소장 미디어 채널");
        document.getElementById("osd-file").textContent = ch.filename;

        const chKey = `${{ch.number}}::${{ch.url}}::${{ch.use_proxy}}`;
        if (currentChannelKey !== chKey) {{
          currentChannelKey = chKey;
          loadChannelStream(ch, state);
          showOsd();
        }} else if (player.paused) {{
          player.play().catch(() => {{}});
        }}
      }}

      player.volume = state.volume / 100;
      player.muted = state.muted || autoplayMuted;
      document.getElementById("vol-icon").textContent = state.muted ? "🔇" : "🔊";
      document.getElementById("vol-fill").style.height = (state.muted ? 0 : state.volume) + "%";
      document.getElementById("vol-text").textContent = state.muted ? "MUTE" : state.volume;

      if (["VOL_UP", "VOL_DOWN", "MUTE"].includes(triggerAction)) showVolOsd();
      if (["CH_UP", "CH_DOWN", "CH_NUM", "PREV_CH", "OK"].includes(triggerAction)) showOsd();
      if (triggerAction === "ASPECT") showToast(state.aspect_mode === "cover" ? "📐 화면: 꽉 채우기" : "📐 화면: 원본 맞춤");
      if (triggerAction === "TICKER_TOGGLE") showToast(state.ticker_enabled ? "📰 하단 실시간 뉴스 티커 켜짐" : "📰 하단 실시간 뉴스 티커 꺼짐");
      if (triggerAction === "SLEEP") showToast(state.sleep_remaining_sec > 0 ? "⏰ 수면 타이머 설정됨" : "⏰ 수면 타이머 해제");
      if (triggerAction === "TEXT_INPUT" && state.last_text) showToast("📱 리모컨 입력: " + state.last_text);
      if (triggerAction === "CHANNELS_UPDATED") showToast("📡 채널 목록이 업데이트되었습니다.");

      if (!state.guide_open && (triggerAction === "DPAD_LEFT" || triggerAction === "DPAD_RIGHT")) {{
        sendLocalCommand(triggerAction === "DPAD_RIGHT" ? "VOL_UP" : "VOL_DOWN");
        return;
      }}

      const localTab = document.querySelector('.filter-tab[data-filter="local"]');
      if (localTab) localTab.style.display = state.live_only ? "none" : "";
      guideOverlay.classList.toggle("open", state.guide_open);
      if (state.guide_open) {{
        const filtered = getFilteredChannels();
        if (triggerAction === "GUIDE" && ch) {{
          focusedChannelNumber = ch.number;
        }} else if (triggerAction === "DPAD_DOWN" && filtered.length > 0) {{
          const curPos = filtered.findIndex(c => c.number === focusedChannelNumber);
          focusedChannelNumber = filtered[(curPos + 1) % filtered.length].number;
        }} else if (triggerAction === "DPAD_UP" && filtered.length > 0) {{
          const curPos = filtered.findIndex(c => c.number === focusedChannelNumber);
          focusedChannelNumber = filtered[(curPos - 1 + filtered.length) % filtered.length].number;
        }} else if (triggerAction === "DPAD_RIGHT") {{
          const nextF = FILTERS[(FILTERS.indexOf(guideFilter) + 1) % FILTERS.length];
          setFilter(nextF, null);
          return;
        }} else if (triggerAction === "DPAD_LEFT") {{
          const prevF = FILTERS[(FILTERS.indexOf(guideFilter) - 1 + FILTERS.length) % FILTERS.length];
          setFilter(prevF, null);
          return;
        }} else if (triggerAction === "OK" && focusedChannelNumber) {{
          sendLocalCommand("CH_NUM", focusedChannelNumber);
          return;
        }}
        renderGuide();
      }}
    }}

    async function sendLocalCommand(action, value = null) {{
      await fetch("/api/remote", {{
        method: "POST",
        headers: {{ "Content-Type": "application/json" }},
        body: JSON.stringify({{ pin: "{pin}", action, value }})
      }});
    }}

    async function refreshEpgAndApply(state, action) {{
      try {{
        const epgRes = await fetch("/api/epg");
        epgData = await epgRes.json();
      }} catch (e) {{}}
      applyState(state, action);
    }}

    function escapeHtml(str) {{
      return String(str || "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
    }}

    async function loadNewsTicker() {{
      try {{
        const res = await fetch("/api/ticker");
        const data = await res.json();
        const items = (data.items && data.items.length) ? data.items : ["실시간 뉴스 피드를 불러오는 중입니다"];
        const badgeLabel = data.feed_title ? `🔴 ${{data.feed_title.slice(0, 14)}}` : "🔴 실시간 뉴스";
        tickerBadge.textContent = badgeLabel;

        const unitHtml = items.map(t => `<span class="ticker-item"><span class="ticker-sep">◆</span>${{escapeHtml(t)}}</span>`).join("");
        tickerTrack.innerHTML = unitHtml + unitHtml;

        const totalChars = items.reduce((acc, s) => acc + s.length, 0);
        const speedFactor = data.speed === "fast" ? 0.13 : (data.speed === "slow" ? 0.30 : 0.20);
        const minSec = data.speed === "fast" ? 18 : (data.speed === "slow" ? 42 : 28);
        const durationSec = Math.max(minSec, Math.round(totalChars * speedFactor));
        tickerTrack.style.setProperty("--ticker-duration", durationSec + "s");

        // Restart CSS animation cleanly
        tickerTrack.style.animation = "none";
        void tickerTrack.offsetWidth;
        tickerTrack.style.animation = "";
      }} catch (e) {{}}
    }}

    async function init() {{
      try {{
        const [stateRes, epgRes] = await Promise.all([fetch("/api/state"), fetch("/api/epg")]);
        epgData = await epgRes.json();
        const initial = await stateRes.json();
        if (!initial.channels || initial.channels.length === 0) {{
          playBuiltInTestBroadcast();
          showToast("ℹ️ 등록된 실시간 채널이 없어 시험용 방송을 표시합니다.");
        }} else {{
          applyState(initial, "CH_NUM");
        }}
        loadNewsTicker();
        setInterval(loadNewsTicker, 300000);
        if (initial.channels && initial.channels[initial.channel_index] && initial.channel_index > 0) {{
          const resumed = initial.channels[initial.channel_index];
          showToast(`📺 이전 시청 채널(CH ${{resumed.number}} · ${{resumed.name}})로 이어서 재생합니다`);
        }}
      }} catch (err) {{
        startCanvasTestPattern("서버 연결 오류 — 내장 테스트 화면");
        return;
      }}

      const evtSource = new EventSource("/api/events");
      evtSource.onmessage = (e) => {{
        const data = JSON.parse(e.data);
        if (data.type === "command") applyState(data.payload, data.payload.action);
        else if (data.type === "channels_updated") refreshEpgAndApply(data.payload, "CHANNELS_UPDATED");
        else if (data.type === "ticker_updated") {{
          applyState(data.payload, "TICKER_UPDATED");
          loadNewsTicker();
        }}
      }};
    }}

    function pushDigit(d) {{
      numBuffer += d;
      numOsd.textContent = "CH " + numBuffer;
      numOsd.classList.add("visible");
      clearTimeout(numTimer);
      numTimer = setTimeout(() => {{
        const target = Number(numBuffer);
        numBuffer = "";
        numOsd.classList.remove("visible");
        if (target > 0) sendLocalCommand("CH_NUM", target);
      }}, 1000);
    }}

    window.addEventListener("keydown", (e) => {{
      if (document.activeElement && document.activeElement.id === "guide-search") {{
        if (e.key === "Escape") sendLocalCommand("BACK");
        return;
      }}
      if (e.key === "ArrowUp") {{
        e.preventDefault();
        sendLocalCommand(tvState && tvState.guide_open ? "DPAD_UP" : "CH_UP");
      }} else if (e.key === "ArrowDown") {{
        e.preventDefault();
        sendLocalCommand(tvState && tvState.guide_open ? "DPAD_DOWN" : "CH_DOWN");
      }} else if (e.key === "ArrowRight" || e.key === "+" || e.key === "=") {{
        sendLocalCommand(tvState && tvState.guide_open ? "DPAD_RIGHT" : "VOL_UP");
      }} else if (e.key === "ArrowLeft" || e.key === "-") {{
        sendLocalCommand(tvState && tvState.guide_open ? "DPAD_LEFT" : "VOL_DOWN");
      }} else if (e.key === "Enter") {{
        sendLocalCommand("OK");
      }} else if (e.key === "Escape" || e.key === "Backspace") {{
        sendLocalCommand("BACK");
      }} else if (e.key.toLowerCase() === "g") {{
        sendLocalCommand("GUIDE");
      }} else if (e.key.toLowerCase() === "m") {{
        sendLocalCommand("MUTE");
      }} else if (e.key.toLowerCase() === "p") {{
        sendLocalCommand("POWER");
      }} else if (e.key.toLowerCase() === "t") {{
        sendLocalCommand("TICKER_TOGGLE");
      }} else if (e.key === "0") {{
        if (numBuffer) pushDigit("0");
        else sendLocalCommand("PREV_CH");
      }} else if (/^[1-9]$/.test(e.key)) {{
        pushDigit(e.key);
      }}
    }});

    init();
  </script>
</body>
</html>"""
