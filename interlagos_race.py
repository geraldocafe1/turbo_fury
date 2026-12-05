# -*- coding: utf-8 -*-
"""
INTERLAGOS GP — Simulador Realista de Corrida em Pygame
=======================================================
Circuito completo de Interlagos (Autódromo José Carlos Pace — 4.309 m, 15 curvas,
sentido anti-horário) com:
- Projeção 3D em metros reais (estrada larga visível do pé da tela até o horizonte!)
- Os 8 carros 3D reais extraídos das suas imagens de referência (vista 3/4 no menu
  e vista traseira realista na pista, com luz de freio, luz de chuva FIA, spray e chamas!)
- Chuva realista (Chuva / Clima Dinâmico de SP / Seco) com tecla T
- Física realista: câmbio 7 marchas, RPM, downforce, vácuo, DRS, ERS, temperatura de pneus

Controles:
  W / Seta Cima     : Acelerar
  S / Seta Baixo    : Frear (luz de freio + regeneração ERS)
  A / D ou ◀ / ▶    : Virar
  ESPAÇO / SHIFT    : DRS (nas zonas DRS no seco) + Boost ERS
  T                 : Alternar Clima (Chuva / Dinâmico / Seco)
  F11 / F           : Alternar Tela Cheia / Janela
  C ou 1-5          : Trocar Câmera 3D (Traseira / Capô / Drone 360° / Flyby / Aérea)
  J / L ou Mouse    : Girar o Drone 360° manualmente ao redor do carro (K: auto-órbita)
  M                 : Alternar Câmbio (Automático / Manual)
  E / Q             : Subir / Reduzir marcha (modo Manual)
  N                 : Ligar / Desligar som
  P / ESC           : Pausar / Menu
"""

import os
import math
import random
import array
import pygame

# =============================================================================
# 1. CONSTANTES DE TELA, ÓPTICA 3D EM METROS REAIS E CORES DE INTERLAGOS
# =============================================================================
WIDTH, HEIGHT = 1280, 720
FPS = 60

TRACK_LENGTH_M = 4309.0   # Comprimento oficial de Interlagos (4.309 km)
SEG_LEN = 3.0             # Segmentos finos de 3 metros (1.436 segmentos suaves!)
ROAD_HALF_WIDTH = 7.6     # Meia-largura real da pista FIA Grau 1 (15.2 m totais)
FOCAL = 820.0             # Lente realista de câmera chase (proporção fiel carro/pista!)
CAM_HEIGHT = 2.45         # Altura realista de câmera baixa estilo Gran Turismo / F1
CAM_BEHIND = 5.9          # Distância da câmera atrás do carro (metros)
DRAW_DISTANCE = 175       # 175 * 3 m = 525 metros de pista visível à frente!

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CARS_DIR = os.path.join(BASE_DIR, "assets", "cars")

# Cores realistas do Autódromo de Interlagos
COL_SKY_TOP = (24, 68, 146)
COL_SKY_MID = (86, 150, 218)
COL_SKY_HOR = (198, 220, 238)
COL_ASPHALT_A = (62, 65, 72)
COL_ASPHALT_B = (54, 57, 64)
COL_RACING_LINE = (42, 44, 50)
COL_GRASS_A = (48, 118, 48)
COL_GRASS_B = (40, 102, 42)
COL_RUNOFF_A = (92, 96, 104)
COL_RUNOFF_B = (82, 86, 94)
COL_GRAVEL = (176, 154, 118)
COL_CURB_G = (22, 162, 74)
COL_CURB_W = (245, 246, 248)
COL_CURB_Y = (248, 206, 26)
COL_CURB_R = (218, 36, 44)
COL_WALL_A = (216, 220, 228)
COL_WALL_B = (164, 170, 180)

# Os 8 modelos 3D reais enviados pelo usuário — TAMANHOS PADRONIZADOS EM METROS REAIS!
PLAYER_CARS = [
    {
        "key": "hyper_one",
        "name": "AMG Hyper One",
        "desc": "Hipercarro F1 vermelho • Downforce extremo nas curvas",
        "body": (148, 22, 36),
        "top_kmh": 342, "accel": 1.07, "grip": 1.15, "brake": 1.12,
        "width_m": 2.05
    },
    {
        "key": "nebula",
        "name": "Nebula V12",
        "desc": "Supercarro cunha galáctico roxo • V12 girador",
        "body": (132, 30, 198),
        "top_kmh": 344, "accel": 1.09, "grip": 1.08, "brake": 1.08,
        "width_m": 2.05
    },
    {
        "key": "senna",
        "name": "Senna GTR Zebra",
        "desc": "Aerodinâmica de pista • Freios carbono e asa alta",
        "body": (54, 58, 68),
        "top_kmh": 338, "accel": 1.08, "grip": 1.18, "brake": 1.18,
        "width_m": 2.05
    },
    {
        "key": "divo",
        "name": "Divo Violet",
        "desc": "Prata & Roxo elétrico • Rei da Reta Oposta",
        "body": (196, 202, 214),
        "top_kmh": 354, "accel": 1.06, "grip": 1.06, "brake": 1.06,
        "width_m": 2.06
    },
    {
        "key": "nevera",
        "name": "Nevera Neon EV",
        "desc": "Preto fosco ciano/verde • Torque elétrico instantâneo",
        "body": (30, 34, 42),
        "top_kmh": 348, "accel": 1.18, "grip": 1.10, "brake": 1.10,
        "width_m": 2.04
    },
    {
        "key": "wrx",
        "name": "Rally WRX STI",
        "desc": "Sedã azul de rali • Tração integral imbatível na chuva",
        "body": (22, 102, 216),
        "top_kmh": 312, "accel": 1.04, "grip": 1.22, "brake": 1.10,
        "width_m": 1.92
    },
    {
        "key": "roadster",
        "name": "Roadster GT",
        "desc": "Conversível vinho esportivo • Leve e ágil no miolo",
        "body": (158, 22, 42),
        "top_kmh": 324, "accel": 1.06, "grip": 1.10, "brake": 1.08,
        "width_m": 1.98
    },
    {
        "key": "defender",
        "name": "Defender 4x4",
        "desc": "Off-Road azul clássico • Invencível na chuva e grama",
        "body": (24, 112, 204),
        "top_kmh": 276, "accel": 0.96, "grip": 1.26, "brake": 1.02,
        "width_m": 1.96
    },
]
CAR_WIDTH_MAP = {c["key"]: c["width_m"] for c in PLAYER_CARS}

CAMERA_MODES = [
    ("TRASEIRA",       "1: Traseira (Chase)"),
    ("CAPO",           "2: Capô (Onboard)"),
    ("DRONE_ORBIT",    "3: Drone 360° (J/L ou Mouse)"),
    ("DRONE_FLYBY",    "4: Drone Passagem (TV)"),
    ("HELICOPTERO",    "5: Drone Aéreo Alto"),
]

# 10 Pilotos de IA pilotando os modelos 3D reais enviados pelo usuário!
AI_DRIVERS = [
    ("SENNA",   "senna",     (235, 198, 24), 0.965),
    ("VERSTAP", "divo",      (146, 44, 240), 0.955),
    ("HAMILT",  "nevera",    (0, 218, 196),  0.948),
    ("LECLERC", "hyper_one", (188, 24, 38),  0.940),
    ("NORRIS",  "nebula",    (168, 42, 220), 0.932),
    ("BARRICH", "roadster",  (170, 26, 46),  0.922),
    ("MASSA",   "wrx",       (24, 104, 218), 0.914),
    ("ALONSO",  "senna",     (80, 92, 110),  0.904),
    ("PIQUET",  "divo",      (180, 190, 206),0.896),
    ("FITTIP",  "defender",  (24, 116, 208), 0.884),
]


def lerp_col(c1, c2, t):
    t = max(0.0, min(1.0, t))
    return (
        int(c1[0] + (c2[0] - c1[0]) * t),
        int(c1[1] + (c2[1] - c1[1]) * t),
        int(c1[2] + (c2[2] - c1[2]) * t),
    )


# =============================================================================
# 2. CARREGADOR MULTI-ÂNGULO 360° (TRASEIRA, 3/4, LATERAL, FRENTE) + PADRONIZAÇÃO
# =============================================================================
class CarSpriteBank:
    def __init__(self):
        self.views = {}   # key -> {"rear": surf, "front": surf, "side": surf, "iso": surf}
        self._scaled_cache = {}
        for car in PLAYER_CARS:
            key = car["key"]
            self.views[key] = {}
            for v in ("rear", "front", "side", "iso"):
                fp = os.path.join(CARS_DIR, f"{key}_{v}.png")
                if os.path.exists(fp):
                    self.views[key][v] = pygame.image.load(fp).convert_alpha()

    def get_view(self, key, view_name, target_w, flip_x=False):
        vdict = self.views.get(key, {})
        src = vdict.get(view_name) or vdict.get("rear")
        if src is None:
            return None
        qw = max(14, int(round(target_w)))
        ck = (key, view_name, qw, flip_x)
        surf = self._scaled_cache.get(ck)
        if surf is None:
            sw, sh = src.get_size()
            qh = max(10, int(sh * (qw / max(1, sw))))
            surf = pygame.transform.smoothscale(src, (qw, qh))
            if flip_x:
                surf = pygame.transform.flip(surf, True, False)
            if len(self._scaled_cache) > 800:
                self._scaled_cache.clear()
            self._scaled_cache[ck] = surf
        return surf

    def get_360_sprite(self, key, yaw_deg, base_rear_w):
        """
        Retorna o sprite 3D real correspondente ao ângulo da câmera em torno do carro (0..360°):
          0°   = Traseira pura (nunca anda de lado!)
          45°  = 3/4 Direita
          90°  = Lateral Direita (comprimento real ~2.05x largura!)
          135° = 3/4 Frente Direita
          180° = Frente pura
          225° = 3/4 Frente Esquerda
          270° = Lateral Esquerda
          315° = 3/4 Esquerda
        """
        ang = yaw_deg % 360.0
        # Escolhe vista real e largura proporcional ao ângulo (largura ~2.0m na frente/trás, comprimento ~4.3m na lateral!)
        if ang < 28.0 or ang >= 332.0:
            return self.get_view(key, "rear", base_rear_w, False), "rear"
        elif 28.0 <= ang < 68.0:
            return self.get_view(key, "iso", base_rear_w * 1.48, False), "iso"
        elif 68.0 <= ang < 112.0:
            return self.get_view(key, "side", base_rear_w * 1.92, True), "side"
        elif 112.0 <= ang < 152.0:
            return self.get_view(key, "iso", base_rear_w * 1.48, True), "iso"
        elif 152.0 <= ang < 208.0:
            return self.get_view(key, "front", base_rear_w * 1.02, False), "front"
        elif 208.0 <= ang < 248.0:
            return self.get_view(key, "iso", base_rear_w * 1.48, False), "iso"
        elif 248.0 <= ang < 292.0:
            return self.get_view(key, "side", base_rear_w * 1.92, False), "side"
        else:
            return self.get_view(key, "iso", base_rear_w * 1.48, True), "iso"

    def get_iso(self, key, max_w, max_h):
        vdict = self.views.get(key, {})
        src = vdict.get("iso") or vdict.get("rear")
        if src is None:
            return None
        sw, sh = src.get_size()
        scale = min(max_w / max(1, sw), max_h / max(1, sh))
        return pygame.transform.smoothscale(src, (max(16, int(sw * scale)), max(12, int(sh * scale))))


