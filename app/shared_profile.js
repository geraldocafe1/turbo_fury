/* Perfil Unificado do Super App — Compartilhado entre Garagem 3D, Arcade, Interlagos 3D, Clássico e Drone */
(function (global) {
  'use strict';

  const STORAGE_KEY = 'apex_interlagos_superapp_v1';

  const UNIFIED_CARS = [
    { id: 0,  key: 'hyper_one',  kind: 'car',   arcadeId: 1, name: 'AMG Hyper One',     desc: 'Hipercarro F1 Vermelho',      hex: 0x921422, css: '#b91c2c', topKmh: 342, accel: 1.07, grip: 1.12, brake: 1.14 },
    { id: 1,  key: 'nebula',     kind: 'car',   arcadeId: 2, name: 'Nebula V12',        desc: 'V12 Galáxia Roxo/Pink',       hex: 0x841ed6, css: '#9333ea', topKmh: 348, accel: 1.06, grip: 1.06, brake: 1.08 },
    { id: 2,  key: 'senna',      kind: 'car',   arcadeId: 3, name: 'Senna GTR Zebra',   desc: 'Track-Day Aero Carbono',      hex: 0xacb4c2, css: '#cbd5e1', topKmh: 338, accel: 1.08, grip: 1.18, brake: 1.18 },
    { id: 3,  key: 'divo',       kind: 'car',   arcadeId: 4, name: 'Divo Violet',       desc: 'W16 Prata & Roxo',            hex: 0xc4ccd8, css: '#a855f7', topKmh: 356, accel: 1.04, grip: 1.05, brake: 1.06 },
    { id: 4,  key: 'nevera',     kind: 'car',   arcadeId: 5, name: 'Nevera Neon EV',    desc: 'Elétrico 1900cv Torque',      hex: 0x181c24, css: '#00f5d4', topKmh: 344, accel: 1.18, grip: 1.08, brake: 1.10 },
    { id: 5,  key: 'wrx',        kind: 'car',   arcadeId: 6, name: 'Rally WRX STI',     desc: 'Tração Integral AWD',         hex: 0x146ce0, css: '#2563eb', topKmh: 298, accel: 1.00, grip: 1.16, brake: 1.08 },
    { id: 6,  key: 'roadster',   kind: 'car',   arcadeId: 7, name: 'Roadster GT',       desc: 'Conversível Esportivo',       hex: 0x981628, css: '#dc2626', topKmh: 318, accel: 1.02, grip: 1.09, brake: 1.09 },
    { id: 7,  key: 'defender',   kind: 'car',   arcadeId: 8, name: 'Defender 4x4',      desc: 'Off-Road 4x4 Azul',           hex: 0x1878de, css: '#0284c7', topKmh: 258, accel: 0.90, grip: 1.05, brake: 0.98 },
    { id: 8,  key: 'moto_sport', kind: 'moto',  arcadeId: 1, name: '🏍️ Moto GP Vermelha', desc: 'Superbike 340 km/h • 5 Ângulos!', hex: 0xdc2626, css: '#dc2626', topKmh: 340, accel: 1.24, grip: 1.18, brake: 1.16 },
    { id: 9,  key: 'moto_cross', kind: 'moto',  arcadeId: 6, name: '🏍️ Moto Apocalipse',desc: 'Moto Cross Blindada Deserto', hex: 0xea580c, css: '#ea580c', topKmh: 292, accel: 1.18, grip: 1.24, brake: 1.12 },
    { id: 10, key: 'triciclo',   kind: 'trike', arcadeId: 7, name: '🛺 Triciclo Turbo', desc: 'Triciclo 3 Rodas Drift Pro',  hex: 0xf59e0b, css: '#f59e0b', topKmh: 308, accel: 1.12, grip: 1.22, brake: 1.14 },
    { id: 11, key: 'madmax_v8',  kind: 'war',   arcadeId: 8, name: '☠️ Interceptor V8', desc: 'Blindado Mad Max • Armas',    hex: 0x2a2625, css: '#f97316', topKmh: 332, accel: 1.10, grip: 1.14, brake: 1.08 }
  ];

  const DIFFICULTIES = {
    FACIL:   { key: 'FACIL',   label: '🟢 FÁCIL',   aiMult: 0.84, obsDensity: 0.60, turboBonus: 1.20, rewardMult: 1.0, timeBonus: 18 },
    MEDIO:   { key: 'MEDIO',   label: '🟡 MÉDIO',   aiMult: 0.96, obsDensity: 1.00, turboBonus: 1.05, rewardMult: 1.3, timeBonus: 14 },
    DIFICIL: { key: 'DIFICIL', label: '🟠 DIFÍCIL', aiMult: 1.06, obsDensity: 1.45, turboBonus: 1.00, rewardMult: 1.7, timeBonus: 11 },
    EXTREMO: { key: 'EXTREMO', label: '🔴 EXTREMO', aiMult: 1.15, obsDensity: 1.90, turboBonus: 0.95, rewardMult: 2.2, timeBonus: 9 }
  };

  const BIOMES = [
    { key: 'ALEATORIA',  label: '🎲 PISTA ALEATÓRIA',  desc: 'Sorteia pista e paisagem + tempo extra' },
    { key: 'INTERLAGOS', label: '🏟️ INTERLAGOS GP',    desc: 'Autódromo oficial 4.309 km' },
    { key: 'CACHOEIRA',  label: '🌊 CACHOEIRAS',       desc: 'Floresta tropical com quedas d’água 3D' },
    { key: 'CASCALHO',   label: '🏜️ RALLY CASCALHO',   desc: 'Terra, poeira, drift e canyons' },
    { key: 'NEVE',       label: '❄️ MONTANHAS NEVE',   desc: 'Alpes nevados, pinheiros e gelo' }
  ];

  const DEFAULT_STATE = {
    playerName: 'PILOTO',
    careerLevel: 1,         // Sobe automaticamente conforme vence/faz pódio!
    carId: 0,
    coins: 1500,
    weather: 'CHUVA',       // CHUVA | DINAMICO | SECO
    difficulty: 'MEDIO',    // FACIL | MEDIO | DIFICIL | EXTREMO
    biome: 'ALEATORIA',     // ALEATORIA | INTERLAGOS | CACHOEIRA | CASCALHO | NEVE
    laps: 3,                // 3 | 5 | 0
    muted: false,
    records: {
      interlagosBestLap: null,
      classicBestLap: null,
      arcadeBestScore: 0,
      racesFinished: 0,
      podiums: 0,
      killsTotal: 0
    }
  };

  function sanitizeName(raw) {
    const s = String(raw || '').trim().toUpperCase().slice(0, 14);
    return s || 'PILOTO';
  }

  function load() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (!raw) return JSON.parse(JSON.stringify(DEFAULT_STATE));
      const parsed = JSON.parse(raw);
      return {
        playerName: sanitizeName(parsed.playerName),
        careerLevel: typeof parsed.careerLevel === 'number' ? Math.max(1, Math.min(20, Math.floor(parsed.careerLevel))) : 1,
        carId: typeof parsed.carId === 'number' ? Math.max(0, Math.min(UNIFIED_CARS.length - 1, parsed.carId)) : 0,
        coins: typeof parsed.coins === 'number' ? Math.max(0, Math.floor(parsed.coins)) : 1500,
        weather: ['CHUVA', 'DINAMICO', 'SECO'].includes(parsed.weather) ? parsed.weather : 'CHUVA',
        difficulty: DIFFICULTIES[parsed.difficulty] ? parsed.difficulty : 'MEDIO',
        biome: BIOMES.some(b => b.key === parsed.biome) ? parsed.biome : 'ALEATORIA',
        laps: [0, 3, 5].includes(parsed.laps) ? parsed.laps : 3,
        muted: !!parsed.muted,
        records: Object.assign({}, DEFAULT_STATE.records, parsed.records || {})
      };
    } catch (_) {
      return JSON.parse(JSON.stringify(DEFAULT_STATE));
    }
  }

  function getProgressiveDifficulty(st) {
    const cur = st || load();
    const base = DIFFICULTIES[cur.difficulty] || DIFFICULTIES.MEDIO;
    const lv = Math.max(1, cur.careerLevel || 1);
    const step = lv - 1;
    return {
      level: lv,
      label: `⭐ NV.${lv} • ${base.label}`,
      aiMult: Number((base.aiMult + step * 0.035).toFixed(3)),
      obsDensity: Number((base.obsDensity + step * 0.14).toFixed(2)),
      turboBonus: base.turboBonus,
      rewardMult: Number((base.rewardMult + step * 0.25).toFixed(2)),
      timeBonus: Math.max(7, base.timeBonus - Math.floor(step * 0.5))
    };
  }

  function resolveBiome(biomeKey) {
    if (biomeKey && biomeKey !== 'ALEATORIA') return biomeKey;
    const pool = ['INTERLAGOS', 'CACHOEIRA', 'CASCALHO', 'NEVE'];
    return pool[Math.floor(Math.random() * pool.length)];
  }

  function save(st) {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(st));
    } catch (_) {}
    return st;
  }

  function update(patch) {
    const st = load();
    if (patch.records) {
      st.records = Object.assign({}, st.records, patch.records);
      delete patch.records;
    }
    Object.assign(st, patch);
    return save(st);
  }

  function addCoins(amount) {
    const st = load();
    st.coins = Math.max(0, st.coins + Math.floor(amount));
    return save(st);
  }

  function recordLap(modeKey, lapSec) {
    if (!lapSec || lapSec < 20) return load();
    const st = load();
    const field = modeKey === 'classic' ? 'classicBestLap' : 'interlagosBestLap';
    if (st.records[field] === null || lapSec < st.records[field]) {
      st.records[field] = lapSec;
    }
    return save(st);
  }

  function recordFinish(position, rewardCoins, extraKills) {
    const st = load();
    st.records.racesFinished = (st.records.racesFinished || 0) + 1;
    if (extraKills) st.records.killsTotal = (st.records.killsTotal || 0) + extraKills;
    let leveledUp = false;
    if (position <= 3) {
      st.records.podiums = (st.records.podiums || 0) + 1;
      if (st.careerLevel < 20) {
        st.careerLevel += 1;
        leveledUp = true;
      }
    }
    st.coins += Math.max(0, Math.floor(rewardCoins || 0));
    save(st);
    st._leveledUp = leveledUp;
    return st;
  }

  function fmtTime(t) {
    if (t === null || t === undefined) return '--:--.---';
    const m = Math.floor(t / 60);
    const s = t % 60;
    return `${m}:${s < 10 ? '0' : ''}${s.toFixed(3)}`;
  }

  // Sincroniza o carro selecionado com o localStorage do Modo Arcade (rm3d_v1)
  function syncToArcadeSave() {
    try {
      const st = load();
      const car = UNIFIED_CARS[st.carId] || UNIFIED_CARS[0];
      const raw = localStorage.getItem('rm3d_v1');
      const arc = raw ? JSON.parse(raw) : {};
      arc.selectedCar = car.arcadeId;
      arc.owned = [0, 1, 2, 3, 4, 5, 6, 7, 8]; // Todos os carros da garagem unificada liberados!
      arc.coins = Math.max(arc.coins || 0, st.coins);
      arc.muted = !!st.muted;
      localStorage.setItem('rm3d_v1', JSON.stringify(arc));
    } catch (_) {}
  }

  function registerSW(swPath) {
    if ('serviceWorker' in navigator && (location.protocol === 'http:' || location.protocol === 'https:')) {
      navigator.serviceWorker.register(swPath || './sw.js').catch(() => {});
    }
  }

  global.ApexApp = {
    CARS: UNIFIED_CARS,
    DIFFICULTIES,
    BIOMES,
    resolveBiome,
    sanitizeName,
    getProgressiveDifficulty,
    load,
    save,
    update,
    addCoins,
    recordLap,
    recordFinish,
    fmtTime,
    syncToArcadeSave,
    registerSW
  };
})(window);
