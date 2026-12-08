/* Cerimônia de Pódio Unificada — Turbo Fury 3D (Pódio 1º/2º/3º + 3 Pilotos com Troféus + Confetes) */
(function (global) {
  'use strict';

  let overlayEl = null;
  let confettiRaf = null;

  function ensureStylesAndDOM() {
    if (overlayEl) return overlayEl;

    const style = document.createElement('style');
    style.textContent = `
      #tf-podium-overlay {
        position: fixed; inset: 0; z-index: 9998; display: none;
        flex-direction: column; align-items: center; justify-content: center;
        padding: 12px 14px; overflow-y: auto; -webkit-overflow-scrolling: touch;
        background: radial-gradient(circle at 50% 38%, rgba(28, 56, 118, 0.90) 0%, rgba(7, 12, 26, 0.95) 75%);
        backdrop-filter: blur(8px); font-family: 'Segoe UI', system-ui, sans-serif; color: #f8fafc;
      }
      #tf-podium-overlay.show { display: flex; animation: tfFadeIn .32s ease-out; }
      #tf-podium-overlay.gameover {
        background: radial-gradient(circle at 50% 38%, rgba(127, 29, 29, 0.92) 0%, rgba(15, 6, 10, 0.97) 75%);
      }
      .tf-go-card {
        display: none; flex-direction: column; align-items: center; text-align: center; gap: 10px;
        position: relative; z-index: 2; width: min(94vw, 470px);
        background: rgba(18, 10, 16, 0.90); border: 2px solid rgba(239, 68, 68, 0.78);
        border-radius: 22px; padding: 22px 20px;
        box-shadow: 0 0 42px rgba(239, 68, 68, 0.35), 0 18px 40px rgba(0, 0, 0, 0.7);
      }
      #tf-podium-overlay.gameover .tf-pod-content { display: none; }
      #tf-podium-overlay.gameover .tf-go-card { display: flex; animation: tfShakeIn .42s ease-out; }
      .tf-go-icon { font-size: clamp(44px, 10vw, 68px); line-height: 1; filter: drop-shadow(0 0 18px rgba(249, 115, 22, 0.85)); animation: tfPulseGo 0.9s ease-in-out infinite alternate; }
      .tf-go-title { font-size: clamp(24px, 6vw, 36px); font-weight: 900; color: #ff4d4f; text-shadow: 0 3px 16px rgba(239, 68, 68, 0.7), 0 2px 6px #000; letter-spacing: 0.8px; }
      .tf-go-reason { font-size: clamp(14px, 3.2vw, 18px); font-weight: 900; color: #fde047; }
      .tf-go-tip { font-size: 12px; color: #fecaca; opacity: 0.9; max-width: 360px; line-height: 1.35; }
      @keyframes tfShakeIn {
        0% { transform: scale(0.86) translateX(-10px); opacity: 0; }
        35% { transform: scale(1.03) translateX(8px); opacity: 1; }
        65% { transform: translateX(-5px); }
        100% { transform: scale(1) translateX(0); }
      }
      @keyframes tfPulseGo { from { transform: scale(1); } to { transform: scale(1.09); } }
      #tf-confetti-canvas { position: fixed; inset: 0; width: 100%; height: 100%; pointer-events: none; z-index: 1; }
      .tf-pod-content {
        position: relative; z-index: 2; width: 100%; max-width: 520px;
        display: flex; flex-direction: column; align-items: center; text-align: center; gap: 6px;
      }
      .tf-pod-title {
        font-size: clamp(19px, 4.2vw, 30px); font-weight: 900; color: #ffd43b;
        text-shadow: 0 3px 14px rgba(255, 212, 59, 0.45), 0 2px 6px #000; letter-spacing: 0.4px;
      }
      .tf-pod-sub {
        font-size: clamp(12px, 2.4vw, 14px); font-weight: 800; color: #7dd3fc;
        background: rgba(10, 16, 32, 0.72); border: 1px solid rgba(56, 189, 248, 0.35);
        padding: 4px 14px; border-radius: 999px;
      }
      .tf-stage {
        position: relative; width: min(96vw, 620px); aspect-ratio: 620 / 365;
        margin: 4px 0 4px; flex-shrink: 0; overflow: visible;
      }
      .tf-crowd-img {
        position: absolute; left: 50%; bottom: 0; transform: translateX(-50%);
        width: 100%; height: auto; z-index: 1; pointer-events: none; user-select: none;
        filter: drop-shadow(0 8px 20px rgba(0, 0, 0, 0.55));
        animation: tfCrowdCheer 1.3s ease-in-out infinite;
      }
      .tf-glow {
        position: absolute; left: 50%; top: 52%; width: 76%; height: 74%; z-index: 2;
        transform: translate(-50%, -50%); border-radius: 50%;
        background: radial-gradient(circle, rgba(56, 189, 248, 0.34), rgba(255, 212, 59, 0.16) 46%, transparent 72%);
        pointer-events: none;
      }
      .tf-podium-img {
        position: absolute; left: 50%; bottom: 2%; transform: translateX(-50%);
        width: 56%; height: auto; z-index: 3; filter: drop-shadow(0 12px 24px rgba(0, 0, 0, 0.78));
        user-select: none; pointer-events: none;
      }
      .tf-drv {
        position: absolute; display: flex; flex-direction: column; align-items: center;
        transform-origin: bottom center; pointer-events: none;
      }
      .tf-drv img { width: 100%; height: auto; filter: drop-shadow(0 8px 14px rgba(0, 0, 0, 0.65)); }
      .tf-drv-name {
        margin-bottom: 2px; padding: 2px 7px; border-radius: 999px;
        font-size: clamp(8px, 2.0vw, 11px); font-weight: 900; white-space: nowrap;
        background: rgba(10, 16, 32, 0.90); border: 1.5px solid rgba(255, 255, 255, 0.38);
        color: #fff; text-shadow: 0 1px 3px #000;
      }
      .tf-drv-name.me { border-color: #ffd43b; color: #ffd43b; box-shadow: 0 0 10px rgba(255, 212, 59, 0.55); }

      /* 3 Pilotos perfeitamente posicionados sobre os degraus 1º / 2º / 3º em frente à torcida! */
      .tf-drv.p1 { left: 40.5%; bottom: 43.0%; width: 19.5%; z-index: 6; animation: tfHop1 0.85s ease-in-out infinite; }
      .tf-drv.p2 { left: 25.0%; bottom: 38.0%; width: 18.0%; z-index: 5; animation: tfHop2 1.05s ease-in-out infinite; }
      .tf-drv.p3 { left: 57.5%; bottom: 28.5%; width: 17.5%; z-index: 5; animation: tfHop2 1.15s ease-in-out 0.2s infinite; }

      .tf-pod-actions {
        display: flex; flex-wrap: wrap; gap: 8px; justify-content: center; margin-top: 6px; width: 100%;
      }
      .tf-btn {
        padding: 10px 16px; border-radius: 12px; border: 1.5px solid rgba(255, 255, 255, 0.22);
        background: rgba(255, 255, 255, 0.12); color: #fff; font-weight: 900; font-size: 13px;
        cursor: pointer; transition: transform .12s;
      }
      .tf-btn:active { transform: scale(0.95); }
      .tf-btn.primary { background: linear-gradient(135deg, #16a34a, #059669); border-color: rgba(134, 239, 172, 0.65); }
      .tf-btn.accent  { background: linear-gradient(135deg, #0284c7, #2563eb); border-color: rgba(125, 211, 252, 0.65); }
      .tf-btn.exit    { background: rgba(185, 28, 28, 0.65); border-color: rgba(248, 113, 113, 0.65); color: #fecaca; }

      @keyframes tfFadeIn { from { opacity: 0; transform: scale(0.96); } to { opacity: 1; transform: scale(1); } }
      @keyframes tfHop1 { 0%,100% { transform: translateY(0) scale(1); } 50% { transform: translateY(-10px) scale(1.03); } }
      @keyframes tfHop2 { 0%,100% { transform: translateY(0); } 50% { transform: translateY(-5px); } }
      @keyframes tfCrowdCheer { 0%,100% { transform: translateX(-50%) translateY(0); } 50% { transform: translateX(-50%) translateY(-4px); } }

      @media (max-height: 500px) {
        .tf-pod-content { flex-direction: row; flex-wrap: wrap; justify-content: center; align-items: center; max-width: 820px; gap: 12px; }
        .tf-stage { width: min(56vw, 410px); margin: 0; }
        .tf-pod-info { flex: 1 1 210px; display: flex; flex-direction: column; align-items: center; gap: 7px; }
      }
    `;
    document.head.appendChild(style);

    overlayEl = document.createElement('div');
    overlayEl.id = 'tf-podium-overlay';
    overlayEl.innerHTML = `
      <canvas id="tf-confetti-canvas"></canvas>
      <div class="tf-pod-content">
        <div class="tf-stage">
          <img class="tf-crowd-img" src="../assets/podium/crowd_celebration.png" alt="Torcida Comemorando" />
          <div class="tf-glow"></div>
          <img class="tf-podium-img" src="../assets/podium/podium_base.png" alt="Pódio 1º 2º 3º" />
          <div class="tf-drv p2">
            <div class="tf-drv-name" id="tf-n2">🥈 PILOTO 2</div>
            <img id="tf-img2" src="../assets/podium/driver_2nd.png" alt="2º Lugar" />
          </div>
          <div class="tf-drv p1">
            <div class="tf-drv-name" id="tf-n1">🥇 PILOTO 1</div>
            <img id="tf-img1" src="../assets/podium/driver_1st.png" alt="1º Lugar" />
          </div>
          <div class="tf-drv p3">
            <div class="tf-drv-name" id="tf-n3">🥉 PILOTO 3</div>
            <img id="tf-img3" src="../assets/podium/driver_3rd.png" alt="3º Lugar" />
          </div>
        </div>
        <div class="tf-pod-info">
          <div class="tf-pod-title" id="tf-pod-title">🏆 CAMPEÃO!</div>
          <div class="tf-pod-sub" id="tf-pod-sub">+350 🪙</div>
          <div class="tf-pod-actions" id="tf-pod-actions"></div>
        </div>
      </div>
      <div class="tf-go-card">
        <div class="tf-go-icon" id="tf-go-icon">💥🚗</div>
        <div class="tf-go-title" id="tf-go-title">VOCÊ PERDEU!</div>
        <div class="tf-go-reason" id="tf-go-reason">SEU VEÍCULO QUEBROU!</div>
        <div class="tf-pod-sub" id="tf-go-sub" style="border-color:rgba(248,113,113,0.5);color:#fecaca;">Integridade: 0%</div>
        <div class="tf-go-tip" id="tf-go-tip">Você atingiu o limite máximo de batidas nos obstáculos. Desvie das barreiras para manter seu veículo inteiro!</div>
        <div class="tf-pod-actions" id="tf-go-actions"></div>
      </div>
    `;
    document.body.appendChild(overlayEl);
    return overlayEl;
  }

  function startConfetti(embersMode) {
    stopConfetti();
    const cv = document.getElementById('tf-confetti-canvas');
    if (!cv) return;
    const ctx = cv.getContext('2d');
    const resize = () => { cv.width = window.innerWidth; cv.height = window.innerHeight; };
    resize();
    const cols = embersMode
      ? ['#ef4444', '#f97316', '#fde047', '#fb923c', '#7f1d1d', '#52525b']
      : ['#ffd43b', '#00f5d4', '#ff3b5c', '#38bdf8', '#2ee59d', '#c084fc', '#fb923c'];
    const bits = Array.from({ length: embersMode ? 75 : 95 }, (_, i) => ({
      x: Math.random(), y: Math.random() - (embersMode ? 0 : 1),
      vy: embersMode ? -(0.12 + Math.random() * 0.25) : (0.18 + Math.random() * 0.28),
      vx: (Math.random() - 0.5) * 0.08,
      ang: Math.random() * 6.28, spin: (Math.random() - 0.5) * 8,
      w: embersMode ? (4 + (i % 5)) : (7 + (i % 5)),
      h: embersMode ? (4 + (i % 5)) : (4 + (i % 4)),
      col: cols[i % cols.length]
    }));
    let prev = 0;
    function frame(ts) {
      confettiRaf = requestAnimationFrame(frame);
      const dt = prev ? Math.min(0.05, (ts - prev) / 1000) : 0.016;
      prev = ts;
      if (cv.width !== window.innerWidth || cv.height !== window.innerHeight) resize();
      ctx.clearRect(0, 0, cv.width, cv.height);
      for (let i = 0; i < bits.length; i++) {
        const b = bits[i];
        b.y += b.vy * dt; b.x += (b.vx + Math.sin(ts * 0.003 + i) * 0.03) * dt; b.ang += b.spin * dt;
        if (!embersMode && b.y > 1.05) { b.y = -0.05; b.x = Math.random(); }
        if (embersMode && b.y < -0.05) { b.y = 1.05; b.x = Math.random(); }
        ctx.save();
        ctx.translate(b.x * cv.width, b.y * cv.height);
        ctx.rotate(b.ang);
        ctx.fillStyle = b.col;
        ctx.fillRect(-b.w * 0.5, -b.h * 0.5, b.w, b.h);
        ctx.restore();
      }
    }
    confettiRaf = requestAnimationFrame(frame);
  }

  function stopConfetti() {
    if (confettiRaf) { cancelAnimationFrame(confettiRaf); confettiRaf = null; }
  }

  function hexToHsl(hex) {
    if (!hex || typeof hex !== 'string') return null;
    const m = hex.trim().match(/^#?([0-9a-f]{6})$/i);
    if (!m) return null;
    const n = parseInt(m[1], 16);
    const r = ((n >> 16) & 255) / 255, g = ((n >> 8) & 255) / 255, b = (n & 255) / 255;
    const mx = Math.max(r, g, b), mn = Math.min(r, g, b), d = mx - mn;
    let h = 0;
    if (d > 0) {
      if (mx === r) h = ((g - b) / d + (g < b ? 6 : 0)) * 60;
      else if (mx === g) h = ((b - r) / d + 2) * 60;
      else h = ((r - g) / d + 4) * 60;
    }
    const l = (mx + mn) / 2;
    const s = d === 0 ? 0 : d / (1 - Math.abs(2 * l - 1));
    return { h, s, l };
  }

  function hslToRgb(h, s, l) {
    const c = (1 - Math.abs(2 * l - 1)) * s;
    const x = c * (1 - Math.abs(((h / 60) % 2) - 1));
    const m = l - c / 2;
    let r = 0, g = 0, b = 0;
    if (h < 60) { r = c; g = x; }
    else if (h < 120) { r = x; g = c; }
    else if (h < 180) { g = c; b = x; }
    else if (h < 240) { g = x; b = c; }
    else if (h < 300) { r = x; b = c; }
    else { r = c; b = x; }
    return [Math.round((r + m) * 255), Math.round((g + m) * 255), Math.round((b + m) * 255)];
  }

  // Recolore SOMENTE o macacão/capacete do piloto para a cor exata do veículo, mantendo o troféu Ouro/Prata/Bronze e o rosto intactos!
  const tintCache = {};
  function applyDriverSuitColor(imgEl, baseSrc, rankIdx, targetHex) {
    const hsl = hexToHsl(targetHex);
    if (!hsl) { imgEl.src = baseSrc; return; }
    const cacheKey = rankIdx + ':' + targetHex.toLowerCase();
    if (tintCache[cacheKey]) { imgEl.src = tintCache[cacheKey]; return; }
    const srcImg = new Image();
    srcImg.onload = function () {
      try {
        const cv = document.createElement('canvas');
        cv.width = srcImg.naturalWidth; cv.height = srcImg.naturalHeight;
        const c = cv.getContext('2d');
        c.drawImage(srcImg, 0, 0);
        const id = c.getImageData(0, 0, cv.width, cv.height);
        const d = id.data;
        for (let i = 0; i < d.length; i += 4) {
          if (d[i + 3] < 20) continue;
          const r = d[i] / 255, g = d[i + 1] / 255, b = d[i + 2] / 255;
          const mx = Math.max(r, g, b), mn = Math.min(r, g, b), diff = mx - mn;
          const l = (mx + mn) / 2;
          const s = diff === 0 ? 0 : diff / (1 - Math.abs(2 * l - 1));
          if (s < 0.28 || l < 0.08 || l > 0.92) continue;
          let h = 0;
          if (mx === r) h = ((g - b) / diff + (g < b ? 6 : 0)) * 60;
          else if (mx === g) h = ((b - r) / diff + 2) * 60;
          else h = ((r - g) / diff + 4) * 60;
          // Identifica apenas a cor original do macacão de cada sprite (1º=Vermelho, 2º=Azul, 3º=Verde)
          let isSuit = false;
          if (rankIdx === 0) isSuit = (h < 18 || h > 335);          // vermelho (preserva troféu ouro h=35..58!)
          else if (rankIdx === 1) isSuit = (h > 185 && h < 252);     // azul (preserva rosto pêssego e troféu prata!)
          else if (rankIdx === 2) isSuit = (h > 75 && h < 165);      // verde (preserva rosto e troféu bronze!)
          if (!isSuit) continue;
          let newL = l;
          if (hsl.s < 0.16) {
            // Cor escura/branca/prata (ex: carro preto ou branco)
            newL = Math.max(0.10, Math.min(0.88, l * (0.45 + hsl.l * 0.95)));
            const [nr, ng, nb] = hslToRgb(hsl.h, Math.min(0.14, hsl.s), newL);
            d[i] = nr; d[i + 1] = ng; d[i + 2] = nb;
          } else {
            const [nr, ng, nb] = hslToRgb(hsl.h, Math.min(1, s * 0.95), Math.max(0.12, Math.min(0.82, l)));
            d[i] = nr; d[i + 1] = ng; d[i + 2] = nb;
          }
        }
        c.putImageData(id, 0, 0);
        const url = cv.toDataURL('image/png');
        tintCache[cacheKey] = url;
        imgEl.src = url;
      } catch (_) {
        imgEl.src = baseSrc;
      }
    };
    srcImg.onerror = () => { imgEl.src = baseSrc; };
    srcImg.src = baseSrc;
  }

  function show(opts) {
    const el = ensureStylesAndDOM();
    const top3 = (opts && opts.top3) || [];
    const medals = ['🥇', '🥈', '🥉'];
    const baseImgs = ['../assets/podium/driver_1st.png', '../assets/podium/driver_2nd.png', '../assets/podium/driver_3rd.png'];
    for (let i = 0; i < 3; i++) {
      const node = document.getElementById('tf-n' + (i + 1));
      const imgEl = document.getElementById('tf-img' + (i + 1));
      const e = top3[i] || { name: 'PILOTO ' + (i + 1), isPlayer: false };
      node.textContent = `${medals[i]} ${String(e.name || 'PILOTO').slice(0, 12)}`;
      node.className = 'tf-drv-name' + (e.isPlayer ? ' me' : '');
      if (imgEl) {
        if (e.color) applyDriverSuitColor(imgEl, baseImgs[i], i, e.color);
        else imgEl.src = baseImgs[i];
      }
    }
    document.getElementById('tf-pod-title').textContent = opts.title || '🏆 FIM DE PROVA!';
    document.getElementById('tf-pod-sub').textContent = opts.subtitle || '';

    const act = document.getElementById('tf-pod-actions');
    act.innerHTML = '';
    (opts.buttons || []).forEach(btn => {
      const b = document.createElement('button');
      b.className = 'tf-btn ' + (btn.kind || '');
      b.textContent = btn.label;
      b.onclick = () => { hide(); if (btn.onClick) btn.onClick(); };
      act.appendChild(b);
    });

    el.classList.remove('gameover');
    el.classList.add('show');
    startConfetti(false);
  }

  function showGameOver(opts) {
    const el = ensureStylesAndDOM();
    opts = opts || {};
    document.getElementById('tf-go-icon').textContent = opts.isMoto ? '💥🏍️' : '💥🚗';
    document.getElementById('tf-go-title').textContent = opts.title || '💥 VOCÊ PERDEU!';
    document.getElementById('tf-go-reason').textContent = opts.reason || (opts.isMoto ? 'SUA MOTO QUEBROU!' : 'SEU CARRO QUEBROU!');
    document.getElementById('tf-go-sub').textContent = opts.subtitle || 'Integridade: 0% • Limite de danos atingido';
    if (opts.tip) document.getElementById('tf-go-tip').textContent = opts.tip;

    const act = document.getElementById('tf-go-actions');
    act.innerHTML = '';
    (opts.buttons || []).forEach(btn => {
      const b = document.createElement('button');
      b.className = 'tf-btn ' + (btn.kind || '');
      b.textContent = btn.label;
      b.onclick = () => { hide(); if (btn.onClick) btn.onClick(); };
      act.appendChild(b);
    });

    el.classList.add('gameover');
    el.classList.add('show');
    startConfetti(true);
  }

  function hide() {
    stopConfetti();
    if (overlayEl) {
      overlayEl.classList.remove('show');
      overlayEl.classList.remove('gameover');
    }
  }

  global.TurboPodium = { show, showGameOver, hide };
})(window);