# =============================================================================
# 3. ÁUDIO PROCEDURAL REALISTA (MOTOR + PNEU + ZEBRA + CHUVA)
# =============================================================================
class SoundManager:
    def __init__(self):
        self.enabled = True
        self.muted = False
        self.engine_channels = []
        self.engine_sounds = []
        self.screech_ch = None
        self.curb_ch = None
        self.rain_ch = None
        self.beep_lo = None
        self.beep_hi = None
        self.crash_snd = None
        self._init_audio()

    def _make_sound(self, samples):
        return pygame.mixer.Sound(buffer=array.array('h', samples).tobytes())

    def _init_audio(self):
        try:
            pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
            pygame.mixer.set_num_channels(10)
            sr = 22050

            # 3 faixas de RPM do motor para crossfade contínuo sem cliques
            for base_hz in (74.0, 142.0, 244.0):
                n = int(sr * 0.45)
                hz = max(1, round(base_hz * 0.45)) / 0.45
                samps = []
                for i in range(n):
                    t = i / sr
                    v = (
                        0.46 * math.sin(2 * math.pi * hz * t)
                        + 0.28 * math.sin(2 * math.pi * hz * 2.0 * t + 0.4)
                        + 0.16 * math.sin(2 * math.pi * hz * 3.0 * t + 1.1)
                        + 0.10 * math.sin(2 * math.pi * hz * 4.0 * t)
                    )
                    samps.append(int(max(-1.0, min(1.0, v)) * 12000))
                snd = self._make_sound(samps)
                ch = pygame.mixer.Channel(len(self.engine_sounds))
                ch.play(snd, loops=-1)
                ch.set_volume(0.0)
                self.engine_sounds.append(snd)
                self.engine_channels.append(ch)

            # Chiado de pneu
            n_sc = int(sr * 0.35)
            sc = [int(max(-1.0, min(1.0, 0.65 * math.sin(2 * math.pi * (860 + 55 * math.sin(2 * math.pi * 11 * (i / sr))) * (i / sr)) + random.uniform(-0.35, 0.35))) * 9000) for i in range(n_sc)]
            self._sc_snd = self._make_sound(sc)
            self.screech_ch = pygame.mixer.Channel(4)
            self.screech_ch.play(self._sc_snd, loops=-1)
            self.screech_ch.set_volume(0.0)

            # Vibração de zebra
            n_cb = int(sr * 0.25)
            cb = [int(math.sin(2 * math.pi * 52 * (i / sr)) * (0.6 + 0.4 * math.sin(2 * math.pi * 24 * (i / sr))) * 13500) for i in range(n_cb)]
            self._cb_snd = self._make_sound(cb)
            self.curb_ch = pygame.mixer.Channel(5)
            self.curb_ch.play(self._cb_snd, loops=-1)
            self.curb_ch.set_volume(0.0)

            # Som ambiente de chuva
            n_rn = int(sr * 0.75)
            rn = []
            pv = 0.0
            for _ in range(n_rn):
                pv = 0.72 * pv + 0.28 * random.uniform(-1.0, 1.0)
                rn.append(int(max(-1.0, min(1.0, pv)) * 8800))
            self._rn_snd = self._make_sound(rn)
            self.rain_ch = pygame.mixer.Channel(6)
            self.rain_ch.play(self._rn_snd, loops=-1)
            self.rain_ch.set_volume(0.0)

            self.beep_lo = self._make_tone(520, 0.14, 12000)
            self.beep_hi = self._make_tone(980, 0.32, 15000)

            # Batida leve (raspão metálico)
            n_cr = int(sr * 0.22)
            cr = [int(max(-1.0, min(1.0, (math.sin(2 * math.pi * (110 - 65 * i / n_cr) * (i / sr)) * 0.55 + random.uniform(-0.55, 0.55)) * ((1.0 - i / n_cr) ** 1.8))) * 17500) for i in range(n_cr)]
            self.crash_snd = self._make_sound(cr)

            # Batida forte (impacto pesado + estilhaço de fibra de carbono)
            n_hc = int(sr * 0.48)
            hc = []
            for i in range(n_hc):
                t = i / sr
                env = (1.0 - i / n_hc) ** 1.35
                thud = math.sin(2 * math.pi * (68 - 38 * i / n_hc) * t) * 0.65
                crunch = random.uniform(-0.85, 0.85) * (0.45 + 0.55 * math.sin(2 * math.pi * 42 * t))
                hc.append(int(max(-1.0, min(1.0, (thud + crunch) * env)) * 22000))
            self.heavy_crash_snd = self._make_sound(hc)
        except Exception:
            self.enabled = False

    def _make_tone(self, hz, dur, amp):
        sr = 22050
        n = int(sr * dur)
        return self._make_sound([int(math.sin(2 * math.pi * hz * (i / sr)) * amp * min(1.0, i / 250.0) * max(0.0, 1.0 - i / n)) for i in range(n)])

    def update(self, rpm_norm, throttle, slip, on_curb, active, wetness=0.0):
        if not self.enabled:
            return
        if self.muted or not active:
            for ch in self.engine_channels:
                ch.set_volume(0.0)
            for ch in (self.screech_ch, self.curb_ch, self.rain_ch):
                if ch:
                    ch.set_volume(0.0)
            return
        base_vol = 0.16 + 0.16 * throttle
        r = max(0.0, min(1.0, rpm_norm))
        for ch, w in zip(self.engine_channels, (max(0.0, 1.0 - r * 1.9), max(0.0, 1.0 - abs(r - 0.52) * 2.2), max(0.0, (r - 0.42) * 1.75))):
            ch.set_volume(min(0.40, base_vol * w))
        if self.screech_ch:
            self.screech_ch.set_volume(min(0.26, max(0.0, (slip - 0.34) * 0.42)))
        if self.curb_ch:
            self.curb_ch.set_volume(0.24 if on_curb else 0.0)
        if self.rain_ch:
            self.rain_ch.set_volume(min(0.30, wetness * 0.30))

    def play_beep(self, go=False):
        if self.enabled and not self.muted:
            (self.beep_hi if go else self.beep_lo).play()

    def play_crash(self, heavy=False):
        if self.enabled and not self.muted:
            snd = getattr(self, "heavy_crash_snd", self.crash_snd) if heavy else self.crash_snd
            if snd:
                snd.play()

    def toggle_mute(self):
        self.muted = not self.muted


