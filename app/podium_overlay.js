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
            <img src="../assets/podium/driver_2nd.png" alt="2º Lugar" />
          </div>
          <div class="tf-drv p1">
            <div class="tf-drv-name" id="tf-n1">🥇 PILOTO 1</div>
            <img src="../assets/podium/driver_1st.png" alt="1º Lugar" />
          </div>
          <div class="tf-drv p3">
            <div class="tf-drv-name" id="tf-n3">🥉 PILOTO 3</div>
            <img src="../assets/podium/driver_3rd.png" alt="3º Lugar" />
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

  function show(opts) {
    const el = ensureStylesAndDOM();
    const top3 = (opts && opts.top3) || [];
    const medals = ['🥇', '🥈', '🥉'];
    for (let i = 0; i < 3; i++) {
      const node = document.getElementById('tf-n' + (i + 1));
      const e = top3[i] || { name: 'PILOTO ' + (i + 1), isPlayer: false };
      node.textContent = `${medals[i]} ${String(e.name || 'PILOTO').slice(0, 12)}`;
      node.className = 'tf-drv-name' + (e.isPlayer ? ' me' : '');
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