# =============================================================================
# 4. CIRCUITO COMPLETO DE INTERLAGOS (4.309 M, 1.436 SEGMENTOS DE 3 M)
# =============================================================================
class InterlagosTrack:
    def __init__(self):
        self.segments = []
        self.map_points = []
        self._build_interlagos()

    def _catmull_rom(self, p0, p1, p2, p3, t):
        t2 = t * t
        t3 = t2 * t
        out = []
        for k in range(3):
            out.append(0.5 * (
                (2 * p1[k]) + (-p0[k] + p2[k]) * t +
                (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t2 +
                (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * t3
            ))
        return tuple(out)

    def _build_interlagos(self):
        # Pontos de controle oficiais do traçado fechado de Interlagos (anti-horário, elevação real em metros)
        ctrl = [
            (0.24, 0.58, 782.0),  # Saída Arquibancadas
            (0.20, 0.42, 785.5),  # Linha de Largada / Chegada (Boxes)
            (0.16, 0.25, 786.0),  # Final da Reta dos Boxes
            (0.11, 0.14, 777.0),  # T1 — S do Senna (Esquerda descendo)
            (0.15, 0.08, 769.0),  # T2 — S do Senna (Direita descendo)
            (0.27, 0.05, 761.0),  # T3 — Curva do Sol
            (0.42, 0.11, 756.0),  # Saída Curva do Sol
            (0.60, 0.20, 754.0),  # Reta Oposta (DRS 1)
            (0.79, 0.29, 752.0),  # Final Reta Oposta
            (0.89, 0.39, 748.0),  # T4 — Descida do Lago
            (0.84, 0.51, 746.0),  # T5 — Saída Descida do Lago
            (0.68, 0.49, 752.0),  # T6 — Ferradura
            (0.56, 0.42, 758.0),  # T7 — Ferradura saída
            (0.47, 0.45, 760.0),  # T8 — Laranjinha
            (0.49, 0.57, 758.0),  # T9 — Pinheirinho
            (0.62, 0.64, 756.0),  # Aproximação Bico de Pato
            (0.67, 0.72, 754.0),  # T10 — Bico de Pato
            (0.57, 0.75, 752.0),  # Saída Bico de Pato
            (0.44, 0.79, 745.0),  # T11 — Mergulho
            (0.32, 0.87, 747.0),  # T12 — Junção
            (0.24, 0.80, 758.0),  # T13 — Café (início da subida)
            (0.22, 0.70, 770.0),  # T14–15 — Subida dos Boxes
        ]

        dense = []
        nc = len(ctrl)
        for i in range(nc):
            p0, p1, p2, p3 = ctrl[(i - 1) % nc], ctrl[i], ctrl[(i + 1) % nc], ctrl[(i + 2) % nc]
            for s in range(32):
                dense.append(self._catmull_rom(p0, p1, p2, p3, s / 32.0))

        cum = [0.0]
        for i in range(1, len(dense) + 1):
            a, b = dense[i - 1], dense[i % len(dense)]
            cum.append(cum[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
        total_2d = cum[-1]

        n_segs = int(round(TRACK_LENGTH_M / SEG_LEN))  # 1.436 segmentos de 3 m!
        pts = []
        for idx in range(n_segs):
            target = (idx / n_segs) * total_2d
            lo, hi = 0, len(cum) - 2
            while lo < hi:
                mid = (lo + hi) // 2
                if cum[mid + 1] < target:
                    lo = mid + 1
                else:
                    hi = mid
            span = max(1e-9, cum[lo + 1] - cum[lo])
            f = (target - cum[lo]) / span
            a, b = dense[lo], dense[(lo + 1) % len(dense)]
            pts.append((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f))

        # Pontos reduzidos (a cada 4 segmentos) para desenhar minimapa super rápido
        self.map_points = [(pts[i][0], pts[i][1]) for i in range(0, n_segs, 4)]

        # Curvatura real em metros/seg² para o projetor 3D em metros
        raw_curv = []
        step_k = 6
        for i in range(n_segs):
            pm, p0, pp = pts[(i - step_k) % n_segs], pts[i], pts[(i + step_k) % n_segs]
            a1 = math.atan2(p0[1] - pm[1], p0[0] - pm[0])
            a2 = math.atan2(pp[1] - p0[1], pp[0] - p0[0])
            da = (a2 - a1 + math.pi) % (2 * math.pi) - math.pi
            # Converte ângulo de giro em curvatura lateral suave (da > 0 = direita, da < 0 = esquerda)
            raw_curv.append(da * 0.085)

        curv = []
        for i in range(n_segs):
            c = sum(raw_curv[(i + k) % n_segs] for k in range(-4, 5)) / 9.0
            curv.append(max(-0.045, min(0.045, c)))

        corner_zones = [
            (0.00, 0.08, "RETA DOS BOXES • DRS", True,  1),
            (0.08, 0.16, "CURVAS 1–2 • S DO SENNA", False, 1),
            (0.16, 0.25, "CURVA 3 • CURVA DO SOL", False, 1),
            (0.25, 0.37, "RETA OPOSTA • ZONA DRS", True,  2),
            (0.37, 0.46, "CURVAS 4–5 • DESCIDA DO LAGO", False, 2),
            (0.46, 0.55, "CURVAS 6–7 • FERRADURA", False, 2),
            (0.55, 0.61, "CURVA 8 • LARANJINHA", False, 2),
            (0.61, 0.67, "CURVA 9 • PINHEIRINHO", False, 2),
            (0.67, 0.75, "CURVA 10 • BICO DE PATO", False, 2),
            (0.75, 0.82, "CURVA 11 • MERGULHO", False, 3),
            (0.82, 0.88, "CURVA 12 • JUNÇÃO", False, 3),
            (0.88, 0.94, "CURVA 13 • CAFÉ (SUBIDA)", False, 3),
            (0.94, 1.00, "CURVAS 14–15 • SUBIDA DOS BOXES", True, 3),
        ]
        braking_u = [0.085, 0.372, 0.682, 0.822]

        self.segments = []
        base_elev = 745.0
        elev_scale = 0.55  # Relevo realista em metros (40 m reais -> 22 m de aclives/declives claros!)

        for i in range(n_segs):
            u = i / n_segs
            y1 = (pts[i][2] - base_elev) * elev_scale
            y2 = (pts[(i + 1) % n_segs][2] - base_elev) * elev_scale

            name, drs, sector = "INTERLAGOS", False, 1
            for u0, u1, cname, cdrs, csec in corner_zones:
                if u0 <= u < u1:
                    name, drs, sector = cname, cdrs, csec
                    break

            c_val = curv[i]
            # Curvatura normalizada [-1..+1] para física do carro e IA
            curve_phys = c_val / 0.011
            ideal_x = max(-0.72, min(0.72, curve_phys * 0.22))

            props = []
            if i == 10:
                props.append(("gantry", 0.0, "INTERLAGOS • SÃO PAULO"))
            if u < 0.09 or u > 0.96:
                if i % 16 == 0:
                    props.append(("pit", -1.78, ""))
                if i % 20 == 0:
                    props.append(("grandstand", 1.85, ""))
            elif (0.86 <= u <= 0.96) or (0.09 <= u <= 0.17):
                if i % 20 == 0:
                    props.append(("grandstand", -1.85 if u > 0.85 else 1.85, ""))

            # Placas 150m / 100m / 50m (a 50, 33 e 17 segmentos antes das freadas!)
            for bu in braking_u:
                ti = int(bu * n_segs)
                if i == (ti - 50) % n_segs:
                    props.append(("board", -1.42, "150"))
                    props.append(("board",  1.42, "150"))
                elif i == (ti - 33) % n_segs:
                    props.append(("board", -1.42, "100"))
                    props.append(("board",  1.42, "100"))
                elif i == (ti - 17) % n_segs:
                    props.append(("board", -1.42, "50"))
                    props.append(("board",  1.42, "50"))

            if i == int(0.26 * n_segs) or i == int(0.95 * n_segs):
                props.append(("drs_arch", 0.0, "DRS"))

            if i % 12 == 0 and not any(p[0] in ("pit", "grandstand") for p in props):
                side = -1 if (i % 24 == 0) else 1
                props.append(("tree", side * (2.15 + (i % 5) * 0.35), ""))
            if i % 65 == 0:
                props.append(("tower", 2.45 if (i % 130 == 0) else -2.45, ""))

            has_curb = abs(curve_phys) > 0.42 or u < 0.16 or (0.36 <= u <= 0.88)

            self.segments.append({
                "index": i,
                "z": i * SEG_LEN,
                "y": y1,
                "y_next": y2,
                "slope": (y2 - y1) / SEG_LEN,
                "curve": c_val,          # metros/seg² para o projetor 3D
                "curve_phys": curve_phys,# normalizado para física lateral
                "ideal_x": ideal_x,
                "name": name,
                "drs": drs,
                "sector": sector,
                "has_curb": has_curb,
                "has_gravel": abs(curve_phys) > 1.15,
                "props": props
            })

        self.total_z = n_segs * SEG_LEN

    def seg_at(self, z):
        idx = int((z % self.total_z) / SEG_LEN) % len(self.segments)
        return self.segments[idx]


# =============================================================================
# 5. FÍSICA AUTOMOTIVA REALISTA (7 MARCHAS, RPM, ERS, DRS, CHUVA, PNEUS)
# =============================================================================
class PlayerCar:
    def __init__(self, car_spec):
        self.spec = car_spec
        self.z = 24.0
        self.x = -0.34
        self.speed_ms = 0.0
        self.lat_vel = 0.0
        self.steer = 0.0
        self.slip_angle = 0.0
        self.gear = 1
        self.manual_gear = False
        self.rpm = 3400.0
        self.throttle = 0.0
        self.brake = 0.0
        self.ers = 100.0
        self.ers_active = False
        self.drs_open = False
        self.slipstream = 0.0
        self.tire_temp = 78.0
        self.tire_wear = 0.0
        self.on_curb = False
        self.off_track = False
        self.track_warnings = 0
        self._off_latch = False
        self.shake = 0.0
        self.lap = 1
        self.lap_time = 0.0
        self.best_lap = None
        self.sector_start_t = 0.0
        self.cur_sector = 1
        self.sector_times = [None, None, None]
        self.best_sectors = [None, None, None]
        self.total_dist = 0.0
        self.finished = False
        self.finish_time = 0.0
        self.backfire = 0.0
        # Estado realista de batidas, giro (spin) e danos estruturais
        self.damage = 0.0               # 0% intacto .. 100% muito danificado
        self.spin_angle = 0.0           # ângulo visual de rodada (graus)
        self.spin_vel = 0.0             # velocidade de giro na colisão
        self.hit_cooldown = 0.0
        self.crash_flash = 0.0
        self.crash_msg = ""
        self.crash_msg_t = 0.0

        vmax = car_spec["top_kmh"] / 3.6
        self.gear_tops = [0.0, vmax * 0.27, vmax * 0.41, vmax * 0.55, vmax * 0.69, vmax * 0.82, vmax * 0.93, vmax * 1.04]

    @property
    def kmh(self):
        return self.speed_ms * 3.6

    def shift_up(self):
        if self.gear < 7:
            self.gear += 1

    def shift_down(self):
        if self.gear > 1:
            self.gear -= 1
            self.backfire = 0.14

    def update(self, dt, keys, track, ai_cars, race_running, wetness=0.0):
        seg = track.seg_at(self.z)
        if not race_running:
            rev = 1.0 if (keys[pygame.K_w] or keys[pygame.K_UP]) else 0.0
            self.rpm += ((3400 + rev * 6800 + random.uniform(-90, 90)) - self.rpm) * min(1.0, dt * 8.0)
            return

        want_thr = 1.0 if (keys[pygame.K_w] or keys[pygame.K_UP]) else 0.0
        want_brk = 1.0 if (keys[pygame.K_s] or keys[pygame.K_DOWN]) else 0.0
        want_str = (1.0 if (keys[pygame.K_d] or keys[pygame.K_RIGHT]) else 0.0) - \
                   (1.0 if (keys[pygame.K_a] or keys[pygame.K_LEFT]) else 0.0)
        want_boost = bool(keys[pygame.K_SPACE] or keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT])

        self.throttle += (want_thr - self.throttle) * min(1.0, dt * 10.0)
        self.brake += (want_brk - self.brake) * min(1.0, dt * 12.0)
        self.steer += (want_str - self.steer) * min(1.0, dt * (7.0 if want_str != 0 else 9.5))

        abs_x = abs(self.x)
        self.on_curb = (0.94 <= abs_x <= 1.18) and seg["has_curb"]
        self.off_track = abs_x > 1.18
        if self.off_track and not self._off_latch and self.speed_ms > 22:
            self._off_latch = True
            self.track_warnings += 1
        elif not self.off_track:
            self._off_latch = False

        self.slipstream = 0.0
        for ai in ai_cars:
            dz = (ai.z - self.z) % track.total_z
            if 7.0 < dz < 54.0 and abs(ai.x - self.x) < 0.34 and self.speed_ms > 32.0:
                self.slipstream = max(self.slipstream, 1.0 - dz / 54.0)

        # DRS bloqueado automaticamente na chuva forte (regra FIA)
        self.drs_open = seg["drs"] and (wetness < 0.35) and want_boost and self.brake < 0.1 and self.speed_ms > 34.0
        if want_boost and self.ers > 2.0 and self.throttle > 0.2:
            self.ers_active = True
            self.ers = max(0.0, self.ers - 22.0 * dt)
        else:
            self.ers_active = False
            regen = 2.5 + (22.0 * self.brake if self.speed_ms > 18.0 else 0.0)
            self.ers = min(100.0, self.ers + regen * dt)

        # Temperatura e aderência dos pneus (chuva reduz aderência, especialmente nas zebras!)
        heat_gain = (abs(self.slip_angle) * 24.0 + self.brake * 8.0 + (self.speed_ms / 95.0) * 3.0) * dt
        ambient_cool = 72.0 - wetness * 18.0
        cool = (self.tire_temp - ambient_cool) * (0.16 + wetness * 0.22) * dt
        self.tire_temp = max(55.0, min(124.0, self.tire_temp + heat_gain - cool))
        self.tire_wear = min(100.0, self.tire_wear + (0.04 + abs(self.slip_angle) * 0.25) * (1.0 - wetness * 0.3) * dt)

        ideal_temp = 94.0 - wetness * 16.0
        temp_grip = 1.0 - max(0.0, abs(self.tire_temp - ideal_temp) - 15.0) * 0.006
        wear_grip = 1.0 - (self.tire_wear * 0.0018)
        wet_grip = 1.0 - wetness * (0.36 if self.on_curb else 0.22)
        surf_grip = (0.55 if self.off_track else (0.90 if self.on_curb else 1.0)) * wet_grip
        # Penalidade realista de desempenho por danos estruturais / aerodinâmicos
        dmg_perf = 1.0 - (self.damage / 100.0) * 0.28
        dmg_grip = 1.0 - (self.damage / 100.0) * 0.22
        total_grip = self.spec["grip"] * temp_grip * wear_grip * surf_grip * dmg_grip

        if not self.manual_gear:
            if self.gear < 7 and self.speed_ms > self.gear_tops[self.gear] * 0.94:
                self.gear += 1
            elif self.gear > 1 and self.speed_ms < self.gear_tops[self.gear - 1] * 0.78:
                self.gear -= 1
                self.backfire = 0.12

        vmax = (self.spec["top_kmh"] / 3.6) * dmg_perf * (1.0 + (0.075 if self.drs_open else 0.0) + (0.055 if self.ers_active else 0.0) + self.slipstream * 0.05)
        gear_top = self.gear_tops[self.gear] * (1.07 if (self.drs_open or self.ers_active) else 1.0)
        torque = max(0.32, 1.38 - 0.52 * (self.gear / 7.0)) * (1.20 if self.ers_active else 1.0)
        if self.speed_ms > gear_top * 1.02:
            torque *= 0.15

        accel_force = self.throttle * 20.5 * self.spec["accel"] * dmg_perf * torque * (0.72 if self.off_track else 1.0)
        brake_force = self.brake * (34.0 + 0.18 * self.speed_ms) * self.spec["brake"] * surf_grip
        aero_drag = 0.00142 * (0.78 if self.drs_open else 1.0) * (1.0 - 0.25 * self.slipstream) * self.speed_ms * self.speed_ms
        roll_drag = (20.0 if self.off_track else (1.3 + wetness * 1.8)) + abs(self.slip_angle) * 12.0 + abs(self.spin_angle) * 0.35
        gravity_slope = -seg["slope"] * 18.0

        self.speed_ms = max(0.0, min(vmax, self.speed_ms + (accel_force - brake_force - aero_drag - roll_drag + gravity_slope) * dt))

        # Dinâmica lateral realista em curvas + recuperação de rodada após batida
        speed_norm = self.speed_ms / 88.0
        centrifugal = -seg["curve_phys"] * (speed_norm * speed_norm) * 0.92
        steer_auth = self.steer * (1.85 + 0.48 * min(1.0, speed_norm)) * total_grip
        self.lat_vel += ((steer_auth + centrifugal) - self.lat_vel) * min(1.0, dt * (7.8 * total_grip))
        self.x += self.lat_vel * dt * (0.45 + 0.72 * min(1.0, self.speed_ms / 24.0))

        # Decaimento realista do giro/derrapagem de batida (contra-esterço ajuda a segurar!)
        if abs(self.spin_vel) > 0.5 or abs(self.spin_angle) > 0.4:
            self.spin_vel -= self.steer * 140.0 * dt
            self.spin_angle += self.spin_vel * dt
            self.spin_vel *= max(0.0, 1.0 - 3.6 * dt)
            self.spin_angle *= max(0.0, 1.0 - 4.2 * dt)
            self.spin_angle = max(-52.0, min(52.0, self.spin_angle))
            if abs(self.spin_angle) > 8.0:
                self.slip_angle = max(self.slip_angle, 0.78)
        else:
            self.spin_angle = 0.0
            self.spin_vel = 0.0

        self.slip_angle = max(-1.0, min(1.0, max(self.slip_angle * 0.85, (abs(centrifugal) * 0.45 + abs(self.steer) * speed_norm * 0.26) / max(0.4, total_grip) - 0.36)))
        if self.brake > 0.75 and self.speed_ms > 40.0:
            self.slip_angle = max(self.slip_angle, 0.50)

        # Impacto realista na mureta lateral / barreira TecPro (com rebote limpo sem prender!)
        if self.x > 1.48 or self.x < -1.48:
            side = 1.0 if self.x > 0 else -1.0
            self.x = side * 1.45
            wall_impact = abs(self.lat_vel) * 28.0 + self.speed_ms * 0.32
            if self.hit_cooldown <= 0 and wall_impact > 18.0:
                dmg = min(22.0, wall_impact * 0.22)
                self.damage = min(100.0, self.damage + dmg)
                self.hit_cooldown = 0.48
                self.crash_flash = min(1.0, wall_impact / 65.0)
                self.spin_vel += -side * min(110.0, wall_impact * 1.6)
                self.crash_msg = f"IMPACTO NA BARREIRA! (-{int(dmg)}% CHASSI)"
                self.crash_msg_t = 1.5
            self.speed_ms *= 0.80
            self.lat_vel = -side * max(1.4, abs(self.lat_vel) * 0.55)
            self.shake = max(self.shake, 0.48)

        if self.hit_cooldown > 0:
            self.hit_cooldown = max(0.0, self.hit_cooldown - dt)
        if self.crash_flash > 0:
            self.crash_flash = max(0.0, self.crash_flash - dt * 2.4)
        if self.crash_msg_t > 0:
            self.crash_msg_t = max(0.0, self.crash_msg_t - dt)

        # Reparo rápido ao passar pela Reta dos Boxes (se estiver danificado)
        u_track = (self.z % track.total_z) / track.total_z
        if self.damage > 0 and (u_track < 0.05 or u_track > 0.96) and abs(self.x + 0.75) < 0.55:
            self.damage = max(0.0, self.damage - 24.0 * dt)

        if self.on_curb or self.off_track:
            self.shake = max(self.shake, 0.14 if self.on_curb else 0.22)
        self.shake = max(0.0, self.shake - dt * 1.6)
        self.backfire = max(0.0, self.backfire - dt)

        g_lo = self.gear_tops[self.gear - 1] * 0.65
        g_hi = self.gear_tops[self.gear]
        frac = max(0.0, min(1.06, (self.speed_ms - g_lo) / max(1.0, g_hi - g_lo)))
        self.rpm += ((3800 + frac * 8900) - self.rpm) * min(1.0, dt * 14.0)

        prev_z = self.z
        dz = self.speed_ms * dt
        self.z = (self.z + dz) % track.total_z
        self.total_dist += dz
        self.lap_time += dt

        new_sec = track.seg_at(self.z)["sector"]
        if new_sec != self.cur_sector:
            if self.cur_sector in (1, 2) and new_sec == self.cur_sector + 1:
                st = self.lap_time - self.sector_start_t
                self.sector_times[self.cur_sector - 1] = st
                if self.best_sectors[self.cur_sector - 1] is None or st < self.best_sectors[self.cur_sector - 1]:
                    self.best_sectors[self.cur_sector - 1] = st
                self.sector_start_t = self.lap_time
            self.cur_sector = new_sec

        if prev_z > track.total_z * 0.85 and self.z < track.total_z * 0.15:
            st3 = self.lap_time - self.sector_start_t
            self.sector_times[2] = st3
            if self.best_sectors[2] is None or st3 < self.best_sectors[2]:
                self.best_sectors[2] = st3
            if self.lap_time > 25.0:
                if self.best_lap is None or self.lap_time < self.best_lap:
                    self.best_lap = self.lap_time
                self.lap += 1
                self.lap_time = 0.0
                self.sector_start_t = 0.0


# =============================================================================
# 6. PILOTOS DE IA COMPETITIVOS EM INTERLAGOS
# =============================================================================
class AIDriver:
    def __init__(self, idx, name, car_key, dot_col, skill, start_z, start_x):
        self.idx = idx
        self.name = name
        self.car_key = car_key
        self.body_col = dot_col
        self.skill = skill
        self.z = start_z
        self.x = start_x
        self.target_x = start_x
        self.speed_ms = 0.0
        self.braking = False
        self.total_dist = start_z - 24.0
        self.lap = 1
        self.lane_timer = 0.4 + idx * 0.2
        # Estado físico de batida e rodada para carros da IA
        self.lat_vel = 0.0
        self.spin_angle = 0.0
        self.spin_vel = 0.0
        self.spin_timer = 0.0

    def apply_crash(self, impulse_z, impulse_x, spin_kick):
        self.speed_ms = max(4.0, self.speed_ms + impulse_z)
        self.lat_vel += impulse_x
        self.spin_vel += spin_kick
        self.spin_timer = max(self.spin_timer, 1.35 if abs(spin_kick) > 120 else 0.75)

    def update(self, dt, track, player_car, wetness=0.0):
        # Se o carro da IA foi atingido em uma batida, gira em 360° reais (trocando ângulos 3D!) e depois realinha reto!
        if self.spin_timer > 0:
            self.spin_timer = max(0.0, self.spin_timer - dt)
            self.spin_angle = (self.spin_angle + self.spin_vel * dt) % 360.0
            self.spin_vel *= max(0.0, 1.0 - 2.8 * dt)
            self.x += self.lat_vel * dt
            self.lat_vel *= max(0.0, 1.0 - 3.2 * dt)
            self.x = max(-1.44, min(1.44, self.x))
            self.speed_ms = max(6.0, self.speed_ms - 22.0 * dt)
            self.braking = True
            dz = self.speed_ms * dt
            self.z = (self.z + dz) % track.total_z
            self.total_dist += dz
            return
        elif abs(self.spin_angle) > 0.5:
            # Volta pelo caminho mais curto para 0° (SEMPRE reto na pista, nunca anda de lado!)
            signed = ((self.spin_angle + 180.0) % 360.0) - 180.0
            signed *= max(0.0, 1.0 - 9.0 * dt)
            self.spin_angle = 0.0 if abs(signed) < 2.0 else (signed % 360.0)
        else:
            self.spin_angle = 0.0

        seg = track.seg_at(self.z)
        n_segs = len(track.segments)
        # Olha ~165m (55 segmentos de 3m) à frente para frear nas curvas de Interlagos!
        max_c = 0.0
        for look in range(4, 56, 4):
            s_a = track.segments[(seg["index"] + look) % n_segs]
            max_c = max(max_c, abs(s_a["curve_phys"]))

        wet_pace = 1.0 - wetness * 0.13
        base_top = 88.0 * self.skill * wet_pace
        if seg["drs"] and wetness < 0.35:
            base_top *= 1.045
        corner_lim = max(29.0, (96.0 - max_c * (13.0 + wetness * 3.0)) * wet_pace) * self.skill

        diff = player_car.total_dist - self.total_dist
        rubber = 1.06 if diff > 160 else (0.94 if diff < -220 else 1.0)
        target = min(base_top, corner_lim) * rubber

        if self.speed_ms > target + 2.5:
            self.braking = True
            self.speed_ms = max(target, self.speed_ms - 28.0 * dt)
        else:
            self.braking = False
            self.speed_ms = min(target, self.speed_ms + 17.5 * self.skill * dt)

        self.lane_timer -= dt
        if self.lane_timer <= 0:
            self.lane_timer = 0.45 + random.random() * 0.5
            self.target_x = max(-0.78, min(0.78, seg["ideal_x"] + (self.idx % 3 - 1) * 0.28))
        self.x += (self.target_x - self.x) * min(1.0, dt * 3.2)

        dz = self.speed_ms * dt
        prev_z = self.z
        self.z = (self.z + dz) % track.total_z
        self.total_dist += dz
        if prev_z > track.total_z * 0.85 and self.z < track.total_z * 0.15:
            self.lap += 1


# =============================================================================
# 7. PROJEÇÃO 3D REALISTA (EM METROS), SPRITES REAIS E OBJETOS DE INTERLAGOS
# =============================================================================
class Particle:
    __slots__ = ("x", "y", "vx", "vy", "r", "col", "life", "max_life", "grav", "kind")
    def __init__(self, x, y, vx, vy, r, col, max_life, grav=0.0, kind="circle"):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.r, self.col, self.life, self.max_life = r, col, 0.0, max_life
        self.grav = grav
        self.kind = kind


def project_meters(wx, wy, wz, cam_x, cam_y, cam_z, horizon_y):
    """Projeção perspectiva limpa e simétrica em metros reais."""
    dz = wz - cam_z
    if dz <= 0.35:
        return None
    scale = FOCAL / dz
    sx = WIDTH * 0.5 + (wx - cam_x) * scale
    sy = horizon_y - (wy - cam_y) * scale
    sw = ROAD_HALF_WIDTH * scale
    return (sx, sy, sw, scale)


def draw_quad(surf, col, x1, y1, w1, x2, y2, w2):
    iy1 = int(math.ceil(y1)) + 1
    iy2 = int(math.floor(y2))
    if iy1 <= iy2:
        return
    pygame.draw.polygon(surf, col, [
        (int(x1 - w1), iy1), (int(x1 + w1), iy1), (int(x2 + w2), iy2), (int(x2 - w2), iy2)
    ])


def draw_car_sprite(surf, bank, car_key, cx, cy, target_w, steer=0.0, braking=False,
                    ers_active=False, backfire=False, rain_light=False, drs_open=False,
                    view_yaw_deg=0.0, roll_deg=0.0):
    """
    Renderiza o carro 3D real no ângulo correto (0°=Traseira, 45°=3/4, 90°=Lateral, 180°=Frente)
    com tamanho padronizado, inclinação suave (nunca tomba de lado!), freio, luz FIA e chamas!
    """
    spr, vtype = bank.get_360_sprite(car_key, view_yaw_deg, target_w)
    if spr is None:
        return
    w, h = spr.get_size()

    # 1. Sombra realista proporcional à pegada do carro no asfalto
    sh_rect = pygame.Rect(cx - int(w * 0.52), cy - int(h * 0.14), int(w * 1.04), max(4, int(h * 0.24)))
    sh_surf = pygame.Surface((sh_rect.w, sh_rect.h), pygame.SRCALPHA)
    pygame.draw.ellipse(sh_surf, (8, 10, 14, 185), sh_surf.get_rect())
    surf.blit(sh_surf, sh_rect.topleft)

    # 2. Inclinação lateral leve (limitada a +-9° — o carro NUNCA parece tombar ou andar de lado!)
    safe_roll = max(-9.0, min(9.0, -steer * 2.2 + roll_deg * 0.16))
    if abs(safe_roll) > 0.45 and w > 30:
        img = pygame.transform.rotozoom(spr, safe_roll, 1.0)
    else:
        img = spr
    iw, ih = img.get_size()
    top_y = cy - ih
    surf.blit(img, (cx - iw // 2, top_y))

    # Efeitos traseiros (lanternas, DRS, luz de chuva e chamas) somente quando a traseira está visível!
    if vtype == "rear":
        if braking and w > 34:
            gl_w = max(12, int(w * 0.24))
            gl_h = max(7, int(h * 0.18))
            gy = top_y + int(h * 0.36)
            glow = pygame.Surface((gl_w, gl_h), pygame.SRCALPHA)
            pygame.draw.ellipse(glow, (255, 28, 32, 165), glow.get_rect())
            surf.blit(glow, (cx - int(w * 0.43), gy))
            surf.blit(glow, (cx + int(w * 0.43) - gl_w, gy))

        if drs_open and w > 95:
            pygame.draw.line(surf, (0, 232, 255), (cx - int(w * 0.34), top_y + int(h * 0.12)),
                             (cx + int(w * 0.34), top_y + int(h * 0.12)), 2)

        if rain_light and w > 30:
            blink = (pygame.time.get_ticks() // 170) % 2 == 0
            ry = cy - int(h * 0.22)
            rsz = max(2, int(w * 0.022))
            if blink:
                pygame.draw.rect(surf, (255, 42, 42), (cx - rsz // 2, ry - rsz // 2, rsz, rsz))
                if w > 80:
                    rg = pygame.Surface((rsz * 5, rsz * 5), pygame.SRCALPHA)
                    pygame.draw.circle(rg, (255, 28, 28, 105), (rsz * 5 // 2, rsz * 5 // 2), rsz * 2)
                    surf.blit(rg, (cx - rsz * 5 // 2, ry - rsz * 5 // 2))

        if (ers_active or backfire) and w > 70:
            ey = cy - int(h * 0.18)
            for ex_off in (-0.13, 0.13):
                ex = cx + int(w * ex_off)
                fr = random.randint(max(4, w // 26), max(8, w // 15))
                fcol = (0, 224, 255) if ers_active else (255, 168, 38)
                pygame.draw.circle(surf, fcol, (ex, ey), fr)
                pygame.draw.circle(surf, (255, 252, 225), (ex, ey), max(2, fr // 2))
    elif vtype == "front" and w > 48:
        # Brilho dos faróis dianteiros quando o Drone passa pela frente do carro!
        hl_w = max(12, int(w * 0.22))
        hl_h = max(8, int(h * 0.18))
        hy = top_y + int(h * 0.44)
        hg = pygame.Surface((hl_w, hl_h), pygame.SRCALPHA)
        pygame.draw.ellipse(hg, (255, 252, 220, 155), hg.get_rect())
        surf.blit(hg, (cx - int(w * 0.43), hy))
        surf.blit(hg, (cx + int(w * 0.43) - hl_w, hy))


def draw_prop(surf, ptype, text, sx, sy, scale, clip_y, side=0):
    """Desenha arquibancadas, boxes, pórticos, placas 150/100/50 e árvores SEMPRE fora da pista."""
    if sy > clip_y + 20 or scale <= 0:
        return

    if ptype == "gantry":
        gw = int(ROAD_HALF_WIDTH * 1.22 * scale)
        gh = int(7.8 * scale)
        if gw < 14 or gh < 8 or gw > WIDTH * 1.6:
            return
        pw = max(3, int(0.50 * scale))
        bh = max(5, int(1.6 * scale))
        pygame.draw.rect(surf, (216, 220, 228), (sx - gw, sy - gh, pw, gh))
        pygame.draw.rect(surf, (216, 220, 228), (sx + gw - pw, sy - gh, pw, gh))
        pygame.draw.rect(surf, (18, 26, 44), (sx - gw, sy - gh, gw * 2, bh))
        pygame.draw.rect(surf, (22, 168, 76), (sx - gw, sy - gh + bh - max(2, bh // 5), gw * 2, max(2, bh // 5)))
        if gw > 85:
            for k in range(5):
                lx = sx - int(gw * 0.36) + int(k * gw * 0.18)
                pygame.draw.rect(surf, (16, 18, 22), (lx - 6, sy - gh + bh, 12, 20))
    elif ptype == "drs_arch":
        gw = int(ROAD_HALF_WIDTH * 1.18 * scale)
        gh = int(7.0 * scale)
        if gw < 12 or gw > WIDTH * 1.6:
            return
        pw = max(2, int(0.38 * scale))
        bh = max(4, int(1.0 * scale))
        pygame.draw.rect(surf, (32, 38, 52), (sx - gw, sy - gh, pw, gh))
        pygame.draw.rect(surf, (32, 38, 52), (sx + gw - pw, sy - gh, pw, gh))
        pygame.draw.rect(surf, (0, 182, 142), (sx - gw, sy - gh, gw * 2, bh))
    elif ptype == "grandstand":
        # Ancora a borda INTERNA fora da mureta e estende para FORA da pista (nunca invade o asfalto!)
        bw = int(20.0 * scale)
        bh = int(10.5 * scale)
        if bw < 10:
            return
        bx = int(sx - bw) if side < 0 else int(sx)
        pygame.draw.rect(surf, (58, 64, 76), (bx, sy - bh, bw, bh))
        for r in range(5):
            ry = sy - int(bh * (0.14 + r * 0.14))
            col = (232, 198, 42) if r % 2 == 0 else (34, 138, 72)
            pygame.draw.rect(surf, col, (bx + 3, ry, max(2, bw - 6), max(2, bh // 14)))
        roof_h = max(3, int(bh * 0.14))
        pygame.draw.rect(surf, (226, 232, 240), (bx - 3, sy - bh - roof_h, bw + 6, roof_h))
        pygame.draw.rect(surf, (140, 148, 160), (bx - 3, sy - bh, bw + 6, max(2, roof_h // 3)))
    elif ptype == "pit":
        # Prédio dos boxes ancorado estritamente fora da mureta esquerda!
        bw = int(15.0 * scale)
        bh = int(7.2 * scale)
        if bw < 8:
            return
        bx = int(sx - bw) if side < 0 else int(sx)
        pygame.draw.rect(surf, (206, 212, 222), (bx, sy - bh, bw, bh))
        pygame.draw.rect(surf, (28, 34, 46), (bx + 4, sy - int(bh * 0.52), max(2, bw - 8), int(bh * 0.52)))
        pygame.draw.rect(surf, (22, 146, 72), (bx, sy - bh, bw, max(2, bh // 6)))
        pygame.draw.rect(surf, (44, 62, 86), (bx + 4, sy - int(bh * 0.80), max(2, bw - 8), max(2, int(bh * 0.20))))
    elif ptype == "board":
        bw = max(6, int(1.35 * scale))
        bh = max(5, int(1.05 * scale))
        post = max(2, int(0.95 * scale))
        bx = int(sx - bw) if side < 0 else int(sx)
        cx_b = bx + bw // 2
        pygame.draw.rect(surf, (172, 178, 188), (cx_b - 1, sy - post, 3, post))
        pygame.draw.rect(surf, (244, 246, 248), (bx, sy - post - bh, bw, bh))
        pygame.draw.rect(surf, (24, 26, 32), (bx, sy - post - bh, bw, bh), 1)
        if bw >= 22:
            f = pygame.font.SysFont("consolas", max(10, int(bh * 0.62)), bold=True)
            txt = f.render(text, True, (18, 20, 26))
            surf.blit(txt, (cx_b - txt.get_width() // 2, sy - post - bh + (bh - txt.get_height()) // 2))
    elif ptype == "tree":
        th = max(8, int(14.0 * scale))
        tw = max(5, int(7.4 * scale))
        cx_t = int(sx - tw * 0.55) if side < 0 else int(sx + tw * 0.55)
        trw = max(2, tw // 7)
        pygame.draw.rect(surf, (74, 52, 34), (cx_t - trw // 2, sy - int(th * 0.48), trw, int(th * 0.48)))
        pygame.draw.circle(surf, (26, 76, 34), (cx_t, int(sy - th * 0.62)), int(tw * 0.48))
        pygame.draw.circle(surf, (36, 98, 44), (int(cx_t - tw * 0.16), int(sy - th * 0.74)), int(tw * 0.38))
        pygame.draw.circle(surf, (46, 114, 52), (int(cx_t + tw * 0.14), int(sy - th * 0.78)), int(tw * 0.34))
    elif ptype == "tower":
        th = max(12, int(20.0 * scale))
        tw = max(2, int(0.55 * scale))
        cx_tw = int(sx - tw * 2) if side < 0 else int(sx + tw * 2)
        pygame.draw.rect(surf, (152, 160, 174), (cx_tw - tw // 2, sy - th, tw, th))
        hw = max(6, int(2.8 * scale))
        pygame.draw.rect(surf, (232, 240, 250), (cx_tw - hw // 2, sy - th, hw, max(3, int(0.75 * scale))))


# =============================================================================
# 8. LOOP PRINCIPAL DO SIMULADOR INTERLAGOS GP
# =============================================================================
class InterlagosGame:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("INTERLAGOS GP — Simulador Realista (4.309 km)")
        self.fullscreen = False
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.SCALED)
        self.clock = pygame.time.Clock()
        self.slowmo_timer = 0.0

        self.f_xs = pygame.font.SysFont("segoeui", 13, bold=True)
        self.f_sm = pygame.font.SysFont("segoeui", 16, bold=True)
        self.f_md = pygame.font.SysFont("segoeui", 21, bold=True)
        self.f_lg = pygame.font.SysFont("segoeui", 34, bold=True)
        self.f_xl = pygame.font.SysFont("consolas", 50, bold=True)
        self.f_mono = pygame.font.SysFont("consolas", 16, bold=True)

        self.bank = CarSpriteBank()
        self.sfx = SoundManager()
        self.track = InterlagosTrack()

        # Pré-renderiza o céu seco e o céu nublado/tempestade (altura completa para nunca sobrar borda preta!)
        self.sky_surf = pygame.Surface((WIDTH, HEIGHT))
        self.sky_storm_surf = pygame.Surface((WIDTH, HEIGHT)).convert_alpha()
        h_sky = self.sky_surf.get_height()
        s_top, s_mid, s_hor = (36, 44, 58), (64, 74, 88), (118, 128, 140)
        for y in range(h_sky):
            t = y / max(1, h_sky - 1)
            if t < 0.65:
                k = t / 0.65
                col = lerp_col(COL_SKY_TOP, COL_SKY_MID, k)
                scol = lerp_col(s_top, s_mid, k)
            else:
                k = (t - 0.65) / 0.35
                col = lerp_col(COL_SKY_MID, COL_SKY_HOR, k)
                scol = lerp_col(s_mid, s_hor, k)
            pygame.draw.line(self.sky_surf, col, (0, y), (WIDTH, y))
            pygame.draw.line(self.sky_storm_surf, scol, (0, y), (WIDTH, y))

        self.skyline = [(i * 46, random.randint(24, 76), random.randint(24, 42)) for i in range(44)]
        self.sky_offset = 0.0

        # Névoa atmosférica suave no horizonte (remove corte artificial entre pista e céu!)
        self.fog_dry = pygame.Surface((WIDTH, 76), pygame.SRCALPHA)
        self.fog_wet = pygame.Surface((WIDTH, 96), pygame.SRCALPHA)
        for y in range(76):
            a = int(135 * math.sin((y / 75.0) * math.pi))
            pygame.draw.line(self.fog_dry, (186, 208, 226, a), (0, y), (WIDTH, y))
        for y in range(96):
            a = int(185 * math.sin((y / 95.0) * math.pi))
            pygame.draw.line(self.fog_wet, (112, 122, 134, a), (0, y), (WIDTH, y))

        # Sistema de Clima ('CHUVA', 'DINAMICO', 'SECO')
        self.weather_mode = "CHUVA"
        self.wetness = 0.85
        self.lightning_alpha = 0.0
        self.next_lightning = random.uniform(5.0, 12.0)
        self.raindrops = [
            [random.uniform(0, WIDTH), random.uniform(0, HEIGHT), random.uniform(540, 920), random.uniform(12, 24)]
            for _ in range(150)
        ]

        self.state = "MENU"
        self.selected_car_idx = 0
        self.total_laps = 3
        # 5 Câmeras 3D: 0=Traseira, 1=Capô, 2=Drone 360°, 3=Drone Passagem (Flyby), 4=Helicóptero
        self.cam_mode = 0
        self.drone_angle = 35.0
        self.drone_auto = True
        self.drone_dragging = False
        self.drone_last_mx = 0
        self.particles = []
        self.lights_stage = 0
        self.lights_timer = 0.0
        self.race_time = 0.0
        self.player = None
        self.ai_cars = []
        self._setup_race()

    def _setup_race(self):
        self.player = PlayerCar(PLAYER_CARS[self.selected_car_idx])
        self.ai_cars = []
        for idx, (name, car_key, dot_col, skill) in enumerate(AI_DRIVERS):
            row = idx // 2
            gz = 42.0 + (4 - row) * 16.0 + (idx % 2) * 6.0
            gx = -0.38 if idx % 2 == 0 else 0.38
            self.ai_cars.append(AIDriver(idx, name, car_key, dot_col, skill, gz, gx))
        self.particles.clear()
        self.lights_stage = 0
        self.lights_timer = 0.0
        self.race_time = 0.0
        self.wetness = 0.85 if self.weather_mode == "CHUVA" else (0.15 if self.weather_mode == "DINAMICO" else 0.0)
        self.lightning_alpha = 0.0

    def cycle_weather(self):
        order = ("CHUVA", "DINAMICO", "SECO")
        self.weather_mode = order[(order.index(self.weather_mode) + 1) % len(order)]
        self.wetness = 0.85 if self.weather_mode == "CHUVA" else (0.0 if self.weather_mode == "SECO" else 0.25)

    def _update_weather(self, dt):
        if self.weather_mode == "CHUVA":
            target = 0.86
        elif self.weather_mode == "SECO":
            target = 0.0
        else:
            target = max(0.0, min(1.0, 0.5 + 0.5 * math.sin(self.race_time * 0.055 - 0.8)))
        self.wetness += (target - self.wetness) * min(1.0, dt * 0.65)

        if self.wetness > 0.68:
            self.next_lightning -= dt
            if self.next_lightning <= 0:
                self.lightning_alpha = 140.0
                self.next_lightning = random.uniform(6.0, 14.0)
        if self.lightning_alpha > 0:
            self.lightning_alpha = max(0.0, self.lightning_alpha - 420.0 * dt)

        if self.wetness > 0.08:
            wind_x = -self.player.steer * 250.0 - 65.0
            spd_boost = 1.0 + (self.player.speed_ms / 75.0) * 0.85
            for d in self.raindrops:
                d[0] += wind_x * dt
                d[1] += d[2] * spd_boost * dt
                if d[1] > HEIGHT + 20:
                    d[1] = random.uniform(-40, -5); d[0] = random.uniform(-60, WIDTH + 60)
                if d[0] < -80:
                    d[0] = WIDTH + 60
                elif d[0] > WIDTH + 80:
                    d[0] = -60

    def start_race(self):
        self._setup_race()
        self.state = "COUNTDOWN"
        self.lights_stage = 0
        self.lights_timer = 0.55

    def toggle_fullscreen(self):
        self.fullscreen = not self.fullscreen
        flags = pygame.SCALED | (pygame.FULLSCREEN if self.fullscreen else 0)
        try:
            self.screen = pygame.display.set_mode((WIDTH, HEIGHT), flags)
        except Exception:
            self.fullscreen = False
            self.screen = pygame.display.set_mode((WIDTH, HEIGHT))

    def _spawn_particle(self, x, y, vx, vy, r, col, life, grav=0.0, kind="circle"):
        if len(self.particles) < 180:
            self.particles.append(Particle(x, y, vx, vy, r, col, life, grav=grav, kind=kind))

    def _handle_collisions(self):
        """Simulação física realista de batidas entre carros (momento, giro, destroços, danos e slow-mo!)."""
        p = self.player
        for ai in self.ai_cars:
            dz = (ai.z - p.z + self.track.total_z * 0.5) % self.track.total_z - self.track.total_z * 0.5
            if abs(dz) < 5.6 and abs(ai.x - p.x) < 0.28:
                push = 1.0 if p.x >= ai.x else -1.0
                rel_z = p.speed_ms - ai.speed_ms          # m/s relativo longitudinal
                rel_x = (p.lat_vel - ai.lat_vel) * 8.0    # m/s relativo lateral
                impact_kmh = math.hypot(rel_z, rel_x) * 3.6
                heavy = impact_kmh > 52.0 or (dz > 0 and rel_z > 13.0)

                # Separação física para os carros nunca atravessarem um ao outro
                if abs(dz) < 3.6:
                    p.x = max(-1.50, min(1.50, p.x + push * 0.09))
                    ai.x = max(-1.50, min(1.50, ai.x - push * 0.12))

                if p.hit_cooldown <= 0:
                    p.hit_cooldown = 0.42
                    # Transferência realista de momento (conservação + amortecimento de batida)
                    if dz > 0 and rel_z > 2.0:
                        # Traseirada no carro da frente!
                        p.speed_ms = max(6.0, p.speed_ms - rel_z * 0.62 - 6.0)
                        ai_imp_z = min(22.0, rel_z * 0.58 + 5.0)
                    elif dz < 0 and rel_z < -2.0:
                        # Levou toque por trás!
                        p.speed_ms += min(12.0, -rel_z * 0.40)
                        ai_imp_z = -min(16.0, -rel_z * 0.55)
                    else:
                        # Toque lateral porta-com-porta!
                        p.speed_ms *= 0.90
                        ai_imp_z = -4.0

                    # Empurrão lateral + giro (rodada!) proporcional à violência da batida
                    lat_kick = (2.1 if heavy else 1.25) * push
                    p.lat_vel += lat_kick
                    p.spin_vel += -push * (min(175.0, 48.0 + impact_kmh * 1.45) if heavy else 38.0)

                    ai_spin = push * (min(260.0, 95.0 + impact_kmh * 2.1) if heavy else 62.0)
                    ai.apply_crash(ai_imp_z, -push * (2.2 if heavy else 1.15), ai_spin)

                    # Danos estruturais + feedback dramático de impacto
                    dmg = min(38.0, max(5.0, impact_kmh * 0.28))
                    p.damage = min(100.0, p.damage + dmg)
                    p.shake = 0.85 if heavy else 0.40
                    p.crash_flash = 0.95 if heavy else 0.45
                    if heavy:
                        self.slowmo_timer = 0.24  # Câmera lenta curta no momento exato do impacto!
                        p.crash_msg = f"BATIDA FORTE ({int(impact_kmh)} KM/H)! -{int(dmg)}% CHASSI"
                    else:
                        p.crash_msg = f"TOQUE COM {ai.name}! -{int(dmg)}% CHASSI"
                    p.crash_msg_t = 1.8
                    self.sfx.play_crash(heavy=heavy)

                    # Explosão de faíscas metálicas + estilhaços de fibra de carbono + fumaça!
                    cx_hit = WIDTH // 2 + int(push * -58)
                    cy_hit = HEIGHT - 120
                    n_sparks = 24 if heavy else 10
                    for _ in range(n_sparks):
                        self._spawn_particle(
                            cx_hit + random.randint(-24, 24), cy_hit + random.randint(-20, 10),
                            random.uniform(-340, 340), random.uniform(-320, -40),
                            random.randint(2, 4), random.choice([(255, 224, 80), (255, 148, 36), (255, 250, 210)]),
                            random.uniform(0.28, 0.55), grav=620.0, kind="spark"
                        )
                    # Pedaços escuros de fibra de carbono / carroceria voando!
                    n_deb = 14 if heavy else 4
                    for _ in range(n_deb):
                        dcol = random.choice([p.spec["body"], ai.body_col, (24, 26, 32), (38, 42, 50)])
                        self._spawn_particle(
                            cx_hit + random.randint(-30, 30), cy_hit + random.randint(-25, 10),
                            random.uniform(-290, 290), random.uniform(-380, -100),
                            random.randint(5, 10), dcol, random.uniform(0.45, 0.85), grav=740.0, kind="debris"
                        )
                    # Nuvem de fumaça de impacto
                    for _ in range(8 if heavy else 3):
                        self._spawn_particle(
                            cx_hit + random.randint(-35, 35), cy_hit,
                            random.uniform(-90, 90), random.uniform(-120, -30),
                            random.randint(10, 20), (210, 214, 220), 0.60, grav=-30.0, kind="circle"
                        )

    def _get_standings(self):
        entries = [("VOCÊ", self.player.total_dist, True, self.player.spec["body"])]
        for ai in self.ai_cars:
            entries.append((ai.name, ai.total_dist, False, ai.body_col))
        entries.sort(key=lambda e: e[1], reverse=True)
        return entries

    def update(self, dt):
        keys = pygame.key.get_pressed()
        self._update_weather(dt)

        if self.state == "COUNTDOWN":
            self.player.update(dt, keys, self.track, self.ai_cars, False, self.wetness)
            self.lights_timer -= dt
            if self.lights_timer <= 0:
                self.lights_stage += 1
                if self.lights_stage <= 5:
                    self.sfx.play_beep(go=False)
                    self.lights_timer = 0.62
                else:
                    self.sfx.play_beep(go=True)
                    self.state = "RACING"
            self.sfx.update((self.player.rpm - 3000) / 9500.0, self.player.throttle, 0.0, False, True, self.wetness)
            return

        if self.state != "RACING":
            self.sfx.update(0.0, 0.0, 0.0, False, False, 0.0)
            return

        # Atualiza ângulo da Câmera Drone 360° e Drone Passagem (Flyby)!
        if self.cam_mode == 2:
            if keys[pygame.K_j]:
                self.drone_angle = (self.drone_angle - 95.0 * dt) % 360.0
            elif keys[pygame.K_l]:
                self.drone_angle = (self.drone_angle + 95.0 * dt) % 360.0
            elif self.drone_auto and not self.drone_dragging:
                self.drone_angle = (self.drone_angle + 34.0 * dt) % 360.0
        elif self.cam_mode == 3:
            # Drone Passagem (Flyby): passa suavemente pela lateral e volta atrás do carro como filmagem de TV!
            self.drone_angle = (math.sin(self.race_time * 0.65) * 115.0) % 360.0

        # Câmera lenta curta de impacto em batidas pesadas
        if self.slowmo_timer > 0:
            self.slowmo_timer = max(0.0, self.slowmo_timer - dt)
            dt *= 0.38

        self.race_time += dt
        self.player.update(dt, keys, self.track, self.ai_cars, True, self.wetness)
        for ai in self.ai_cars:
            ai.update(dt, self.track, self.player, self.wetness)
        self._handle_collisions()

        seg = self.track.seg_at(self.player.z)
        self.sky_offset = (self.sky_offset - seg["curve_phys"] * (self.player.speed_ms / 60.0) * 140.0 * dt) % (44 * 46)

        # Fumaça escura do motor quando o carro está muito danificado (> 55% dano)
        if self.player.damage > 55.0 and random.random() < 0.38:
            self._spawn_particle(
                WIDTH // 2 + random.randint(-28, 28), HEIGHT - 96,
                random.uniform(-35, 35), random.uniform(-110, -45),
                random.randint(7, 14), (58, 62, 70), 0.55, grav=-25.0
            )

        if self.player.speed_ms > 16:
            if self.wetness > 0.25 and not self.player.off_track:
                for side in (-68, 68):
                    self._spawn_particle(
                        WIDTH // 2 + side + random.randint(-12, 12), HEIGHT - 64,
                        random.uniform(-80, 80) - self.player.steer * 60,
                        random.uniform(-140, -45),
                        random.randint(5, 12), (188, 206, 224), 0.32
                    )
            if self.player.off_track:
                for side in (-60, 60):
                    self._spawn_particle(WIDTH // 2 + side, HEIGHT - 68,
                                         random.uniform(-60, 60), random.uniform(-90, -20),
                                         random.randint(4, 9), (168, 146, 110), 0.40)
            elif self.player.slip_angle > 0.36:
                for side in (-62, 62):
                    self._spawn_particle(WIDTH // 2 + side, HEIGHT - 68,
                                         random.uniform(-45, 45), random.uniform(-70, -15),
                                         random.randint(5, 10), (222, 226, 232), 0.42)

        for pt in self.particles[:]:
            pt.life += dt
            pt.vy += pt.grav * dt
            pt.x += pt.vx * dt
            pt.y += pt.vy * dt
            if pt.y > HEIGHT - 28 and pt.grav > 0:
                pt.y = HEIGHT - 28
                pt.vy *= -0.42
                pt.vx *= 0.72
            if pt.life >= pt.max_life:
                self.particles.remove(pt)

        rpm_norm = max(0.0, min(1.0, (self.player.rpm - 3200.0) / 9600.0))
        self.sfx.update(rpm_norm, self.player.throttle, self.player.slip_angle, self.player.on_curb, True, self.wetness)

        if self.total_laps > 0 and self.player.lap > self.total_laps:
            self.player.finished = True
            self.player.finish_time = self.race_time
            self.state = "FINISHED"
            self.sfx.play_beep(go=True)

    # -------------------------------------------------------------------------
    # RENDERIZAÇÃO 3D COMPLETA DE INTERLAGOS (PROJEÇÃO EM METROS REAIS!)
    # -------------------------------------------------------------------------
    def _draw_world(self):
        p = self.player
        segs = self.track.segments
        n_segs = len(segs)
        wet = self.wetness

        # Parâmetros dinâmicos das 5 câmeras 3D (Traseira / Capô / Drone 360° / Flyby / Helicóptero)
        cam_key = CAMERA_MODES[self.cam_mode][0]
        is_drone = cam_key in ("DRONE_ORBIT", "DRONE_FLYBY")
        drone_rad = math.radians(self.drone_angle) if is_drone else 0.0

        if cam_key == "CAPO":
            cam_behind = 2.0
            cam_h = 1.45
            cam_side_off = 0.0
            horizon_bias = 0.455
        elif cam_key == "DRONE_ORBIT":
            # Drone voando ao redor do carro (altitude elevada + deslocamento lateral e de profundidade!)
            cam_behind = 8.4 + math.cos(drone_rad) * 1.4
            cam_h = 3.8 + abs(math.sin(drone_rad)) * 1.1
            cam_side_off = math.sin(drone_rad) * 5.2
            horizon_bias = 0.40
        elif cam_key == "DRONE_FLYBY":
            # Filmagem estilo drone passando rente pelas laterais do carro!
            cam_behind = 7.4 + math.cos(drone_rad) * 1.2
            cam_h = 3.0 + abs(math.sin(drone_rad)) * 0.9
            cam_side_off = math.sin(drone_rad) * 4.4
            horizon_bias = 0.42
        elif cam_key == "HELICOPTERO":
            cam_behind = 11.5
            cam_h = 6.8
            cam_side_off = 0.0
            horizon_bias = 0.34
        else:
            cam_behind = CAM_BEHIND
            cam_h = CAM_HEIGHT
            cam_side_off = p.steer * 0.35
            horizon_bias = 0.455

        cam_z = (p.z - cam_behind) % self.track.total_z
        base_idx = int(cam_z / SEG_LEN) % n_segs
        base_seg = segs[base_idx]
        seg_pct = (cam_z % SEG_LEN) / SEG_LEN

        cam_y = base_seg["y"] + (base_seg["y_next"] - base_seg["y"]) * seg_pct + cam_h
        if p.shake > 0:
            cam_y += random.uniform(-0.16, 0.16) * p.shake
        cam_x = p.x * ROAD_HALF_WIDTH + cam_side_off
        if p.shake > 0:
            cam_x += random.uniform(-0.22, 0.22) * p.shake

        # 1. Céu (Seco -> Tempestade) + Sol + Horizonte de São Paulo
        horizon_y = int(HEIGHT * horizon_bias - base_seg["slope"] * 185.0)
        horizon_y = max(170, min(HEIGHT - 220, horizon_y))
        sky_y = horizon_y - self.sky_surf.get_height() + 40
        self.screen.blit(self.sky_surf, (0, sky_y))
        if wet > 0.02:
            self.sky_storm_surf.set_alpha(int(255 * min(1.0, wet * 1.15)))
            self.screen.blit(self.sky_storm_surf, (0, sky_y))

        if wet < 0.45:
            sun_x = int((WIDTH * 0.72 + self.sky_offset * 0.25) % (WIDTH + 200)) - 100
            pygame.draw.circle(self.screen, (255, 246, 210), (sun_x, horizon_y - 120), 34)
            pygame.draw.circle(self.screen, (255, 232, 168), (sun_x, horizon_y - 120), 48, 4)

        skyline_col = lerp_col((118, 134, 158), (58, 66, 78), wet)
        span = 44 * 46
        for bx, bh, bw in self.skyline:
            sx = int((bx + self.sky_offset) % span) - 80
            if -60 < sx < WIDTH + 60:
                pygame.draw.rect(self.screen, skyline_col, (sx, horizon_y - bh, bw, bh + 18))

        grass_a = lerp_col(COL_GRASS_A, (32, 70, 36), wet)
        grass_b = lerp_col(COL_GRASS_B, (26, 60, 30), wet)
        asph_a = lerp_col(COL_ASPHALT_A, (34, 38, 46), wet)
        asph_b = lerp_col(COL_ASPHALT_B, (28, 32, 39), wet)
        rline_col = lerp_col(COL_RACING_LINE, (54, 62, 76), wet)
        gravel_col = lerp_col(COL_GRAVEL, (118, 104, 82), wet)

        pygame.draw.rect(self.screen, grass_b, (0, horizon_y, WIDTH, HEIGHT - horizon_y))

        # 2. Projeção dos segmentos 3D da pista de Interlagos (frente -> fundo com clip de relevo)
        max_y = HEIGHT
        x_acc = 0.0
        dx = -(base_seg["curve"] * seg_pct)
        projected = []

        for n in range(1, DRAW_DISTANCE):
            s_idx = (base_idx + n) % n_segs
            seg = segs[s_idx]
            loop_off = self.track.total_z if s_idx < base_idx else 0.0
            z1 = seg["z"] + loop_off
            z2 = z1 + SEG_LEN
            # Garante cobertura total até o pé da tela mesmo em aclives fortes (Subida dos Boxes!)
            if n == 1 and z1 < cam_z + 0.8:
                z1 = cam_z + 0.8

            p1 = project_meters(-x_acc, seg["y"], z1, cam_x, cam_y, cam_z, horizon_y)
            x_acc += dx
            dx += seg["curve"]
            p2 = project_meters(-x_acc, seg["y_next"], z2, cam_x, cam_y, cam_z, horizon_y)

            if not p1 or not p2:
                continue
            sx1, sy1, sw1, sc1 = p1
            sx2, sy2, sw2, sc2 = p2
            if sy2 >= max_y or sy1 <= sy2:
                continue

            alt = (s_idx // 5) % 2 == 0
            # Grama do autódromo em faixas
            pygame.draw.rect(self.screen, grass_a if alt else grass_b, (0, int(math.floor(sy2)), WIDTH, int(math.ceil(sy1 - sy2)) + 2))

            # Área de escape (brita nas curvas fortes / asfalto de escape nas demais)
            if seg["has_gravel"]:
                draw_quad(self.screen, gravel_col, sx1, sy1, sw1 * 1.65, sx2, sy2, sw2 * 1.65)
            else:
                draw_quad(self.screen, COL_RUNOFF_A if alt else COL_RUNOFF_B, sx1, sy1, sw1 * 1.38, sx2, sy2, sw2 * 1.38)

            # Zebras brasileiras clássicas de Interlagos (Verde / Branco / Amarelo / Vermelho)
            if seg["has_curb"]:
                pat = (s_idx // 2) % 4
                c_col = (COL_CURB_G, COL_CURB_W, COL_CURB_Y, COL_CURB_W)[pat] if seg["sector"] != 2 else \
                        (COL_CURB_R, COL_CURB_W, COL_CURB_G, COL_CURB_W)[pat]
                draw_quad(self.screen, c_col, sx1, sy1, sw1 * 1.14, sx2, sy2, sw2 * 1.14)

            # Asfalto da pista de Interlagos
            draw_quad(self.screen, asph_a if alt else asph_b, sx1, sy1, sw1, sx2, sy2, sw2)

            # Traçado ideal emborrachado (ou reflexo molhado na chuva)
            rl1 = sx1 + seg["ideal_x"] * sw1 * 0.78
            rl2 = sx2 + seg["ideal_x"] * sw2 * 0.78
            draw_quad(self.screen, rline_col, rl1, sy1, sw1 * 0.26, rl2, sy2, sw2 * 0.26)

            # Linhas brancas laterais FIA
            e1, e2 = max(1, sw1 * 0.032), max(1, sw2 * 0.032)
            draw_quad(self.screen, COL_CURB_W, sx1 - sw1 * 0.96, sy1, e1, sx2 - sw2 * 0.96, sy2, e2)
            draw_quad(self.screen, COL_CURB_W, sx1 + sw1 * 0.96, sy1, e1, sx2 + sw2 * 0.96, sy2, e2)

            # Linha de Largada / Chegada quadriculada
            if 8 <= s_idx <= 11:
                for sq in range(-6, 6):
                    sq_c = (245, 245, 245) if ((sq + s_idx) % 2 == 0) else (20, 22, 26)
                    bw1, bw2 = sw1 / 6.0, sw2 / 6.0
                    draw_quad(self.screen, sq_c, sx1 + (sq + 0.5) * bw1, sy1, bw1 * 0.5,
                              sx2 + (sq + 0.5) * bw2, sy2, bw2 * 0.5)

            # Faixa verde de detecção DRS
            if seg["drs"] and (s_idx % 24 == 0):
                draw_quad(self.screen, (0, 214, 158), sx1, sy1, sw1 * 0.88, sx2, sy2, sw2 * 0.88)

            # Guarda os dados do segmento para desenhar muretas contínuas, objetos e carros do fundo -> frente!
            projected.append((n, s_idx, sx1, sy1, sw1, sc1, sx2, sy2, sw2, sc2, max_y, alt))
            max_y = sy2

        # Névoa atmosférica suave sobre o horizonte (realismo espacial!)
        if wet > 0.35:
            self.screen.blit(self.fog_wet, (0, horizon_y - 44))
        else:
            self.screen.blit(self.fog_dry, (0, horizon_y - 34))

        # 3. Muretas contínuas FIA + Objetos de Interlagos + Carros reais de IA (fundo -> frente com oclusão real!)
        ai_by_seg = {}
        for ai in self.ai_cars:
            ai_idx = int((ai.z % self.track.total_z) / SEG_LEN) % n_segs
            ai_by_seg.setdefault(ai_idx, []).append(ai)

        for n_dist, s_idx, sx, sy, sw, sc, sx2, sy2, sw2, sc2, clip_y, alt in reversed(projected):
            seg = segs[s_idx]
            clip_h = max(0, min(HEIGHT, int(math.ceil(clip_y))))
            if clip_h <= 0:
                continue
            self.screen.set_clip(pygame.Rect(0, 0, WIDTH, clip_h))

            # Mureta lateral FIA / Barreira TecPro desenhada de trás para frente (100% contínua, ZERO degraus!)
            w_col = (176, 182, 192) if not seg["has_gravel"] else ((206, 38, 44) if alt else (234, 238, 244))
            wh1, wh2 = max(2, int(1.10 * sc)), max(2, int(1.10 * sc2))
            iy1, iy2 = int(math.ceil(sy)) + 1, int(math.floor(sy2))
            for side in (-1, 1):
                wx1, wx2 = int(sx + side * sw * 1.56), int(sx2 + side * sw2 * 1.56)
                pygame.draw.polygon(self.screen, w_col, [
                    (wx1, iy1), (wx1, iy1 - wh1), (wx2, iy2 - wh2), (wx2, iy2)
                ])
                pygame.draw.line(self.screen, (104, 112, 126), (wx1, iy1 - wh1), (wx2, iy2 - wh2), max(1, int(0.10 * sc)))

            # Nunca desenha prédios/árvores/placas atrás ou em cima da câmera (n_dist >= 4 -> dz >= 12 m!)
            if n_dist >= 4:
                for ptype, px_off, ptxt in seg["props"]:
                    side = -1 if px_off < 0 else (1 if px_off > 0 else 0)
                    draw_prop(self.screen, ptype, ptxt, sx + px_off * sw, sy, sc, clip_y, side=side)

            # Interpolação sub-segmento contínua para ultrapassagens 100% LISAS (zero tremulação!)
            if n_dist >= 2 and s_idx in ai_by_seg:
                # Ordena carros dentro do mesmo segmento do mais distante para o mais próximo
                ai_list = sorted(ai_by_seg[s_idx], key=lambda a: (a.z % SEG_LEN), reverse=True)
                for ai in ai_list:
                    ai_pct = (ai.z % SEG_LEN) / SEG_LEN
                    isx = sx + (sx2 - sx) * ai_pct
                    isy = sy + (sy2 - sy) * ai_pct
                    isw = sw + (sw2 - sw) * ai_pct
                    isc = sc + (sc2 - sc) * ai_pct
                    # Ignora se já passou para trás da câmera/carro do jogador
                    dz_p = (ai.z - p.z + self.track.total_z * 0.5) % self.track.total_z - self.track.total_z * 0.5
                    if dz_p < -1.5:
                        continue
                    ax = int(isx + ai.x * isw)
                    ai_wm = CAR_WIDTH_MAP.get(ai.car_key, 2.04)
                    car_w = max(14, int(ai_wm * isc * 0.94))
                    if (wet > 0.25 and ai.speed_ms > 18 or ai.spin_timer > 0) and car_w > 22:
                        sp_w = int(car_w * 1.55)
                        sp_h = int(car_w * 0.80)
                        sp_s = pygame.Surface((sp_w, sp_h), pygame.SRCALPHA)
                        aa = int(min(90, 82 if ai.spin_timer > 0 else wet * 68))
                        scol = (225, 228, 234, aa) if ai.spin_timer > 0 else (205, 220, 236, aa)
                        for ox, oy, rad in (
                            (0.28, 0.72, 0.24), (0.72, 0.72, 0.24),
                            (0.36, 0.50, 0.26), (0.64, 0.50, 0.26),
                            (0.50, 0.34, 0.28),
                        ):
                            pygame.draw.circle(sp_s, scol, (int(sp_w * ox), int(sp_h * oy)), max(3, int(sp_w * rad)))
                        self.screen.blit(sp_s, (ax - sp_w // 2, int(isy) - sp_h))
                    draw_car_sprite(
                        self.screen, self.bank, ai.car_key, ax, int(isy), car_w,
                        steer=0.0, braking=ai.braking, drs_open=(seg["drs"] and wet < 0.35),
                        rain_light=(wet > 0.20), view_yaw_deg=ai.spin_angle, roll_deg=0.0
                    )

        self.screen.set_clip(None)

        # 4. Partículas (destroços de carbono, faíscas, spray d'água, fumaça de motor/pneu)
        for pt in self.particles:
            alpha = max(0.0, 1.0 - pt.life / pt.max_life)
            if pt.kind == "spark":
                pygame.draw.line(self.screen, pt.col, (int(pt.x), int(pt.y)),
                                 (int(pt.x - pt.vx * 0.028), int(pt.y - pt.vy * 0.028)), max(1, int(pt.r)))
            elif pt.kind == "debris":
                sz = max(3, int(pt.r * (0.4 + 0.6 * alpha)))
                pygame.draw.rect(self.screen, pt.col, (int(pt.x - sz // 2), int(pt.y - sz // 2), sz, max(2, sz // 2)))
            else:
                rad = max(2, int(pt.r * (0.5 + 0.8 * (1.0 - alpha))))
                pygame.draw.circle(self.screen, pt.col, (int(pt.x), int(pt.y)), rad)

        # 5. Carro 3D Real do Jogador — EXATA MESMA ESCALA (0.94) DOS RIVAIS + ângulo 360° do Drone!
        if cam_key != "CAPO":
            p_scale = FOCAL / max(3.5, cam_behind)
            p_wm = p.spec.get("width_m", 2.04)
            car_w = int(p_wm * p_scale * 0.94)
            vib = int(math.sin(self.race_time * 36) * (3.2 if p.on_curb else 1.1) * min(1.0, p.speed_ms / 40.0))
            if is_drone:
                # No modo Drone, o carro aparece centralizado na pista filmado de cima/lado enquanto o drone orbita!
                px = int(WIDTH * 0.5 - cam_side_off * p_scale * 0.42)
                py = int(horizon_y + (cam_h / cam_behind) * FOCAL) + vib
                py = max(HEIGHT - 220, min(HEIGHT - 44, py))
                view_yaw = (self.drone_angle + p.spin_angle) % 360.0
            elif cam_key == "HELICOPTERO":
                px = WIDTH // 2 + int(p.steer * 14)
                py = HEIGHT - 108 + vib
                view_yaw = p.spin_angle % 360.0
            else:
                px = WIDTH // 2 + int(p.steer * 18)
                py = HEIGHT - 36 + vib
                view_yaw = p.spin_angle % 360.0

            draw_car_sprite(
                self.screen, self.bank, p.spec["key"], px, py, car_w,
                steer=p.steer, braking=(p.brake > 0.15), ers_active=p.ers_active,
                backfire=(p.backfire > 0), rain_light=(wet > 0.20), drs_open=p.drs_open,
                view_yaw_deg=view_yaw, roll_deg=p.spin_angle
            )
        else:
            pygame.draw.polygon(self.screen, p.spec["body"], [
                (WIDTH // 2 - 260, HEIGHT), (WIDTH // 2 + 260, HEIGHT),
                (WIDTH // 2 + 160, HEIGHT - 92), (WIDTH // 2 - 160, HEIGHT - 92)
            ])

        # Flash vermelho de impacto nas batidas reais!
        if p.crash_flash > 0.02:
            cf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            cf.fill((220, 24, 32, int(p.crash_flash * 105)))
            self.screen.blit(cf, (0, 0))

        # 6. Camada de Chuva 2.5D + Relâmpago
        if wet > 0.08:
            count = int(len(self.raindrops) * min(1.0, wet * 1.1))
            slant_x = -p.steer * 10.0 - 4.0
            r_col = (196, 216, 236) if wet > 0.5 else (212, 226, 242)
            for idx in range(count):
                rx, ry, _, rlen = self.raindrops[idx]
                pygame.draw.line(self.screen, r_col, (int(rx), int(ry)), (int(rx + slant_x), int(ry + rlen)), 1)
            if wet > 0.45:
                mist = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                mist.fill((110, 130, 152, int((wet - 0.45) * 42)))
                self.screen.blit(mist, (0, 0))
            if self.lightning_alpha > 1.0:
                fl = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                fl.fill((228, 240, 255, int(self.lightning_alpha)))
                self.screen.blit(fl, (0, 0))

    # -------------------------------------------------------------------------
    # MINIMAPA OFICIAL DE INTERLAGOS
    # -------------------------------------------------------------------------
    def _draw_minimap(self):
        box = pygame.Rect(WIDTH - 228, 16, 212, 198)
        panel = pygame.Surface((box.w, box.h), pygame.SRCALPHA)
        pygame.draw.rect(panel, (12, 16, 28, 208), panel.get_rect(), border_radius=14)
        pygame.draw.rect(panel, (255, 255, 255, 42), panel.get_rect(), 1, border_radius=14)
        self.screen.blit(panel, box.topleft)
        self.screen.blit(self.f_xs.render("INTERLAGOS • 4.309 KM", True, (0, 224, 255)), (box.x + 14, box.y + 8))

        pad_x, pad_y = box.x + 18, box.y + 28
        mw, mh = box.w - 36, box.h - 42
        pts = [(int(pad_x + mx * mw), int(pad_y + my * mh)) for mx, my in self.track.map_points]
        pygame.draw.lines(self.screen, (20, 24, 34), True, pts, 9)

        n_mp = len(pts)
        sec_cols = ((245, 204, 42), (48, 178, 255), (46, 224, 128))
        for i in range(n_mp):
            sec = self.track.segments[(i * 4) % len(self.track.segments)]["sector"]
            pygame.draw.line(self.screen, sec_cols[sec - 1], pts[i], pts[(i + 1) % n_mp], 4)

        pygame.draw.circle(self.screen, (255, 255, 255), pts[2], 5)
        for ai in self.ai_cars:
            idx = int(((ai.z % self.track.total_z) / self.track.total_z) * n_mp) % n_mp
            pygame.draw.circle(self.screen, ai.body_col, pts[idx], 4)

        p_idx = int(((self.player.z % self.track.total_z) / self.track.total_z) * n_mp) % n_mp
        pygame.draw.circle(self.screen, (255, 255, 255), pts[p_idx], 7)
        pygame.draw.circle(self.screen, (255, 46, 86), pts[p_idx], 5)

    # -------------------------------------------------------------------------
    # HUD DE TELEMETRIA MOTORSPORT
    # -------------------------------------------------------------------------
    def _draw_hud(self):
        p = self.player
        seg = self.track.seg_at(p.z)
        standings = self._get_standings()
        pos = next(i + 1 for i, e in enumerate(standings) if e[2])

        tower = pygame.Surface((262, 198), pygame.SRCALPHA)
        pygame.draw.rect(tower, (12, 16, 28, 208), tower.get_rect(), border_radius=14)
        pygame.draw.rect(tower, (255, 255, 255, 42), tower.get_rect(), 1, border_radius=14)
        self.screen.blit(tower, (16, 16))

        pos_txt = self.f_lg.render(f"P{pos}", True, (255, 212, 59))
        self.screen.blit(pos_txt, (30, 22))
        self.screen.blit(self.f_sm.render(f"/{len(standings)}", True, (185, 195, 210)), (30 + pos_txt.get_width() + 2, 37))
        lap_str = f"VOLTA {min(p.lap, self.total_laps)}/{self.total_laps}" if self.total_laps > 0 else f"VOLTA {p.lap} (LIVRE)"
        self.screen.blit(self.f_sm.render(lap_str, True, (0, 226, 255)), (130, 32))

        def fmt_t(t):
            if t is None:
                return "--:--.---"
            return f"{int(t // 60)}:{t % 60:06.3f}"

        self.screen.blit(self.f_mono.render(f"ATUAL : {fmt_t(p.lap_time)}", True, (242, 246, 252)), (30, 74))
        self.screen.blit(self.f_mono.render(f"MELHOR: {fmt_t(p.best_lap)}", True, (186, 118, 255)), (30, 96))

        for idx in range(3):
            sx = 30 + idx * 78
            st = p.sector_times[idx]
            col = (46, 224, 128) if st is not None else ((245, 204, 42) if p.cur_sector == idx + 1 else (110, 120, 138))
            pygame.draw.rect(self.screen, col, (sx, 124, 68, 6), border_radius=3)
            self.screen.blit(self.f_xs.render(f"S{idx+1} {st:.1f}" if st is not None else f"S{idx+1}", True, (215, 222, 232)), (sx, 134))

        top3 = "  ".join(f"{i+1}.{e[0][:5]}" for i, e in enumerate(standings[:3]))
        self.screen.blit(self.f_xs.render(top3, True, (190, 202, 218)), (30, 162))
        if p.track_warnings > 0:
            self.screen.blit(self.f_xs.render(f"LIMITES DE PISTA: {p.track_warnings}", True, (255, 110, 90)), (30, 184))

        # Banner com nome da curva atual
        corner_txt = self.f_sm.render(seg["name"], True, (255, 255, 255))
        bw = max(290, corner_txt.get_width() + 44)
        bx = (WIDTH - bw) // 2
        pill = pygame.Surface((bw, 36), pygame.SRCALPHA)
        pygame.draw.rect(pill, (12, 16, 28, 205), pill.get_rect(), border_radius=18)
        pygame.draw.rect(pill, (0, 232, 185, 200) if (seg["drs"] and self.wetness < 0.35) else (255, 255, 255, 55), pill.get_rect(), 2, border_radius=18)
        self.screen.blit(pill, (bx, 16))
        self.screen.blit(corner_txt, (WIDTH // 2 - corner_txt.get_width() // 2, 23))

        if p.crash_msg_t > 0:
            ct = self.f_sm.render(p.crash_msg, True, (255, 86, 86))
            self.screen.blit(ct, (WIDTH // 2 - ct.get_width() // 2, 58))
        elif self.wetness > 0.35:
            wt = self.f_xs.render(f"CHUVA EM INTERLAGOS ({int(self.wetness*100)}%) • PNEU WET • DRS OFF (T: Clima)", True, (122, 210, 255))
            self.screen.blit(wt, (WIDTH // 2 - wt.get_width() // 2, 58))
        elif p.slipstream > 0.25:
            stxt = self.f_xs.render("▲ VÁCUO ATIVO (+VELOCIDADE)", True, (0, 235, 255))
            self.screen.blit(stxt, (WIDTH // 2 - stxt.get_width() // 2, 58))
        elif seg["drs"] and not p.drs_open:
            dtxt = self.f_xs.render(">> ZONA DRS — SEGURE ESPAÇO / SHIFT <<", True, (46, 238, 154))
            self.screen.blit(dtxt, (WIDTH // 2 - dtxt.get_width() // 2, 58))

        self._draw_minimap()

        # Badge da Câmera 3D ativa (logo abaixo do minimapa!)
        cam_label = CAMERA_MODES[self.cam_mode][1]
        if self.cam_mode == 2:
            cam_label = f"DRONE 360° ({int(self.drone_angle)}°) • J/L ou Mouse"
        cam_s = self.f_xs.render(cam_label, True, (0, 228, 255))
        cb = pygame.Surface((212, 26), pygame.SRCALPHA)
        pygame.draw.rect(cb, (12, 16, 28, 195), cb.get_rect(), border_radius=8)
        pygame.draw.rect(cb, (0, 224, 255, 95), cb.get_rect(), 1, border_radius=8)
        self.screen.blit(cb, (WIDTH - 228, 220))
        self.screen.blit(cam_s, (WIDTH - 228 + (212 - cam_s.get_width()) // 2, 224))

        # Painel Digital (Inferior Direito)
        dash = pygame.Surface((324, 162), pygame.SRCALPHA)
        pygame.draw.rect(dash, (12, 16, 28, 215), dash.get_rect(), border_radius=16)
        pygame.draw.rect(dash, (255, 255, 255, 46), dash.get_rect(), 1, border_radius=16)
        dx, dy = WIDTH - 340, HEIGHT - 176
        self.screen.blit(dash, (dx, dy))

        rpm_frac = max(0.0, min(1.0, (p.rpm - 3500) / 9200.0))
        for k in range(15):
            lit = rpm_frac >= (k + 1) / 15.5
            col = ((40, 224, 96) if k < 6 else ((245, 58, 58) if k < 11 else (62, 168, 255))) if lit else (38, 44, 58)
            pygame.draw.circle(self.screen, col, (dx + 22 + k * 19, dy + 17), 5)

        self.screen.blit(self.f_xl.render(str(p.gear), True, (255, 212, 59)), (dx + 24, dy + 28))
        self.screen.blit(self.f_xs.render("MANUAL (Q/E)" if p.manual_gear else "AUTO (M)", True, (150, 166, 188)), (dx + 18, dy + 82))
        self.screen.blit(self.f_xl.render(f"{int(p.kmh):3d}", True, (248, 250, 255)), (dx + 104, dy + 28))
        self.screen.blit(self.f_xs.render(f"KM/H   {int(p.rpm):5d} RPM", True, (170, 182, 200)), (dx + 106, dy + 82))

        for bx_off, val, col in ((282, p.throttle, (46, 228, 120)), (300, p.brake, (245, 58, 68))):
            pygame.draw.rect(self.screen, (36, 42, 56), (dx + bx_off, dy + 30, 12, 68), border_radius=4)
            fh = int(68 * val)
            if fh > 0:
                pygame.draw.rect(self.screen, col, (dx + bx_off, dy + 98 - fh, 12, fh), border_radius=4)

        # Barra de Integridade do Chassi (Danos de batida!)
        hp = max(0, int(100 - p.damage))
        hp_col = (46, 224, 128) if hp > 65 else ((245, 196, 36) if hp > 35 else (245, 58, 68))
        pygame.draw.rect(self.screen, (36, 42, 56), (dx + 18, dy + 106, 148, 8), border_radius=4)
        pygame.draw.rect(self.screen, hp_col, (dx + 18, dy + 106, int(148 * hp / 100.0), 8), border_radius=4)
        self.screen.blit(self.f_xs.render(f"CHASSI {hp}%", True, hp_col), (dx + 174, dy + 101))

        pygame.draw.rect(self.screen, (36, 42, 56), (dx + 18, dy + 124, 148, 10), border_radius=5)
        pygame.draw.rect(self.screen, (0, 232, 255) if p.ers_active else (245, 202, 34), (dx + 18, dy + 124, int(148 * p.ers / 100.0), 10), border_radius=5)
        self.screen.blit(self.f_xs.render(f"ERS {int(p.ers)}%", True, (220, 230, 240)), (dx + 18, dy + 139))

        drs_off = self.wetness >= 0.35
        drs_col = (128, 42, 48) if drs_off else ((0, 236, 168) if p.drs_open else ((245, 204, 42) if seg["drs"] else (62, 70, 86)))
        pygame.draw.rect(self.screen, drs_col, (dx + 178, dy + 124, 54, 22), border_radius=6)
        self.screen.blit(self.f_xs.render("WET" if drs_off else "DRS", True, (255, 225, 225) if drs_off else ((12, 16, 26) if (p.drs_open or seg["drs"]) else (170, 178, 190))), (dx + 190, dy + 127))

        t_col = (46, 224, 128) if 70 <= p.tire_temp <= 107 else ((255, 90, 68) if p.tire_temp > 107 else (92, 184, 255))
        self.screen.blit(self.f_xs.render(f"PNEU {int(p.tire_temp)}°C", True, t_col), (dx + 242, dy + 128))

        if self.state == "COUNTDOWN":
            g_rect = pygame.Rect(WIDTH // 2 - 175, 92, 350, 76)
            pygame.draw.rect(self.screen, (18, 20, 26), g_rect, border_radius=14)
            pygame.draw.rect(self.screen, (90, 96, 110), g_rect, 2, border_radius=14)
            for k in range(5):
                pygame.draw.circle(self.screen, (255, 32, 32) if k < self.lights_stage else (56, 24, 24), (g_rect.x + 42 + k * 66, g_rect.y + 38), 22)

        hint = self.f_xs.render("W/S Acelerar/Frear • A/D Virar • C ou 1-5 Câmera/Drone 360° • F11 Tela Cheia • T Clima • M Câmbio • P Pausa", True, (225, 232, 242))
        bg_h = pygame.Surface((hint.get_width() + 18, 26), pygame.SRCALPHA)
        pygame.draw.rect(bg_h, (12, 16, 28, 165), bg_h.get_rect(), border_radius=8)
        self.screen.blit(bg_h, (16, HEIGHT - 38))
        self.screen.blit(hint, (25, HEIGHT - 34))

    # -------------------------------------------------------------------------
    # MENU INICIAL (COM SHOWROOM REAL DOS SEUS 8 CARROS 3D!)
    # -------------------------------------------------------------------------
    def _draw_menu(self):
        self._draw_world()
        dim = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        dim.fill((10, 14, 26, 165))
        self.screen.blit(dim, (0, 0))

        title = self.f_xl.render("INTERLAGOS GP", True, (255, 255, 255))
        sub = self.f_md.render("AUTÓDROMO JOSÉ CARLOS PACE • 4.309 KM • 15 CURVAS", True, (0, 226, 255))
        self.screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 36))
        self.screen.blit(sub, (WIDTH // 2 - sub.get_width() // 2, 94))

        card = pygame.Rect(WIDTH // 2 - 440, 142, 880, 396)
        pygame.draw.rect(self.screen, (16, 22, 38), card, border_radius=20)
        pygame.draw.rect(self.screen, (0, 224, 255), card, 2, border_radius=20)

        car = PLAYER_CARS[self.selected_car_idx]
        self.screen.blit(self.f_lg.render(car["name"], True, (255, 212, 59)), (card.x + 36, card.y + 24))
        self.screen.blit(self.f_sm.render(car["desc"], True, (200, 214, 232)), (card.x + 36, card.y + 66))

        # Renderiza o sprite 3D ISO REAL extraído da imagem do usuário!
        iso_spr = self.bank.get_iso(car["key"], 340, 200)
        if iso_spr:
            bob = int(math.sin(pygame.time.get_ticks() * 0.003) * 4)
            cx = card.x + 215
            cy = card.y + 195 + bob
            pygame.draw.ellipse(self.screen, (8, 12, 22), (cx - 140, card.y + 240, 280, 38))
            self.screen.blit(iso_spr, (cx - iso_spr.get_width() // 2, cy - iso_spr.get_height() // 2))

        stats = [
            ("VELOCIDADE MÁX.", (car["top_kmh"] - 260) / 100.0, f"{car['top_kmh']} KM/H"),
            ("ACELERAÇÃO",      (car["accel"] - 0.90) / 0.30,   f"{int(car['accel']*100)}"),
            ("ADERÊNCIA",       (car["grip"] - 0.95) / 0.35,    f"{int(car['grip']*100)}"),
            ("FRENAGEM",        (car["brake"] - 0.95) / 0.28,   f"{int(car['brake']*100)}"),
        ]
        for idx, (sname, val, val_str) in enumerate(stats):
            sy = card.y + 54 + idx * 56
            self.screen.blit(self.f_sm.render(sname, True, (220, 228, 240)), (card.x + 445, sy))
            self.screen.blit(self.f_sm.render(val_str, True, (0, 226, 255)), (card.x + 755, sy))
            pygame.draw.rect(self.screen, (36, 44, 62), (card.x + 445, sy + 24, 390, 12), border_radius=6)
            pygame.draw.rect(self.screen, (46, 224, 138), (card.x + 445, sy + 24, int(390 * max(0.1, min(1.0, val))), 12), border_radius=6)

        lap_txt = f"{self.total_laps} VOLTAS" if self.total_laps > 0 else "TREINO LIVRE"
        w_names = {"CHUVA": "CHUVA FORTE", "DINAMICO": "DINÂMICO (SP)", "SECO": "SOL / SECO"}
        self.screen.blit(self.f_md.render(f"< A/D: CARRO ({self.selected_car_idx+1}/{len(PLAYER_CARS)}) >", True, (255, 255, 255)), (card.x + 36, card.y + 332))
        self.screen.blit(self.f_md.render(f"L: {lap_txt}", True, (255, 212, 59)), (card.x + 380, card.y + 332))
        self.screen.blit(self.f_md.render(f"T: {w_names[self.weather_mode]}", True, (96, 208, 255)), (card.x + 590, card.y + 332))

        go_btn = pygame.Rect(WIDTH // 2 - 270, 566, 540, 62)
        pygame.draw.rect(self.screen, (22, 168, 84), go_btn, border_radius=16)
        pygame.draw.rect(self.screen, (255, 255, 255), go_btn, 2, border_radius=16)
        gt = self.f_lg.render("ENTER / ESPAÇO - LARGAR!", True, (255, 255, 255))
        self.screen.blit(gt, (go_btn.centerx - gt.get_width() // 2, go_btn.centery - gt.get_height() // 2))

        info = self.f_sm.render("W/Cima Acelerar • S/Baixo Frear • A/D Virar • ESPAÇO DRS+ERS • F11/F Tela Cheia • T Clima • M Câmbio", True, (190, 205, 225))
        self.screen.blit(info, (WIDTH // 2 - info.get_width() // 2, 650))

    def _draw_pause_or_finish(self):
        dim = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        dim.fill((8, 12, 24, 190))
        self.screen.blit(dim, (0, 0))
        box = pygame.Rect(WIDTH // 2 - 280, HEIGHT // 2 - 200, 560, 400)
        pygame.draw.rect(self.screen, (18, 24, 42), box, border_radius=20)
        pygame.draw.rect(self.screen, (255, 212, 59), box, 2, border_radius=20)

        if self.state == "PAUSED":
            t = self.f_xl.render("PAUSADO", True, (255, 255, 255))
            self.screen.blit(t, (box.centerx - t.get_width() // 2, box.y + 36))
            for i, ln in enumerate([
                "ESC / P — Continuar Corrida",
                "R — Reiniciar / Reparar Carro nos Boxes",
                "F11 / F — Alternar Tela Cheia / Janela",
                "T — Trocar Clima (Chuva / Dinâmico / Seco)",
                "BACKSPACE — Voltar ao Menu / Trocar Carro"
            ]):
                lt = self.f_md.render(ln, True, (215, 225, 238))
                self.screen.blit(lt, (box.centerx - lt.get_width() // 2, box.y + 130 + i * 42))
        else:
            standings = self._get_standings()
            pos = next(i + 1 for i, e in enumerate(standings) if e[2])
            t = self.f_xl.render(f"FIM DE PROVA — P{pos}!", True, (255, 212, 59) if pos <= 3 else (255, 110, 110))
            self.screen.blit(t, (box.centerx - t.get_width() // 2, box.y + 28))
            sub = self.f_md.render("PÓDIO OFICIAL — GP DE INTERLAGOS", True, (0, 226, 255))
            self.screen.blit(sub, (box.centerx - sub.get_width() // 2, box.y + 92))
            for i, e in enumerate(standings[:5]):
                ln = self.f_md.render(f"{i+1}º   {e[0]}", True, (255, 212, 59) if e[2] else (225, 232, 242))
                self.screen.blit(ln, (box.x + 120, box.y + 140 + i * 34))
            best = f"{int(self.player.best_lap//60)}:{self.player.best_lap%60:06.3f}" if self.player.best_lap else "--"
            self.screen.blit(self.f_sm.render(f"Melhor Volta: {best}  |  ENTER: Nova Corrida  |  ESC: Menu", True, (180, 198, 220)), (box.x + 48, box.y + 342))

    def run(self):
        running = True
        while running:
            dt = min(0.05, self.clock.tick(FPS) / 1000.0)
            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    running = False
                elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and self.cam_mode == 2:
                    self.drone_dragging = True
                    self.drone_last_mx = ev.pos[0]
                elif ev.type == pygame.MOUSEBUTTONUP and ev.button == 1:
                    self.drone_dragging = False
                elif ev.type == pygame.MOUSEMOTION and self.drone_dragging and self.cam_mode == 2:
                    mdx = ev.pos[0] - self.drone_last_mx
                    self.drone_last_mx = ev.pos[0]
                    self.drone_angle = (self.drone_angle + mdx * 0.55) % 360.0
                elif ev.type == pygame.KEYDOWN:
                    if ev.key == pygame.K_n:
                        self.sfx.toggle_mute()
                    elif ev.key in (pygame.K_F11, pygame.K_f):
                        self.toggle_fullscreen()
                    elif ev.key == pygame.K_c:
                        self.cam_mode = (self.cam_mode + 1) % len(CAMERA_MODES)
                    elif ev.key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5):
                        self.cam_mode = ev.key - pygame.K_1
                    elif ev.key == pygame.K_k:
                        self.drone_auto = not self.drone_auto
                    elif ev.key == pygame.K_t:
                        self.cycle_weather()
                    elif ev.key == pygame.K_m and self.player:
                        self.player.manual_gear = not self.player.manual_gear

                    if self.state == "MENU":
                        if ev.key in (pygame.K_LEFT, pygame.K_a):
                            self.selected_car_idx = (self.selected_car_idx - 1) % len(PLAYER_CARS)
                            self._setup_race()
                        elif ev.key in (pygame.K_RIGHT, pygame.K_d):
                            self.selected_car_idx = (self.selected_car_idx + 1) % len(PLAYER_CARS)
                            self._setup_race()
                        elif ev.key == pygame.K_l:
                            self.total_laps = {3: 5, 5: 0, 0: 3}[self.total_laps]
                        elif ev.key in (pygame.K_RETURN, pygame.K_SPACE):
                            self.start_race()
                        elif ev.key == pygame.K_ESCAPE:
                            running = False

                    elif self.state in ("RACING", "COUNTDOWN"):
                        if ev.key in (pygame.K_ESCAPE, pygame.K_p):
                            self.state = "PAUSED"
                        elif ev.key == pygame.K_e and self.player.manual_gear:
                            self.player.shift_up()
                        elif ev.key == pygame.K_q and self.player.manual_gear:
                            self.player.shift_down()

                    elif self.state == "PAUSED":
                        if ev.key in (pygame.K_ESCAPE, pygame.K_p):
                            self.state = "RACING"
                        elif ev.key == pygame.K_r:
                            self.start_race()
                        elif ev.key == pygame.K_BACKSPACE:
                            self.state = "MENU"
                            self._setup_race()

                    elif self.state == "FINISHED":
                        if ev.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_r):
                            self.start_race()
                        elif ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                            self.state = "MENU"
                            self._setup_race()

            self.update(dt)

            if self.state == "MENU":
                self._draw_menu()
            else:
                self._draw_world()
                self._draw_hud()
                if self.state in ("PAUSED", "FINISHED"):
                    self._draw_pause_or_finish()

            pygame.display.flip()

        pygame.quit()


if __name__ == "__main__":
    InterlagosGame().run()
