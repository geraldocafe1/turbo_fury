# -*- coding: utf-8 -*-
"""
INTERLAGOS GP 3D REAL — Simulador Desktop em Python (Panda3D OpenGL + NumPy + Pillow + Pygame Audio)
Circuito oficial de Interlagos (4.309 km) em 3D real acelerado por GPU (60+ FPS, zero tremulação).

Controles:
  W / S ou ↑ / ↓      : Acelerar / Frear
  A / D ou ← / →      : Direção (e escolher carro no Menu 3D)
  ESPAÇO / SHIFT      : Ativar DRS (pista seca) + ERS Boost
  1..5 ou C           : Câmeras 3D (1 Traseira | 2 Capô | 3 Drone 360° | 4 Flyby TV | 5 Helicóptero)
  Mouse / J / L / K   : Girar Drone 360°, Scroll para Zoom, K Auto-órbita
  T                   : Alternar Clima (Chuva Forte / Dinâmico SP / Sol Seco)
  M / Q / E           : Câmbio Auto/Manual e Trocar Marchas (7 marchas)
  F11 ou F            : Tela Cheia (Fullscreen)
  N                   : Som On/Off
  P ou ESC            : Pausar / Voltar ao Menu
"""

import math
import os
import random
import sys
from typing import Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from panda3d.core import (
    AmbientLight,
    CardMaker,
    ClockObject,
    ColorBlendAttrib,
    DirectionalLight,
    Fog,
    Geom,
    GeomLines,
    GeomNode,
    GeomTriangles,
    GeomVertexData,
    GeomVertexFormat,
    GeomVertexRewriter,
    GeomVertexWriter,
    LColor,
    LMatrix4f,
    LVector3f,
    Material,
    NodePath,
    PNMImage,
    SamplerState,
    Texture,
    TransparencyAttrib,
    Vec3,
    Vec4,
    WindowProperties,
    loadPrcFileData,
)
from direct.showbase.ShowBase import ShowBase

try:
    import pygame
    HAS_PYGAME = True
except Exception:
    HAS_PYGAME = False


# ==============================================================================
# 1. CONFIGURAÇÕES & DADOS DO CIRCUITO DE INTERLAGOS + 8 CARROS 3D
# ==============================================================================
TRACK_LENGTH_M = 4309.0
ROAD_HALF_W = 8.0

CAR_SPECS = [
    {"id": 0, "key": "hyper_one", "name": "AMG Hyper One",   "desc": "Hipercarro F1 Vermelho",   "rgb": (146, 20, 34),  "top": 342, "accel": 1.07, "grip": 1.12, "brake": 1.14},
    {"id": 1, "key": "nebula",    "name": "Nebula V12",      "desc": "V12 Galáxia Roxo/Pink",    "rgb": (132, 30, 214), "top": 348, "accel": 1.06, "grip": 1.06, "brake": 1.08},
    {"id": 2, "key": "senna",     "name": "Senna GTR Zebra", "desc": "Track-Day Aero Carbono",   "rgb": (172, 180, 194),"top": 338, "accel": 1.08, "grip": 1.18, "brake": 1.18},
    {"id": 3, "key": "divo",      "name": "Divo Violet",     "desc": "W16 Prata & Roxo",         "rgb": (196, 204, 216),"top": 356, "accel": 1.04, "grip": 1.05, "brake": 1.06},
    {"id": 4, "key": "nevera",    "name": "Nevera Neon EV",  "desc": "Elétrico 1900cv Torque",   "rgb": (24, 28, 36),   "top": 344, "accel": 1.18, "grip": 1.08, "brake": 1.10},
    {"id": 5, "key": "wrx",       "name": "Rally WRX STI",   "desc": "Tração Integral AWD",      "rgb": (20, 108, 224), "top": 298, "accel": 1.00, "grip": 1.16, "brake": 1.08},
    {"id": 6, "key": "roadster",  "name": "Roadster GT",     "desc": "Conversível Esportivo",    "rgb": (152, 22, 40),  "top": 318, "accel": 1.02, "grip": 1.09, "brake": 1.09},
    {"id": 7, "key": "defender",  "name": "Defender 4x4",    "desc": "Off-Road 4x4 Azul",        "rgb": (24, 120, 222), "top": 258, "accel": 0.90, "grip": 1.05, "brake": 0.98},
]

AI_ROSTER = [
    {"name": "SENNA",     "car_id": 2, "skill": 0.99, "dot": (255, 212, 59)},
    {"name": "VERSTAPPEN","car_id": 0, "skill": 0.97, "dot": (255, 72, 92)},
    {"name": "HAMILTON",  "car_id": 3, "skill": 0.96, "dot": (192, 132, 252)},
    {"name": "LECLERC",   "car_id": 1, "skill": 0.94, "dot": (244, 114, 182)},
    {"name": "NORRIS",    "car_id": 4, "skill": 0.93, "dot": (56, 189, 248)},
    {"name": "PIASTRI",   "car_id": 0, "skill": 0.91, "dot": (251, 146, 60)},
    {"name": "ALONSO",    "car_id": 2, "skill": 0.90, "dot": (52, 211, 153)},
    {"name": "RUSSELL",   "car_id": 3, "skill": 0.88, "dot": (148, 163, 184)},
    {"name": "SAINZ",     "car_id": 6, "skill": 0.87, "dot": (248, 113, 113)},
    {"name": "COLIN",     "car_id": 5, "skill": 0.85, "dot": (96, 165, 250)},
]

CORNER_ZONES = [
    (0.00, 0.08, "RETA DOS BOXES • DRS", True, 1),
    (0.08, 0.16, "CURVAS 1–2 • S DO SENNA", False, 1),
    (0.16, 0.25, "CURVA 3 • CURVA DO SOL", False, 1),
    (0.25, 0.37, "RETA OPOSTA • ZONA DRS", True, 2),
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

CAM_MODES = [
    ("CHASE",     "1: TRASEIRA (3D)"),
    ("HOOD",      "2: CAPÔ (ONBOARD)"),
    ("DRONE_360", "3: DRONE 360° (MOUSE / J-L / SCROLL)"),
    ("DRONE_FLY", "4: DRONE FLYBY (TV)"),
    ("HELI",      "5: HELICÓPTERO"),
]


# ==============================================================================
# 2. UTILITÁRIOS DE TEXTURA (PILLOW -> PANDA3D) E FONTES
# ==============================================================================
def _pil_to_bgra_bytes(img: Image.Image) -> bytes:
    rgba = img.convert("RGBA").transpose(Image.FLIP_TOP_BOTTOM)
    r, g, b, a = rgba.split()
    return Image.merge("RGBA", (b, g, r, a)).tobytes()


def pil_to_texture(img: Image.Image, name: str = "tex", repeat: bool = False, nearest: bool = False) -> Texture:
    w, h = img.size
    tex = Texture(name)
    tex.setup2dTexture(w, h, Texture.T_unsigned_byte, Texture.F_rgba8)
    # Panda3D OpenGL espera origem inferior-esquerda e ordem BGRA
    tex.setRamImage(_pil_to_bgra_bytes(img))
    if repeat:
        tex.setWrapU(Texture.WM_repeat)
        tex.setWrapV(Texture.WM_repeat)
    else:
        tex.setWrapU(Texture.WM_clamp)
        tex.setWrapV(Texture.WM_clamp)
    if nearest:
        tex.setMagfilter(SamplerState.FT_nearest)
        tex.setMinfilter(SamplerState.FT_nearest)
    else:
        tex.setMagfilter(SamplerState.FT_linear)
        tex.setMinfilter(SamplerState.FT_linear_mipmap_linear if repeat else SamplerState.FT_linear)
        tex.setAnisotropicDegree(8 if repeat else 1)
    return tex


def update_texture_from_pil(tex: Texture, img: Image.Image) -> None:
    tex.setRamImage(_pil_to_bgra_bytes(img))


def load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    candidates = [
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/consolab.ttf" if bold else "C:/Windows/Fonts/consola.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    return ImageFont.load_default()


def make_asphalt_texture() -> Texture:
    img = Image.new("RGBA", (512, 512), (48, 52, 60, 255))
    draw = ImageDraw.Draw(img)
    # Faixa emborrachada central realista (escurecimento suave preservando alpha=255!)
    for dx in range(-105, 106):
        k = (1.0 - abs(dx) / 106.0) ** 1.4
        c_r = int(48 - 17 * k)
        c_g = int(52 - 18 * k)
        c_b = int(60 - 20 * k)
        x = 256 + dx
        draw.line([(x, 0), (x, 511)], fill=(c_r, c_g, c_b, 255))
    # Granulação realista do asfalto de Interlagos
    rng = random.Random(42)
    for _ in range(4200):
        x = rng.randint(36, 475)
        y = rng.randint(0, 511)
        d_c = 10 if rng.random() > 0.5 else -10
        base = 38 if abs(x - 256) < 70 else 48
        c = max(20, min(72, base + d_c))
        draw.rectangle((x, y, x + 2, y + 3), fill=(c, c + 2, c + 5, 255))
    # Zebras brasileiras oficiais de Interlagos (Verde / Branco / Amarelo / Branco)
    cw = 34
    sh = 64
    cols = [(22, 162, 74, 255), (245, 247, 250, 255), (248, 206, 26, 255), (245, 247, 250, 255)]
    for y in range(0, 512, sh):
        col = cols[(y // sh) % 4]
        draw.rectangle((0, y, cw, y + sh - 1), fill=col)
        draw.rectangle((512 - cw, y, 511, y + sh - 1), fill=col)
    # Linhas brancas FIA
    draw.rectangle((cw + 4, 0, cw + 11, 511), fill=(248, 250, 252, 255))
    draw.rectangle((512 - cw - 12, 0, 512 - cw - 5, 511), fill=(248, 250, 252, 255))
    tex = pil_to_texture(img, "asphalt_interlagos", repeat=True)
    tex.setWrapU(Texture.WM_clamp)
    tex.setWrapV(Texture.WM_repeat)
    return tex


def make_puff_texture() -> Texture:
    s = 64
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    px = img.load()
    for y in range(s):
        ny = (y / (s - 1)) * 2.0 - 1.0
        for x in range(s):
            nx = (x / (s - 1)) * 2.0 - 1.0
            d = math.hypot(nx, ny)
            if d < 1.0:
                a = int(225 * ((1.0 - d) ** 1.7))
                px[x, y] = (255, 255, 255, a)
    return pil_to_texture(img, "particle_puff", repeat=False)


def make_board_texture(label: str) -> Texture:
    img = Image.new("RGBA", (128, 96), (248, 250, 252, 255))
    draw = ImageDraw.Draw(img)
    draw.rectangle((4, 4, 123, 91), outline=(17, 24, 39, 255), width=7)
    font = load_font(52, bold=True)
    draw.text((64, 48), label, fill=(17, 24, 39, 255), font=font, anchor="mm")
    return pil_to_texture(img, f"board_{label}", repeat=False)


def make_shadow_texture() -> Texture:
    w, h = 128, 256
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = img.load()
    for y in range(h):
        ny = (y / (h - 1)) * 2.0 - 1.0
        for x in range(w):
            nx = (x / (w - 1)) * 2.0 - 1.0
            d = math.hypot(nx * 1.08, ny * 1.04)
            if d < 1.0:
                a = int(175 * ((1.0 - d * d) ** 1.4))
                px[x, y] = (8, 10, 16, a)
    return pil_to_texture(img, "car_shadow", repeat=False)


def make_wrap_texture(kind: str) -> Texture:
    img = Image.new("RGBA", (256, 256), (30, 32, 40, 255))
    draw = ImageDraw.Draw(img)
    if kind == "nebula":
        for y in range(256):
            t = y / 255.0
            r = int(28 + t * 200)
            g = int(10 + math.sin(t * math.pi) * 38)
            b = int(60 + (1.0 - abs(t - 0.5)) * 185)
            draw.line([(0, y), (255, y)], fill=(min(255, r), min(255, g), min(255, b), 255))
        for i in range(-60, 320, 24):
            draw.line([(i, 0), (i + 64, 255)], fill=(255, 255, 255, 170), width=3)
    elif kind == "senna":
        draw.rectangle((0, 0, 255, 255), fill=(26, 30, 38, 255))
        for i in range(-120, 380, 26):
            draw.polygon([(i, 0), (i + 11, 0), (i + 88, 255), (i + 75, 255)], fill=(212, 222, 234, 255))
        draw.rectangle((88, 0, 168, 255), fill=(22, 25, 32, 210))
    elif kind == "divo":
        for y in range(256):
            t = y / 255.0
            if t < 0.68:
                c = int(226 - t * 34)
                col = (c, c + 4, min(255, c + 12), 255)
            else:
                k = (t - 0.68) / 0.32
                col = (int(142 - k * 50), int(34 - k * 14), int(242 - k * 55), 255)
            draw.line([(0, y), (255, y)], fill=col)
        draw.rectangle((121, 0, 135, 255), fill=(154, 72, 240, 255))
    else:  # nevera
        draw.rectangle((0, 0, 255, 255), fill=(20, 24, 32, 255))
        draw.rectangle((106, 0, 120, 255), fill=(0, 245, 212, 255))
        draw.rectangle((136, 0, 150, 255), fill=(56, 239, 125, 255))
        draw.rectangle((0, 170, 255, 182), fill=(168, 85, 247, 255))
    return pil_to_texture(img, f"wrap_{kind}", repeat=True)


# ==============================================================================
# 3. GERADORES DE MALHA 3D PROCEDURAL (PANDA3D GEOM — Z-UP, +Y FRENTE, +X DIR)
# ==============================================================================
def make_material(rgb: Tuple[float, float, float], shininess: float = 36.0,
                  spec: float = 0.55, emit: Tuple[float, float, float] = (0, 0, 0)) -> Material:
    m = Material()
    m.setAmbient(LColor(rgb[0] * 0.85, rgb[1] * 0.85, rgb[2] * 0.85, 1.0))
    m.setDiffuse(LColor(rgb[0], rgb[1], rgb[2], 1.0))
    m.setSpecular(LColor(spec, spec, spec, 1.0))
    m.setShininess(shininess)
    if any(emit):
        m.setEmission(LColor(emit[0], emit[1], emit[2], 1.0))
    return m


def make_box_node(sx: float, sy: float, sz: float, name: str = "box") -> NodePath:
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    vdata = GeomVertexData(name, GeomVertexFormat.getV3n3t2(), Geom.UH_static)
    vw = GeomVertexWriter(vdata, "vertex")
    nw = GeomVertexWriter(vdata, "normal")
    tw = GeomVertexWriter(vdata, "texcoord")
    tris = GeomTriangles(Geom.UH_static)

    faces = [
        # +Y (frente)
        ((0, 1, 0), [(-hx, hy, -hz), (hx, hy, -hz), (hx, hy, hz), (-hx, hy, hz)]),
        # -Y (traseira)
        ((0, -1, 0), [(hx, -hy, -hz), (-hx, -hy, -hz), (-hx, -hy, hz), (hx, -hy, hz)]),
        # +X (direita)
        ((1, 0, 0), [(hx, hy, -hz), (hx, -hy, -hz), (hx, -hy, hz), (hx, hy, hz)]),
        # -X (esquerda)
        ((-1, 0, 0), [(-hx, -hy, -hz), (-hx, hy, -hz), (-hx, hy, hz), (-hx, -hy, hz)]),
        # +Z (topo)
        ((0, 0, 1), [(-hx, hy, hz), (hx, hy, hz), (hx, -hy, hz), (-hx, -hy, hz)]),
        # -Z (base)
        ((0, 0, -1), [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz)]),
    ]
    uvs = [(0, 0), (1, 0), (1, 1), (0, 1)]
    idx = 0
    for norm, verts in faces:
        for (vx, vy, vz), (u, v) in zip(verts, uvs):
            vw.addData3(vx, vy, vz)
            nw.addData3(*norm)
            tw.addData2(u, v)
        tris.addVertices(idx, idx + 1, idx + 2)
        tris.addVertices(idx, idx + 2, idx + 3)
        idx += 4

    geom = Geom(vdata)
    geom.addPrimitive(tris)
    gn = GeomNode(name)
    gn.addGeom(geom)
    return NodePath(gn)


def make_cylinder_x_node(radius: float, width_x: float, segs: int = 16, name: str = "cyl") -> NodePath:
    hx = width_x * 0.5
    vdata = GeomVertexData(name, GeomVertexFormat.getV3n3t2(), Geom.UH_static)
    vw = GeomVertexWriter(vdata, "vertex")
    nw = GeomVertexWriter(vdata, "normal")
    tw = GeomVertexWriter(vdata, "texcoord")
    tris = GeomTriangles(Geom.UH_static)

    # Superfície lateral (banda de rodagem)
    base = 0
    for i in range(segs + 1):
        ang = (i / segs) * math.tau
        cy, cz = math.cos(ang), math.sin(ang)
        vw.addData3(-hx, cy * radius, cz * radius)
        nw.addData3(0, cy, cz)
        tw.addData2(0, i / segs)
        vw.addData3(hx, cy * radius, cz * radius)
        nw.addData3(0, cy, cz)
        tw.addData2(1, i / segs)
    for i in range(segs):
        b = base + i * 2
        tris.addVertices(b, b + 1, b + 3)
        tris.addVertices(b, b + 3, b + 2)

    # Tampas laterais (-X e +X)
    for side in (-1, 1):
        cx_pos = side * hx
        c_idx = vdata.getNumRows()
        vw.addData3(cx_pos, 0, 0)
        nw.addData3(side, 0, 0)
        tw.addData2(0.5, 0.5)
        for i in range(segs + 1):
            ang = (i / segs) * math.tau
            cy, cz = math.cos(ang), math.sin(ang)
            vw.addData3(cx_pos, cy * radius, cz * radius)
            nw.addData3(side, 0, 0)
            tw.addData2(0.5 + 0.5 * cy, 0.5 + 0.5 * cz)
        for i in range(segs):
            a = c_idx + 1 + i
            b = c_idx + 2 + i
            if side > 0:
                tris.addVertices(c_idx, a, b)
            else:
                tris.addVertices(c_idx, b, a)

    geom = Geom(vdata)
    geom.addPrimitive(tris)
    gn = GeomNode(name)
    gn.addGeom(geom)
    return NodePath(gn)


def make_cylinder_z_node(r_bot: float, r_top: float, height: float, segs: int = 8, name: str = "cylz") -> NodePath:
    vdata = GeomVertexData(name, GeomVertexFormat.getV3n3t2(), Geom.UH_static)
    vw = GeomVertexWriter(vdata, "vertex")
    nw = GeomVertexWriter(vdata, "normal")
    tw = GeomVertexWriter(vdata, "texcoord")
    tris = GeomTriangles(Geom.UH_static)

    for i in range(segs + 1):
        ang = (i / segs) * math.tau
        cx, cy = math.cos(ang), math.sin(ang)
        vw.addData3(cx * r_bot, cy * r_bot, 0.0)
        nw.addData3(cx, cy, 0.15)
        tw.addData2(i / segs, 0.0)
        vw.addData3(cx * r_top, cy * r_top, height)
        nw.addData3(cx, cy, 0.15)
        tw.addData2(i / segs, 1.0)
    for i in range(segs):
        b = i * 2
        tris.addVertices(b, b + 2, b + 3)
        tris.addVertices(b, b + 3, b + 1)

    # Tampa superior
    c_idx = vdata.getNumRows()
    vw.addData3(0, 0, height)
    nw.addData3(0, 0, 1)
    tw.addData2(0.5, 0.5)
    for i in range(segs + 1):
        ang = (i / segs) * math.tau
        cx, cy = math.cos(ang), math.sin(ang)
        vw.addData3(cx * r_top, cy * r_top, height)
        nw.addData3(0, 0, 1)
        tw.addData2(0.5 + 0.5 * cx, 0.5 + 0.5 * cy)
    for i in range(segs):
        tris.addVertices(c_idx, c_idx + 1 + i, c_idx + 2 + i)

    geom = Geom(vdata)
    geom.addPrimitive(tris)
    gn = GeomNode(name)
    gn.addGeom(geom)
    return NodePath(gn)


def make_cone_neg_y_node(radius: float, length: float, segs: int = 8, name: str = "flame") -> NodePath:
    vdata = GeomVertexData(name, GeomVertexFormat.getV3n3t2(), Geom.UH_static)
    vw = GeomVertexWriter(vdata, "vertex")
    nw = GeomVertexWriter(vdata, "normal")
    tw = GeomVertexWriter(vdata, "texcoord")
    tris = GeomTriangles(Geom.UH_static)

    tip_idx = 0
    vw.addData3(0, -length, 0)
    nw.addData3(0, -1, 0)
    tw.addData2(0.5, 1.0)
    for i in range(segs + 1):
        ang = (i / segs) * math.tau
        cx, cz = math.cos(ang), math.sin(ang)
        vw.addData3(cx * radius, 0, cz * radius)
        nw.addData3(cx, -0.3, cz)
        tw.addData2(i / segs, 0.0)
    for i in range(segs):
        tris.addVertices(tip_idx, 1 + i, 2 + i)

    geom = Geom(vdata)
    geom.addPrimitive(tris)
    gn = GeomNode(name)
    gn.addGeom(geom)
    return NodePath(gn)


def make_extruded_car_shell(pts_yz: List[Tuple[float, float]], width_x: float, name: str = "shell") -> NodePath:
    """
    Extruda o perfil lateral [(y, z), ...] (+Y = frente, +Z = cima) ao longo do eixo X
    com leve chanfro/taper superior para um visual de carroceria 3D esculpida!
    """
    n = len(pts_yz)
    hx = width_x * 0.5
    cx_y = sum(p[0] for p in pts_yz) / n
    cx_z = sum(p[1] for p in pts_yz) / n
    max_z = max(p[1] for p in pts_yz)
    min_z = min(p[1] for p in pts_yz)

    def width_at(y: float, z: float) -> float:
        # Afina ligeiramente no teto e na ponta do bico (aerodinâmica real!)
        zt = (z - min_z) / max(0.01, max_z - min_z)
        taper_roof = 1.0 - 0.14 * (zt ** 1.6)
        taper_nose = 1.0 - 0.08 * max(0.0, (y - 1.2) / 1.1)
        return hx * taper_roof * taper_nose

    vdata = GeomVertexData(name, GeomVertexFormat.getV3n3t2(), Geom.UH_static)
    vw = GeomVertexWriter(vdata, "vertex")
    nw = GeomVertexWriter(vdata, "normal")
    tw = GeomVertexWriter(vdata, "texcoord")
    tris = GeomTriangles(Geom.UH_static)

    # 1. Faixa perimetral (capô, teto, traseira, assoalho) conectando -X até +X
    for i in range(n):
        y0, z0 = pts_yz[i]
        y1, z1 = pts_yz[(i + 1) % n]
        w0 = width_at(y0, z0)
        w1 = width_at(y1, z1)
        dy, dz = y1 - y0, z1 - z0
        # Normal apontando para fora do contorno CCW no plano (Y, Z)
        # Se contorno é no sentido horário/anti-horário, garantimos direção radial para fora do centróide
        ny, nz = dz, -dy
        ln = math.hypot(ny, nz) or 1.0
        ny, nz = ny / ln, nz / ln
        my, mz = (y0 + y1) * 0.5 - cx_y, (z0 + z1) * 0.5 - cx_z
        if ny * my + nz * mz < 0:
            ny, nz = -ny, -nz

        u0 = (y0 + 2.3) / 4.6
        u1 = (y1 + 2.3) / 4.6
        b = vdata.getNumRows()
        quad = [
            (-w0, y0, z0, 0.0, u0),
            ( w0, y0, z0, 1.0, u0),
            ( w1, y1, z1, 1.0, u1),
            (-w1, y1, z1, 0.0, u1),
        ]
        # Garante winding compatível com a normal (0, ny, nz)
        e1 = Vec3(quad[1][0] - quad[0][0], quad[1][1] - quad[0][1], quad[1][2] - quad[0][2])
        e2 = Vec3(quad[2][0] - quad[0][0], quad[2][1] - quad[0][1], quad[2][2] - quad[0][2])
        face_n = e1.cross(e2)
        flip = face_n.dot(Vec3(0, ny, nz)) < 0

        for vx, vy, vz, uu, vv in quad:
            vw.addData3(vx, vy, vz)
            nw.addData3(0, ny, nz)
            tw.addData2(uu, vv)
        if not flip:
            tris.addVertices(b, b + 1, b + 2)
            tris.addVertices(b, b + 2, b + 3)
        else:
            tris.addVertices(b, b + 2, b + 1)
            tris.addVertices(b, b + 3, b + 2)

    # 2. Laterais esquerda (-X) e direita (+X) trianguladas em leque a partir do centróide
    for side in (-1, 1):
        wc = width_at(cx_y, cx_z) * side
        c_idx = vdata.getNumRows()
        vw.addData3(wc, cx_y, cx_z)
        nw.addData3(side, 0, 0)
        tw.addData2(0.5, 0.5)
        for y, z in pts_yz:
            vw.addData3(width_at(y, z) * side, y, z)
            nw.addData3(side, 0, 0)
            tw.addData2((y + 2.3) / 4.6, (z - min_z) / max(0.01, max_z - min_z))
        # Verifica winding com o primeiro triângulo
        p0 = Vec3(wc, cx_y, cx_z)
        p1 = Vec3(width_at(pts_yz[0][0], pts_yz[0][1]) * side, pts_yz[0][0], pts_yz[0][1])
        p2 = Vec3(width_at(pts_yz[1][0], pts_yz[1][1]) * side, pts_yz[1][0], pts_yz[1][1])
        need_flip = (p1 - p0).cross(p2 - p0).dot(Vec3(side, 0, 0)) < 0
        for i in range(n):
            a = c_idx + 1 + i
            b = c_idx + 1 + ((i + 1) % n)
            if not need_flip:
                tris.addVertices(c_idx, a, b)
            else:
                tris.addVertices(c_idx, b, a)

    geom = Geom(vdata)
    geom.addPrimitive(tris)
    gn = GeomNode(name)
    gn.addGeom(geom)
    return NodePath(gn)


# ==============================================================================
# 4. SPLINE 3D OFICIAL DO CIRCUITO DE INTERLAGOS (4.309 KM)
# ==============================================================================
class TrackSample:
    __slots__ = ("s", "u", "pos", "fwd", "right", "up", "curv", "slope", "name", "drs", "sector")

    def __init__(self, s: float, u: float, pos: Vec3, fwd: Vec3, right: Vec3, up: Vec3,
                 curv: float, slope: float, name: str, drs: bool, sector: int):
        self.s = s
        self.u = u
        self.pos = pos
        self.fwd = fwd
        self.right = right
        self.up = up
        self.curv = curv
        self.slope = slope
        self.name = name
        self.drs = drs
        self.sector = sector


def _catmull_rom(p0: np.ndarray, p1: np.ndarray, p2: np.ndarray, p3: np.ndarray, t: float) -> np.ndarray:
    t2 = t * t
    t3 = t2 * t
    return 0.5 * (
        (2.0 * p1)
        + (-p0 + p2) * t
        + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
        + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
    )


class InterlagosTrack:
    def __init__(self, n_samples: int = 960):
        # Traçado anti-horário oficial de Interlagos (mx, my, elevação_m)
        ctrl = [
            (0.24, 0.58, 782.0), (0.20, 0.42, 785.5), (0.16, 0.25, 786.0),
            (0.11, 0.14, 777.0), (0.15, 0.08, 769.0), (0.27, 0.05, 761.0),
            (0.42, 0.11, 756.0), (0.60, 0.20, 754.0), (0.79, 0.29, 752.0),
            (0.89, 0.39, 748.0), (0.84, 0.51, 746.0), (0.68, 0.49, 752.0),
            (0.56, 0.42, 758.0), (0.47, 0.45, 760.0), (0.49, 0.57, 758.0),
            (0.62, 0.64, 756.0), (0.67, 0.72, 754.0), (0.57, 0.75, 752.0),
            (0.44, 0.79, 745.0), (0.32, 0.87, 747.0), (0.24, 0.80, 758.0),
            (0.22, 0.70, 770.0),
        ]
        # Em Panda3D (Z-up): X = (mx-0.5)*1500, Y = -(my-0.5)*1500 (norte para +Y!), Z = elevação
        pts = [np.array([(c[0] - 0.5) * 1500.0, -(c[1] - 0.5) * 1500.0, (c[2] - 745.0) * 0.72], dtype=np.float64) for c in ctrl]
        m = len(pts)

        # Amostragem densa para reparametrização por comprimento de arco real (4.309 km!)
        dense = []
        sub = 24
        for i in range(m):
            p0, p1, p2, p3 = pts[(i - 1) % m], pts[i], pts[(i + 1) % m], pts[(i + 2) % m]
            for j in range(sub):
                dense.append(_catmull_rom(p0, p1, p2, p3, j / sub))
        dense = np.array(dense)
        diffs = np.roll(dense, -1, axis=0) - dense
        seg_lens = np.linalg.norm(diffs, axis=1)
        raw_total = float(np.sum(seg_lens))
        scale_xy = TRACK_LENGTH_M / raw_total

        # Escala X e Y para exatamente 4.309 m reais mantendo relevo real em Z
        dense[:, 0] *= scale_xy
        dense[:, 1] *= scale_xy
        diffs = np.roll(dense, -1, axis=0) - dense
        seg_lens = np.linalg.norm(diffs, axis=1)
        cum = np.concatenate(([0.0], np.cumsum(seg_lens)))
        total_arc = float(cum[-1])

        self.n = n_samples
        self.step = TRACK_LENGTH_M / n_samples
        world_up = Vec3(0, 0, 1)

        uniform_pts = []
        for i in range(n_samples):
            target = (i / n_samples) * total_arc
            idx = int(np.searchsorted(cum, target, side="right")) - 1
            idx = max(0, min(len(dense) - 1, idx))
            next_idx = (idx + 1) % len(dense)
            slen = max(1e-6, seg_lens[idx])
            frac = (target - cum[idx]) / slen
            p = dense[idx] * (1.0 - frac) + dense[next_idx] * frac
            uniform_pts.append(Vec3(float(p[0]), float(p[1]), float(p[2])))

        self.samples: List[TrackSample] = []
        min_x = min(p.x for p in uniform_pts)
        max_x = max(p.x for p in uniform_pts)
        min_y = min(p.y for p in uniform_pts)
        max_y = max(p.y for p in uniform_pts)
        span = max(max_x - min_x, max_y - min_y, 1.0)
        self.map_points: List[Tuple[float, float, int]] = []

        for i in range(n_samples):
            u = i / n_samples
            p_prev = uniform_pts[(i - 1) % n_samples]
            p_next = uniform_pts[(i + 1) % n_samples]
            fwd = (p_next - p_prev)
            fwd.normalize()
            right = fwd.cross(world_up)
            right.normalize()
            up = right.cross(fwd)
            up.normalize()

            name, drs, sector = "INTERLAGOS", False, 1
            for u0, u1, nm, is_drs, sec in CORNER_ZONES:
                if u0 <= u < u1:
                    name, drs, sector = nm, is_drs, sec
                    break

            self.samples.append(TrackSample(
                s=i * self.step, u=u, pos=uniform_pts[i], fwd=fwd, right=right, up=up,
                curv=0.0, slope=float(fwd.z), name=name, drs=drs, sector=sector,
            ))

        # Curvatura assinada (+ direita, - esquerda) e pontos normalizados do minimapa
        for i in range(n_samples):
            prev_s = self.samples[(i - 4) % n_samples]
            next_s = self.samples[(i + 4) % n_samples]
            df = next_s.fwd - prev_s.fwd
            self.samples[i].curv = float(df.dot(self.samples[i].right) * 2.2)
            if i % 4 == 0:
                sp = self.samples[i]
                mx = (sp.pos.x - min_x) / span
                # Em minimapa 2D, y cresce para baixo; nosso +Y é norte (para cima)
                my = 1.0 - (sp.pos.y - min_y) / span
                self.map_points.append((mx, my, sp.sector))

    def sample(self, s: float) -> TrackSample:
        ws = s % TRACK_LENGTH_M
        fi = ws / self.step
        i0 = int(fi) % self.n
        i1 = (i0 + 1) % self.n
        t = fi - math.floor(fi)
        a = self.samples[i0]
        b = self.samples[i1]
        pos = a.pos * (1.0 - t) + b.pos * t
        fwd = a.fwd * (1.0 - t) + b.fwd * t
        fwd.normalize()
        right = a.right * (1.0 - t) + b.right * t
        right.normalize()
        up = a.up * (1.0 - t) + b.up * t
        up.normalize()
        return TrackSample(
            s=ws, u=ws / TRACK_LENGTH_M, pos=pos, fwd=fwd, right=right, up=up,
            curv=a.curv + (b.curv - a.curv) * t,
            slope=a.slope + (b.slope - a.slope) * t,
            name=a.name, drs=a.drs, sector=a.sector,
        )

    def is_clear_of_track(self, px: float, py: float, min_dist: float) -> bool:
        d2 = min_dist * min_dist
        for i in range(0, self.n, 4):
            p = self.samples[i].pos
            dx = p.x - px
            dy = p.y - py
            if dx * dx + dy * dy < d2:
                return False
        return True


def track_matrix(sp: TrackSample, lane_x: float = 0.0, z_off: float = 0.0) -> LMatrix4f:
    pos = sp.pos + sp.right * lane_x + sp.up * z_off
    r, f, u = sp.right, sp.fwd, sp.up
    return LMatrix4f(
        r.x, r.y, r.z, 0.0,
        f.x, f.y, f.z, 0.0,
        u.x, u.y, u.z, 0.0,
        pos.x, pos.y, pos.z, 1.0,
    )


# ==============================================================================
# 5. ÁUDIO PROCEDURAL REALISTA (MOTOR, CHUVA, PNEU, BATIDA, LARGADA)
# ==============================================================================
class AudioEngine:
    def __init__(self):
        self.enabled = False
        self.muted = False
        if not HAS_PYGAME:
            return
        try:
            pygame.mixer.pre_init(22050, -16, 1, 512)
            pygame.mixer.init()
            self.sr = 22050
            self.eng_ch = pygame.mixer.Channel(0)
            self.rain_ch = pygame.mixer.Channel(1)
            self.skid_ch = pygame.mixer.Channel(2)
            self.sfx_ch = pygame.mixer.Channel(3)

            # Banco de notas de motor (8 faixas de RPM para transição suave!)
            self.eng_sounds = []
            for hz in (74, 96, 122, 152, 188, 228, 274, 326):
                self.eng_sounds.append(self._make_engine_loop(hz))
            self.cur_band = -1

            self.rain_snd = self._make_noise_loop(0.32, lp_alpha=0.14)
            self.skid_snd = self._make_skid_loop()
            self.crash_light = self._make_crash(heavy=False)
            self.crash_heavy = self._make_crash(heavy=True)
            self.beep_red = self._make_beep(460.0, 0.14)
            self.beep_go = self._make_beep(920.0, 0.30)

            self.rain_ch.play(self.rain_snd, loops=-1)
            self.rain_ch.set_volume(0.0)
            self.skid_ch.play(self.skid_snd, loops=-1)
            self.skid_ch.set_volume(0.0)
            self.enabled = True
        except Exception:
            self.enabled = False

    def _to_sound(self, arr: np.ndarray):
        clipped = np.clip(arr, -1.0, 1.0)
        pcm = (clipped * 32767.0).astype(np.int16)
        return pygame.mixer.Sound(buffer=pcm.tobytes())

    def _make_engine_loop(self, freq: float):
        # Duração exata em múltiplos do período para loop sem clique
        cycles = max(8, int(freq * 0.28))
        n = int(self.sr * cycles / freq)
        t = np.arange(n, dtype=np.float32) / self.sr
        w = 2.0 * np.pi * freq * t
        sig = 0.42 * np.sin(w) + 0.30 * np.sin(2.0 * w) + 0.18 * np.sin(3.0 * w) + 0.10 * np.sin(4.0 * w)
        sig = np.tanh(sig * 1.45) * 0.45
        return self._to_sound(sig)

    def _make_noise_loop(self, dur: float, lp_alpha: float):
        n = int(self.sr * dur)
        rng = np.random.default_rng(7)
        noise = rng.uniform(-1.0, 1.0, n).astype(np.float32)
        out = np.zeros(n, dtype=np.float32)
        acc = 0.0
        for i in range(n):
            acc += lp_alpha * (noise[i] - acc)
            out[i] = acc
        return self._to_sound(out * 0.65)

    def _make_skid_loop(self):
        n = int(self.sr * 0.25)
        t = np.arange(n, dtype=np.float32) / self.sr
        rng = np.random.default_rng(11)
        sig = (np.sin(2 * np.pi * 1180 * t) * 0.4 + np.sin(2 * np.pi * 1540 * t) * 0.3) * (0.6 + 0.4 * rng.uniform(-1, 1, n))
        return self._to_sound(sig * 0.32)

    def _make_crash(self, heavy: bool):
        dur = 0.42 if heavy else 0.22
        n = int(self.sr * dur)
        t = np.arange(n, dtype=np.float32) / self.sr
        rng = np.random.default_rng(99 if heavy else 44)
        env = np.exp(-t * (6.5 if heavy else 12.0))
        thump = np.sin(2 * np.pi * (85.0 * np.exp(-t * 4.0)) * t)
        crunch = rng.uniform(-1.0, 1.0, n)
        sig = (thump * 0.65 + crunch * 0.55) * env * (0.95 if heavy else 0.6)
        return self._to_sound(sig)

    def _make_beep(self, freq: float, dur: float):
        n = int(self.sr * dur)
        t = np.arange(n, dtype=np.float32) / self.sr
        env = np.minimum(1.0, t * 40.0) * np.exp(-t * 6.0)
        return self._to_sound(np.sin(2 * np.pi * freq * t) * env * 0.45)

    def update(self, rpm: float, throttle: float, slip: float, wetness: float, active: bool) -> None:
        if not self.enabled:
            return
        if self.muted or not active:
            self.eng_ch.set_volume(0.0)
            self.rain_ch.set_volume(0.0)
            self.skid_ch.set_volume(0.0)
            return
        frac = max(0.0, min(0.999, (rpm - 3200.0) / 9600.0))
        band = int(frac * len(self.eng_sounds))
        if band != self.cur_band:
            self.cur_band = band
            self.eng_ch.play(self.eng_sounds[band], loops=-1)
        self.eng_ch.set_volume(0.18 + throttle * 0.24 + frac * 0.14)
        self.rain_ch.set_volume(max(0.0, wetness * 0.32))
        self.skid_ch.set_volume(max(0.0, min(0.32, slip * 0.32)))

    def play_crash(self, heavy: bool) -> None:
        if self.enabled and not self.muted:
            self.sfx_ch.play(self.crash_heavy if heavy else self.crash_light)

    def play_beep(self, go: bool = False) -> None:
        if self.enabled and not self.muted:
            self.sfx_ch.play(self.beep_go if go else self.beep_red)

    def shutdown(self) -> None:
        if self.enabled:
            try:
                pygame.mixer.quit()
            except Exception:
                pass


# ==============================================================================
# 6. CONSTRUTOR DOS 8 CARROS 3D REALISTAS (RODAS, ESTERÇO, DRS, LUZES, CHAMAS)
# ==============================================================================
CAR_PROFILES_YZ = {
    # (y, z) onde +Y é frente, -Y é traseira, +Z é altura
    "hyper_one": [(-2.22, 0.26), (-2.16, 0.84), (-1.28, 1.00), (-0.34, 1.18), (0.56, 1.14), (1.34, 0.78), (2.22, 0.56), (2.26, 0.30), (2.10, 0.24)],
    "nebula":    [(-2.24, 0.26), (-2.18, 0.90), (-1.16, 1.06), (-0.20, 1.14), (0.86, 0.90), (2.28, 0.46), (2.24, 0.26)],
    "senna":     [(-2.24, 0.25), (-2.18, 0.82), (-1.22, 0.96), (-0.28, 1.16), (0.56, 1.12), (1.38, 0.70), (2.26, 0.48), (2.24, 0.25)],
    "divo":      [(-2.22, 0.26), (-2.16, 0.90), (-1.18, 1.10), (-0.10, 1.20), (0.72, 1.10), (1.38, 0.78), (2.22, 0.60), (2.26, 0.32), (2.12, 0.26)],
    "nevera":    [(-2.18, 0.26), (-2.14, 0.88), (-1.14, 1.10), (-0.14, 1.18), (0.70, 1.08), (1.40, 0.74), (2.22, 0.50), (2.18, 0.26)],
    "wrx":       [(-2.10, 0.32), (-2.12, 0.90), (-1.50, 0.94), (-1.04, 1.36), (0.42, 1.36), (1.04, 0.92), (2.02, 0.82), (2.14, 0.50), (2.08, 0.30)],
    "roadster":  [(-2.10, 0.28), (-2.12, 0.82), (-1.24, 0.86), (-0.94, 0.70), (0.54, 0.70), (0.82, 0.86), (2.00, 0.74), (2.18, 0.42), (2.08, 0.26)],
    "defender":  [(-1.98, 0.50), (-1.98, 1.86), (0.52, 1.86),  (0.78, 1.22),  (1.98, 1.16), (2.02, 0.50)],
}

CAR_WIDTHS = {
    "hyper_one": 2.04, "nebula": 2.06, "senna": 2.06, "divo": 2.08,
    "nevera": 2.04, "wrx": 1.88, "roadster": 1.94, "defender": 1.90,
}


class CarRig3D:
    def __init__(self, car_id: int, assets: dict, parent: NodePath):
        spec = CAR_SPECS[car_id]
        key = spec["key"]
        self.spec = spec
        self.root = parent.attachNewNode(f"car_{key}")
        self.body = self.root.attachNewNode("body")

        is_off = (key == "defender")
        r, g, b = spec["rgb"]
        has_wrap = key in assets["wraps"]

        # Sombra suave no chão (contato realista com o asfalto!)
        cm = CardMaker("shadow")
        cm.setFrame(-1.26, 1.26, -2.55, 2.55)
        sh = self.root.attachNewNode(cm.generate())
        sh.setP(-90)
        sh.setZ(0.03)
        sh.setTexture(assets["shadow_tex"])
        sh.setTransparency(TransparencyAttrib.M_alpha)
        sh.setLightOff()
        sh.setDepthWrite(False)

        # Carroceria 3D esculpida + saias aerodinâmicas e para-lamas alargados
        shell = make_extruded_car_shell(CAR_PROFILES_YZ[key], CAR_WIDTHS[key], f"shell_{key}")
        shell.reparentTo(self.body)
        if has_wrap:
            shell.setTexture(assets["wraps"][key])
            shell.setMaterial(make_material((1.0, 1.0, 1.0), shininess=72.0, spec=0.72))
        else:
            shell.setMaterial(make_material((r / 255.0, g / 255.0, b / 255.0), shininess=76.0, spec=0.78))

        carbon_mat = assets["mat_carbon"]
        glass_mat = assets["mat_glass"]
        purple_mat = assets["mat_purple"]

        # Splitter dianteiro + saias laterais esportivas de carbono
        if not is_off:
            splitter = make_box_node(CAR_WIDTHS[key] + 0.04, 0.44, 0.08, "front_split")
            splitter.setPos(0, 2.16, 0.24)
            splitter.setMaterial(purple_mat if key == "divo" else carbon_mat)
            splitter.reparentTo(self.body)
            for sx in (-CAR_WIDTHS[key] * 0.5 - 0.01, CAR_WIDTHS[key] * 0.5 + 0.01):
                skirt = make_box_node(0.08, 2.35, 0.14, "skirt")
                skirt.setPos(sx, 0.0, 0.28)
                skirt.setMaterial(purple_mat if key == "divo" else carbon_mat)
                skirt.reparentTo(self.body)
            # Grade dianteira escura
            grille = make_box_node(1.22, 0.08, 0.20, "grille")
            grille.setPos(0, 2.23, 0.36)
            grille.setMaterial(carbon_mat)
            grille.reparentTo(self.body)

        # Detalhes exclusivos de cada modelo (cabine aerodinâmica inclinada, snorkel, aerofólio, difusor)
        if key == "roadster":
            tub = make_box_node(1.48, 1.44, 0.22, "tub")
            tub.setPos(0, -0.16, 0.72)
            tub.setMaterial(carbon_mat)
            tub.reparentTo(self.body)
            seat_mat = make_material((0.46, 0.09, 0.16), shininess=16.0, spec=0.25)
            for sx in (-0.42, 0.42):
                seat = make_box_node(0.48, 0.34, 0.48, "seat")
                seat.setPos(sx, -0.46, 0.90)
                seat.setMaterial(seat_mat)
                seat.reparentTo(self.body)
            wind = make_box_node(1.62, 0.07, 0.44, "wind")
            wind.setPos(0, 0.58, 0.96)
            wind.setP(42)
            wind.setMaterial(glass_mat)
            wind.reparentTo(self.body)
        elif is_off:
            wf = make_box_node(1.58, 0.08, 0.48, "wf")
            wf.setPos(0, 0.76, 1.52)
            wf.setP(10)
            wf.setMaterial(glass_mat)
            wf.reparentTo(self.body)
            sg = make_box_node(1.92, 2.02, 0.44, "sg")
            sg.setPos(0, -0.62, 1.50)
            sg.setMaterial(glass_mat)
            sg.reparentTo(self.body)
            spare = make_cylinder_x_node(0.42, 0.34, 14, "spare")
            spare.setH(90)
            spare.setPos(0, -2.14, 1.12)
            spare.setMaterial(assets["mat_tire"])
            spare.reparentTo(self.body)
            snk = make_cylinder_z_node(0.055, 0.055, 1.0, 6, "snorkel")
            snk.setPos(0.98, 0.72, 0.98)
            snk.setMaterial(carbon_mat)
            snk.reparentTo(self.body)
        else:
            # Canopy/para-brisa aerodinâmico esculpido acompanhando o teto do hipercarro!
            canopy_pts = (
                [(-1.05, 0.92), (-0.96, 1.37), (0.40, 1.37), (0.98, 0.92)]
                if key == "wrx"
                else [(-1.08, 0.88), (-0.34, 1.21), (0.58, 1.17), (1.28, 0.80)]
            )
            canopy = make_extruded_car_shell(canopy_pts, 1.46 if key != "wrx" else 1.54, f"canopy_{key}")
            canopy.setMaterial(glass_mat)
            canopy.reparentTo(self.body)

        # Aerofólio traseiro com aba móvel de DRS 3D + endplates!
        self.drs_flap: Optional[NodePath] = None
        if not is_off and key != "roadster":
            wy = -1.88 if key == "wrx" else -2.02
            wz = 1.34 if key == "senna" else (1.30 if key == "wrx" else 1.10)
            wing_w = 2.12 if key == "senna" else 1.94
            for sx in (-0.64, 0.64):
                strut = make_box_node(0.07, 0.22, 0.42, "strut")
                strut.setPos(sx, wy, wz - 0.21)
                strut.setMaterial(carbon_mat)
                strut.reparentTo(self.body)
            self.drs_flap = make_box_node(wing_w, 0.42, 0.07, "drs_flap")
            self.drs_flap.setPos(0, wy, wz)
            self.drs_flap.setMaterial(make_material((r / 255.0, g / 255.0, b / 255.0), 60, 0.7) if key == "wrx" else carbon_mat)
            self.drs_flap.reparentTo(self.body)
            for sx in (-wing_w * 0.5, wing_w * 0.5):
                ep = make_box_node(0.05, 0.48, 0.24, "endplate")
                ep.setPos(sx, wy, wz - 0.02)
                ep.setMaterial(purple_mat if key == "divo" else carbon_mat)
                ep.reparentTo(self.body)

        if key == "hyper_one":
            scoop = make_box_node(0.38, 0.82, 0.20, "scoop")
            scoop.setPos(0, -0.22, 1.24)
            scoop.setMaterial(carbon_mat)
            scoop.reparentTo(self.body)
            fin = make_box_node(0.07, 1.18, 0.28, "fin")
            fin.setPos(0, -1.14, 1.08)
            fin.setMaterial(carbon_mat)
            fin.reparentTo(self.body)
        elif key == "divo":
            df = make_box_node(1.94, 0.20, 0.30, "divo_diff")
            df.setPos(0, -2.16, 0.42)
            df.setMaterial(purple_mat)
            df.reparentTo(self.body)

        # Difusor traseiro de carbono
        diff = make_box_node(1.86, 0.18, 0.28, "diffuser")
        diff.setPos(0, -2.02 if is_off else -2.18, 0.38)
        diff.setMaterial(carbon_mat)
        diff.reparentTo(self.body)

        # Faróis dianteiros LED finos e integrados + Lanternas de Freio + Luz FIA de Chuva
        y_f = 2.02 if is_off else 2.20
        y_r = -2.02 if is_off else -2.23
        l_z = 0.94 if is_off else 0.54
        for sx in (-0.64, 0.64):
            hl = make_box_node(0.42, 0.12, 0.07, "headlight")
            hl.setPos(sx, y_f, l_z)
            hl.setP(-12 if not is_off else 0)
            hl.setColor(0.95, 0.98, 1.0, 1.0)
            hl.setLightOff()
            hl.reparentTo(self.body)

        self.brake_nodes: List[NodePath] = []
        for sx in (-0.64, 0.64):
            tl = make_box_node(0.50, 0.07, 0.09, "taillight")
            tl.setPos(sx, y_r, l_z + 0.08)
            tl.setColor(0.55, 0.06, 0.08, 1.0)
            tl.setLightOff()
            tl.reparentTo(self.body)
            self.brake_nodes.append(tl)

        self.rain_led = make_box_node(0.16, 0.08, 0.16, "rain_led")
        self.rain_led.setPos(0, y_r - 0.02, 0.48)
        self.rain_led.setColor(0.20, 0.03, 0.05, 1.0)
        self.rain_led.setLightOff()
        self.rain_led.reparentTo(self.body)

        # 4 Rodas 3D reais com giro contínuo + esterçamento dianteiro + pinça vermelha
        w_rad = 0.46 if is_off else 0.36
        w_w = 0.40 if is_off else 0.34
        w_x = 1.00 if is_off else 1.04
        w_y = 1.32
        rim_mat = assets["mat_rim_purple"] if key == "divo" else (
            assets["mat_rim_dark"] if key in ("wrx", "senna", "hyper_one", "defender") else assets["mat_rim_silver"]
        )
        self.wheels: List[NodePath] = []
        self.front_pivots: List[NodePath] = []
        for idx, (wx, wy) in enumerate([(-w_x, w_y), (w_x, w_y), (-w_x, -w_y), (w_x, -w_y)]):
            piv = self.root.attachNewNode(f"wpiv_{idx}")
            piv.setPos(wx, wy, w_rad)
            tire = make_cylinder_x_node(w_rad, w_w, 16, f"tire_{idx}")
            tire.setMaterial(assets["mat_tire"])
            tire.reparentTo(piv)
            rim = make_cylinder_x_node(w_rad * 0.62, w_w + 0.02, 10, f"rim_{idx}")
            rim.setMaterial(rim_mat)
            rim.reparentTo(tire)
            # Raios visíveis na roda para que o giro seja super perceptível!
            spoke = make_box_node(w_w + 0.03, w_rad * 1.15, 0.06, f"spoke_{idx}")
            spoke.setMaterial(rim_mat)
            spoke.reparentTo(tire)
            spoke2 = make_box_node(w_w + 0.03, 0.06, w_rad * 1.15, f"spoke2_{idx}")
            spoke2.setMaterial(rim_mat)
            spoke2.reparentTo(tire)
            cal = make_box_node(0.08, 0.22, 0.16, f"caliper_{idx}")
            cal.setPos(0, -0.10, 0.05)
            cal.setColor(0.92, 0.10, 0.14, 1.0)
            cal.setLightOff()
            cal.reparentTo(piv)
            self.wheels.append(tire)
            if idx < 2:
                self.front_pivots.append(piv)

        # Chamas de escapamento (ERS / Backfire)
        self.flames = self.body.attachNewNode("flames")
        for sx in (-0.42, 0.42):
            fo = make_cone_neg_y_node(0.16, 1.05, 8, "flame_o")
            fo.setPos(sx, y_r - 0.04, 0.42)
            fo.setColor(0.0, 0.90, 1.0, 0.88)
            fo.setTransparency(TransparencyAttrib.M_alpha)
            fo.setLightOff()
            fo.reparentTo(self.flames)
            fi = make_cone_neg_y_node(0.09, 0.65, 6, "flame_i")
            fi.setPos(sx, y_r - 0.02, 0.42)
            fi.setColor(1.0, 0.86, 0.22, 0.95)
            fi.setTransparency(TransparencyAttrib.M_alpha)
            fi.setLightOff()
            fi.reparentTo(self.flames)
        self.flames.hide()

    def update_visual(self, sp: TrackSample, lane_x: float, steer: float, spin_deg: float,
                      speed: float, braking: bool, drs_on: bool, ers_on: bool, rain_blink: bool, dt: float) -> None:
        self.root.setMat(track_matrix(sp, lane_x, 0.0))
        # Rotação real 3D no chassi (esterçamento leve + giro real 3D em batidas!)
        self.body.setH(-steer * 5.0 + spin_deg)
        self.body.setR(-steer * 2.8)
        for piv in self.front_pivots:
            piv.setH(-steer * 22.0)
        spin_step = speed * dt * 155.0
        for w in self.wheels:
            w.setP((w.getP() - spin_step) % 360.0)
        bcol = (1.0, 0.10, 0.14, 1.0) if braking else (0.42, 0.05, 0.07, 1.0)
        for bn in self.brake_nodes:
            bn.setColor(*bcol)
        if rain_blink:
            self.rain_led.setColor(1.0, 0.12, 0.12, 1.0)
        else:
            self.rain_led.setColor(0.18, 0.03, 0.05, 1.0)
        if self.drs_flap is not None:
            self.drs_flap.setP(18.0 if drs_on else 0.0)
        if ers_on:
            self.flames.show()
            self.flames.setSy(0.82 + random.random() * 0.45)
        else:
            self.flames.hide()


# ==============================================================================
# 7. CONSTRUÇÃO DO AUTÓDROMO 3D DE INTERLAGOS (MALHA GPU + CHUVA + PARTÍCULAS)
# ==============================================================================
def build_closed_ribbon(track: InterlagosTrack, half_w: float, z_off: float, v_repeat: float, name: str) -> NodePath:
    n = track.n
    vdata = GeomVertexData(name, GeomVertexFormat.getV3n3t2(), Geom.UH_static)
    vw = GeomVertexWriter(vdata, "vertex")
    nw = GeomVertexWriter(vdata, "normal")
    tw = GeomVertexWriter(vdata, "texcoord")
    tris = GeomTriangles(Geom.UH_static)

    for i in range(n + 1):
        sp = track.samples[i % n]
        p_l = sp.pos - sp.right * half_w + sp.up * z_off
        p_r = sp.pos + sp.right * half_w + sp.up * z_off
        v_coord = (i * track.step) / v_repeat
        vw.addData3(p_l.x, p_l.y, p_l.z)
        nw.addData3(sp.up.x, sp.up.y, sp.up.z)
        tw.addData2(0.0, v_coord)
        vw.addData3(p_r.x, p_r.y, p_r.z)
        nw.addData3(sp.up.x, sp.up.y, sp.up.z)
        tw.addData2(1.0, v_coord)
        if i < n:
            b = i * 2
            tris.addVertices(b, b + 1, b + 3)
            tris.addVertices(b, b + 3, b + 2)

    geom = Geom(vdata)
    geom.addPrimitive(tris)
    gn = GeomNode(name)
    gn.addGeom(geom)
    return NodePath(gn)


def build_embankment_side(track: InterlagosTrack, side: int, inner_w: float, outer_w: float,
                          z_in: float, z_out: float, name: str) -> NodePath:
    n = track.n
    vdata = GeomVertexData(name, GeomVertexFormat.getV3n3t2(), Geom.UH_static)
    vw = GeomVertexWriter(vdata, "vertex")
    nw = GeomVertexWriter(vdata, "normal")
    tw = GeomVertexWriter(vdata, "texcoord")
    tris = GeomTriangles(Geom.UH_static)

    for i in range(n + 1):
        sp = track.samples[i % n]
        p0 = sp.pos + sp.right * (side * inner_w) + sp.up * z_in
        p1 = sp.pos + sp.right * (side * outer_w)
        p1.z = min(sp.pos.z - 2.2, z_out)
        nrm = Vec3(sp.right.x * side * 0.25, sp.right.y * side * 0.25, 0.96)
        nrm.normalize()
        vw.addData3(p0.x, p0.y, p0.z)
        nw.addData3(nrm.x, nrm.y, nrm.z)
        tw.addData2(0.0, i * 0.2)
        vw.addData3(p1.x, p1.y, p1.z)
        nw.addData3(nrm.x, nrm.y, nrm.z)
        tw.addData2(1.0, i * 0.2)
        if i < n:
            b = i * 2
            if side > 0:
                tris.addVertices(b, b + 1, b + 3)
                tris.addVertices(b, b + 3, b + 2)
            else:
                tris.addVertices(b, b + 3, b + 1)
                tris.addVertices(b, b + 2, b + 3)

    geom = Geom(vdata)
    geom.addPrimitive(tris)
    gn = GeomNode(name)
    gn.addGeom(geom)
    np_node = NodePath(gn)
    np_node.setTwoSided(True)
    return np_node


def build_barrier_walls(track: InterlagosTrack, parent: NodePath) -> None:
    n = track.n
    mat = make_material((0.76, 0.79, 0.84), shininess=12.0, spec=0.25)
    for side in (-1, 1):
        vdata = GeomVertexData(f"wall_{side}", GeomVertexFormat.getV3n3t2(), Geom.UH_static)
        vw = GeomVertexWriter(vdata, "vertex")
        nw = GeomVertexWriter(vdata, "normal")
        tw = GeomVertexWriter(vdata, "texcoord")
        tris = GeomTriangles(Geom.UH_static)
        off = side * (ROAD_HALF_W + 4.8)
        for i in range(n + 1):
            sp = track.samples[i % n]
            p0 = sp.pos + sp.right * off + sp.up * (-0.2)
            p1 = p0 + sp.up * 1.38
            nrm = sp.right * (-side)
            vw.addData3(p0.x, p0.y, p0.z)
            nw.addData3(nrm.x, nrm.y, nrm.z)
            tw.addData2(i * 0.3, 0.0)
            vw.addData3(p1.x, p1.y, p1.z)
            nw.addData3(nrm.x, nrm.y, nrm.z)
            tw.addData2(i * 0.3, 1.0)
            if i < n:
                b = i * 2
                tris.addVertices(b, b + 1, b + 3)
                tris.addVertices(b, b + 3, b + 2)
        geom = Geom(vdata)
        geom.addPrimitive(tris)
        gn = GeomNode(f"wall_{side}")
        gn.addGeom(geom)
        w_np = parent.attachNewNode(gn)
        w_np.setMaterial(mat)
        w_np.setTwoSided(True)


class Rain3DSystem:
    def __init__(self, parent: NodePath, count: int = 680):
        self.count = count
        self.vdata = GeomVertexData("rain3d", GeomVertexFormat.getV3(), Geom.UH_dynamic)
        self.vdata.setNumRows(count * 2)
        vw = GeomVertexWriter(self.vdata, "vertex")
        lines = GeomLines(Geom.UH_static)

        self.xs = np.random.uniform(-44.0, 44.0, count).astype(np.float32)
        self.ys = np.random.uniform(-44.0, 44.0, count).astype(np.float32)
        self.zs = np.random.uniform(-4.0, 34.0, count).astype(np.float32)
        for i in range(count):
            vw.addData3(float(self.xs[i]), float(self.ys[i]), float(self.zs[i]))
            vw.addData3(float(self.xs[i] - 0.16), float(self.ys[i]), float(self.zs[i] - 1.35))
            lines.addVertices(i * 2, i * 2 + 1)

        geom = Geom(self.vdata)
        geom.addPrimitive(lines)
        gn = GeomNode("rain_node")
        gn.addGeom(geom)
        self.node = parent.attachNewNode(gn)
        self.node.setColor(0.80, 0.90, 1.0, 0.52)
        self.node.setTransparency(TransparencyAttrib.M_alpha)
        self.node.setLightOff()
        self.node.setRenderModeThickness(1.4)

    def update(self, dt: float, cam_pos: Vec3, wetness: float) -> None:
        if wetness < 0.08:
            self.node.hide()
            return
        self.node.show()
        self.node.setPos(cam_pos.x, cam_pos.y, cam_pos.z - 8.0)
        self.node.setColor(0.80, 0.90, 1.0, min(0.68, 0.16 + wetness * 0.52))
        self.zs -= 48.0 * dt
        wrap = self.zs < -5.0
        if np.any(wrap):
            self.zs[wrap] = 32.0 + np.random.uniform(0.0, 6.0, int(np.sum(wrap)))
        rw = GeomVertexRewriter(self.vdata, "vertex")
        xs, ys, zs = self.xs, self.ys, self.zs
        for i in range(self.count):
            x, y, z = float(xs[i]), float(ys[i]), float(zs[i])
            rw.setData3(x, y, z)
            rw.setData3(x - 0.18, y, z - 1.35)


class Particle3DPool:
    def __init__(self, parent: NodePath, puff_tex: Texture, size: int = 96):
        self.items = []
        cm = CardMaker("puff")
        cm.setFrame(-0.38, 0.38, -0.38, 0.38)
        for i in range(size):
            np_p = parent.attachNewNode(cm.generate())
            np_p.setTexture(puff_tex)
            np_p.setBillboardPointEye()
            np_p.setLightOff()
            np_p.setTransparency(TransparencyAttrib.M_alpha)
            np_p.setDepthWrite(False)
            np_p.hide()
            self.items.append({
                "np": np_p, "active": False, "vx": 0.0, "vy": 0.0, "vz": 0.0,
                "life": 0.0, "max_life": 0.5, "grav": 14.0, "scale0": 1.0, "rgb": (1.0, 1.0, 1.0),
            })

    def spawn(self, pos: Vec3, rgb: Tuple[float, float, float], count: int,
              spread: float, grav: float, life: float, scale0: float) -> None:
        n = 0
        for p in self.items:
            if not p["active"]:
                p["active"] = True
                p["life"] = 0.0
                p["max_life"] = life * random.uniform(0.75, 1.25)
                p["grav"] = grav
                p["scale0"] = scale0
                p["rgb"] = rgb
                p["vx"] = random.uniform(-0.5, 0.5) * spread
                p["vy"] = random.uniform(-0.5, 0.5) * spread
                p["vz"] = random.uniform(0.15, 0.65) * spread + 0.9
                np_p = p["np"]
                np_p.setPos(pos)
                np_p.setScale(scale0)
                np_p.setColor(rgb[0], rgb[1], rgb[2], 0.65)
                np_p.show()
                n += 1
                if n >= count:
                    break

    def update(self, dt: float) -> None:
        for p in self.items:
            if not p["active"]:
                continue
            p["life"] += dt
            if p["life"] >= p["max_life"]:
                p["active"] = False
                p["np"].hide()
                continue
            p["vz"] -= p["grav"] * dt
            np_p = p["np"]
            pos = np_p.getPos()
            np_p.setPos(pos.x + p["vx"] * dt, pos.y + p["vy"] * dt, pos.z + p["vz"] * dt)
            frac = 1.0 - p["life"] / p["max_life"]
            r, g, b = p["rgb"]
            np_p.setColor(r, g, b, frac * 0.62)
            np_p.setScale(p["scale0"] * (0.65 + (1.0 - frac) * 0.85))


# ==============================================================================
# 8. HUD F1 BROADCAST + MINIMAPA + MENU 3D (PILLOW -> TEXTURA TRANSPARENTE)
# ==============================================================================
class BroadcastHUD:
    def __init__(self, base: ShowBase, track: InterlagosTrack):
        self.base = base
        self.track = track
        self.w = 1280
        self.h = 720
        self.img = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        self.tex = pil_to_texture(self.img, "hud_overlay", repeat=False)

        cm = CardMaker("hud_card")
        cm.setFrame(-1, 1, -1, 1)
        self.card = base.render2d.attachNewNode(cm.generate())
        self.card.setTexture(self.tex)
        self.card.setTransparency(TransparencyAttrib.M_alpha)
        self.card.setBin("fixed", 50)

        self.f_xl = load_font(44, True)
        self.f_lg = load_font(30, True)
        self.f_md = load_font(20, True)
        self.f_sm = load_font(15, True)
        self.f_xs = load_font(13, False)

    @staticmethod
    def fmt_time(t: Optional[float]) -> str:
        if t is None:
            return "--:--.---"
        m = int(t // 60)
        s = t % 60.0
        return f"{m}:{s:06.3f}"

    def draw_menu(self, selected_car: int, weather_mode: str, total_laps: int, is_fs: bool) -> None:
        img = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)

        # Cabeçalho superior estilo F1
        d.rounded_rectangle((310, 18, 970, 114), radius=18, fill=(10, 16, 30, 200), outline=(56, 189, 248, 130), width=2)
        d.text((640, 48), "INTERLAGOS GP — 3D REAL (PYTHON)", fill=(255, 255, 255, 255), font=self.f_lg, anchor="mm")
        d.text((640, 86), "Autódromo José Carlos Pace • 4.309 km • OpenGL 60 FPS • Arraste o mouse para girar",
               fill=(125, 211, 252, 255), font=self.f_sm, anchor="mm")

        # Painel inferior (Garagem 3D + Botões de configuração)
        d.rounded_rectangle((70, 504, 1210, 700), radius=20, fill=(10, 15, 28, 222), outline=(255, 255, 255, 45), width=2)

        spec = CAR_SPECS[selected_car]
        d.text((100, 524), f"GARAGEM 3D ({selected_car + 1}/8):  {spec['name']}", fill=(255, 212, 59, 255), font=self.f_md)
        d.text((100, 552), f"{spec['desc']}  •  Vel. Máx: {spec['top']} km/h  •  Aderência: {int(spec['grip'] * 100)}%",
               fill=(203, 213, 225, 255), font=self.f_sm)

        # Barra de seleção dos 8 carros
        card_w = 132
        gap = 8
        start_x = 96
        for i, c in enumerate(CAR_SPECS):
            x0 = start_x + i * (card_w + gap)
            active = (i == selected_car)
            bg = (24, 52, 92, 245) if active else (20, 28, 46, 200)
            out = (255, 212, 59, 255) if active else (255, 255, 255, 40)
            d.rounded_rectangle((x0, 580, x0 + card_w, 636), radius=10, fill=bg, outline=out, width=2 if active else 1)
            r, g, b = c["rgb"]
            d.ellipse((x0 + 8, 590, x0 + 22, 604), fill=(r, g, b, 255), outline=(255, 255, 255, 180))
            d.text((x0 + 28, 590), c["name"][:11], fill=(255, 255, 255, 255), font=self.f_xs)
            d.text((x0 + 10, 612), f"{c['top']} km/h", fill=(148, 163, 184, 255), font=self.f_xs)

        # Rodapé de ações
        w_txt = {"CHUVA": "CHUVA FORTE", "DINAMICO": "DINÂMICO (SP)", "SECO": "SOL / SECO"}[weather_mode]
        l_txt = f"{total_laps} VOLTAS" if total_laps > 0 else "TREINO LIVRE"
        fs_txt = "TELA CHEIA: ON" if is_fs else "TELA CHEIA: OFF"
        d.rounded_rectangle((96, 648, 356, 686), radius=10, fill=(22, 163, 74, 240))
        d.text((226, 667), "ENTER / ESPAÇO: LARGAR!", fill=(255, 255, 255, 255), font=self.f_sm, anchor="mm")

        pills = [
            (374, 574, f"A / D: TROCAR CARRO"),
            (588, 796, f"T: {w_txt}"),
            (810, 994, f"L: {l_txt}"),
            (1008, 1188, f"F11/F: {fs_txt}"),
        ]
        for x0, x1, txt in pills:
            d.rounded_rectangle((x0, 648, x1, 686), radius=10, fill=(26, 36, 56, 230), outline=(255, 255, 255, 55))
            d.text(((x0 + x1) // 2, 667), txt, fill=(226, 232, 240, 255), font=self.f_xs, anchor="mm")

        update_texture_from_pil(self.tex, img)

    def draw_race(self, state: str, player: dict, ai_list: list, standings: list,
                  corner_name: str, is_drs_zone: bool, wetness: float, cam_idx: int,
                  drone_deg: float, lights_stage: int, total_laps: int,
                  hit_flash: float, lightning_t: float, muted: bool) -> None:
        img = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)

        # Flash de impacto / relâmpago
        if hit_flash > 0.02:
            d.rectangle((0, 0, self.w, self.h), fill=(255, 36, 48, int(min(1.0, hit_flash) * 115)))
        if lightning_t > 0.01:
            d.rectangle((0, 0, self.w, self.h), fill=(220, 240, 255, int(min(1.0, lightning_t * 3.0) * 95)))

        # 1. Torre de Cronometragem (Canto Superior Esquerdo)
        d.rounded_rectangle((16, 16, 268, 186), radius=14, fill=(10, 15, 28, 212), outline=(255, 255, 255, 45))
        pos = next((i + 1 for i, e in enumerate(standings) if e["is_p"]), 1)
        d.text((30, 22), f"P{pos}", fill=(255, 212, 59, 255), font=self.f_lg)
        d.text((88, 34), f"/{len(standings)}", fill=(148, 163, 184, 255), font=self.f_sm)
        lap_str = f"VOLTA {min(player['lap'], total_laps)}/{total_laps}" if total_laps > 0 else f"VOLTA {player['lap']} (LIVRE)"
        d.text((254, 34), lap_str, fill=(56, 189, 248, 255), font=self.f_sm, anchor="rm")
        d.text((30, 64), f"ATUAL : {self.fmt_time(player['lap_time'])}", fill=(241, 245, 249, 255), font=self.f_sm)
        d.text((30, 86), f"MELHOR: {self.fmt_time(player['best_lap'])}", fill=(192, 132, 252, 255), font=self.f_sm)

        # Setores S1 / S2 / S3
        for idx in range(3):
            sx0 = 30 + idx * 76
            sv = player["sec_times"][idx]
            col = (46, 229, 157, 255) if sv is not None else ((255, 212, 59, 255) if player["cur_sec"] == idx + 1 else (90, 102, 122, 180))
            d.rounded_rectangle((sx0, 114, sx0 + 68, 120), radius=3, fill=col)
            stxt = f"S{idx + 1} {sv:.1f}" if sv is not None else f"S{idx + 1}"
            d.text((sx0, 125), stxt, fill=(203, 213, 225, 255), font=self.f_xs)

        top3 = "  ".join(f"{i + 1}.{e['name'][:5]}" for i, e in enumerate(standings[:3]))
        d.text((30, 154), top3, fill=(226, 232, 240, 255), font=self.f_xs)

        # 2. Nome da Curva + Alertas + Câmera Ativa (Topo Centro)
        d.rounded_rectangle((435, 16, 845, 56), radius=20, fill=(10, 15, 28, 215), outline=(46, 229, 157, 175), width=2)
        d.text((640, 36), corner_name, fill=(255, 255, 255, 255), font=self.f_sm, anchor="mm")

        alert_txt, alert_col = "", (124, 212, 255, 255)
        if player["msg_t"] > 0:
            alert_txt, alert_col = player["msg"], (255, 92, 108, 255)
        elif wetness > 0.35:
            alert_txt = f"CHUVA EM INTERLAGOS ({int(wetness * 100)}%) • PNEU WET • DRS OFF (T: Clima)"
            alert_col = (124, 212, 255, 255)
        elif player["slipstream"] > 0.25:
            alert_txt, alert_col = "▲ VÁCUO ATIVO (+VELOCIDADE)", (0, 229, 255, 255)
        elif is_drs_zone and not player["drs_on"]:
            alert_txt, alert_col = ">> ZONA DRS — SEGURE ESPAÇO / SHIFT <<", (46, 229, 157, 255)
        if alert_txt:
            d.text((640, 72), alert_txt, fill=alert_col, font=self.f_xs, anchor="mm")

        cam_lbl = f"DRONE 360° ({int(drone_deg) % 360}°) • Mouse / J-L / Scroll / K" if cam_idx == 2 else CAM_MODES[cam_idx][1]
        d.rounded_rectangle((490, 88, 790, 114), radius=12, fill=(10, 15, 28, 195), outline=(56, 189, 248, 130))
        d.text((640, 101), cam_lbl, fill=(125, 211, 252, 255), font=self.f_xs, anchor="mm")

        # 3. Minimapa ao Vivo de Interlagos (Canto Superior Direito)
        d.rounded_rectangle((1058, 16, 1264, 212), radius=14, fill=(10, 15, 28, 212), outline=(255, 255, 255, 45))
        d.text((1161, 30), "INTERLAGOS • 4.309 KM", fill=(56, 189, 248, 255), font=self.f_xs, anchor="mm")
        mx0, my0, mw, mh = 1076, 46, 170, 152
        sec_cols = [(245, 204, 42, 255), (48, 178, 255, 255), (46, 224, 128, 255)]
        mp = self.track.map_points
        n_mp = len(mp)
        for i in range(n_mp):
            ax, ay, asec = mp[i]
            bx, by, _ = mp[(i + 1) % n_mp]
            d.line([(mx0 + ax * mw, my0 + ay * mh), (mx0 + bx * mw, my0 + by * mh)], fill=sec_cols[asec - 1], width=4)
        for ai in ai_list:
            idx = int((ai["s"] / TRACK_LENGTH_M) * n_mp) % n_mp
            px, py, _ = mp[idx]
            cx, cy = mx0 + px * mw, my0 + py * mh
            r, g, b = ai["dot"]
            d.ellipse((cx - 3.5, cy - 3.5, cx + 3.5, cy + 3.5), fill=(r, g, b, 255))
        pidx = int((player["s"] / TRACK_LENGTH_M) * n_mp) % n_mp
        ppx, ppy, _ = mp[pidx]
        cx, cy = mx0 + ppx * mw, my0 + ppy * mh
        d.ellipse((cx - 6, cy - 6, cx + 6, cy + 6), fill=(255, 255, 255, 255))
        d.ellipse((cx - 4, cy - 4, cx + 4, cy + 4), fill=(255, 46, 86, 255))

        # 4. Semáforo F1 5 Luzes na Largada
        if state == "COUNTDOWN":
            d.rounded_rectangle((465, 134, 815, 206), radius=16, fill=(10, 14, 24, 236), outline=(255, 255, 255, 65), width=2)
            for k in range(5):
                bx = 505 + k * 67
                on = k < lights_stage
                col = (255, 36, 56, 255) if on else (42, 22, 28, 255)
                d.ellipse((bx - 21, 149, bx + 21, 191), fill=col, outline=(255, 255, 255, 70), width=2)

        # 5. Painel de Telemetria F1 (Canto Inferior Direito)
        d.rounded_rectangle((954, 540, 1264, 704), radius=16, fill=(10, 15, 28, 222), outline=(255, 255, 255, 45))
        # 15 LEDs de RPM
        rf = max(0.0, min(1.0, (player["rpm"] - 3600.0) / 9000.0))
        for i in range(15):
            lx = 972 + i * 19
            lit = rf >= (i + 1) / 15.5
            col = (40, 48, 64, 255) if not lit else ((46, 229, 157, 255) if i < 6 else ((255, 59, 92, 255) if i < 11 else (56, 189, 248, 255)))
            d.ellipse((lx, 554, lx + 11, 565), fill=col)

        d.text((980, 574), str(player["gear"]), fill=(255, 212, 59, 255), font=self.f_xl)
        d.text((974, 626), "MANUAL (Q/E)" if player["manual"] else "AUTO (M)", fill=(148, 163, 184, 255), font=self.f_xs)
        kmh = int(round(player["speed"] * 3.6))
        d.text((1176, 574), str(kmh), fill=(255, 255, 255, 255), font=self.f_xl, anchor="ra")
        d.text((1176, 626), f"KM/H • {int(player['rpm'])} RPM", fill=(148, 163, 184, 255), font=self.f_xs, anchor="ra")

        # Pedais Acelerador (Verde) e Freio (Vermelho)
        for px0, val, col in ((1216, player["throttle"], (46, 229, 157, 255)), (1234, player["brake"], (255, 59, 92, 255))):
            d.rounded_rectangle((px0, 576, px0 + 11, 640), radius=4, fill=(32, 40, 56, 255))
            fh = int(64 * max(0.0, min(1.0, val)))
            if fh > 1:
                d.rounded_rectangle((px0, 640 - fh, px0 + 11, 640), radius=4, fill=col)

        # Barra de CHASSI %
        hp = max(0, int(round(100.0 - player["damage"])))
        hp_col = (46, 229, 157, 255) if hp > 65 else ((255, 212, 59, 255) if hp > 35 else (255, 59, 92, 255))
        d.rounded_rectangle((972, 654, 1138, 664), radius=5, fill=(32, 40, 56, 255))
        if hp > 0:
            d.rounded_rectangle((972, 654, 972 + int(166 * hp / 100.0), 664), radius=5, fill=hp_col)
        d.text((1148, 651), f"CHASSI {hp}%", fill=hp_col, font=self.f_xs)

        # Barra ERS + DRS/WET + Temperatura Pneu
        ers_col = (0, 229, 255, 255) if player["ers_on"] else (255, 212, 59, 255)
        d.rounded_rectangle((972, 676, 1110, 686), radius=5, fill=(32, 40, 56, 255))
        ew = int(138 * max(0.0, min(1.0, player["ers"] / 100.0)))
        if ew > 1:
            d.rounded_rectangle((972, 676, 972 + ew, 686), radius=5, fill=ers_col)

        drs_txt = "WET" if wetness >= 0.35 else "DRS"
        drs_bg = (14, 116, 144, 255) if wetness >= 0.35 else ((22, 163, 74, 255) if player["drs_on"] else ((56, 82, 54, 255) if is_drs_zone else (42, 48, 62, 255)))
        d.rounded_rectangle((1120, 670, 1172, 692), radius=6, fill=drs_bg)
        d.text((1146, 681), drs_txt, fill=(255, 255, 255, 255), font=self.f_xs, anchor="mm")
        d.text((1250, 681), f"{int(player['tire_temp'])}°C", fill=(203, 213, 225, 255), font=self.f_xs, anchor="rm")

        # 6. Barra de Atalhos (Inferior Esquerdo)
        d.rounded_rectangle((16, 674, 868, 704), radius=10, fill=(10, 15, 28, 195), outline=(255, 255, 255, 35))
        snd = "OFF" if muted else "ON"
        d.text((28, 689), f"W/S Acelerar/Frear • A/D Virar • ESPAÇO DRS/ERS • 1-5/C Câmera 3D • Mouse/J/L Drone • T Clima • F11/F Tela Cheia • N Som({snd}) • P Pausa",
               fill=(203, 213, 225, 255), font=self.f_xs, anchor="lm")

        # 7. Sobreposições de Pausa / Fim de Corrida
        if state == "PAUSED":
            d.rectangle((0, 0, self.w, self.h), fill=(4, 8, 18, 160))
            d.rounded_rectangle((430, 240, 850, 468), radius=20, fill=(12, 18, 34, 242), outline=(56, 189, 248, 180), width=2)
            d.text((640, 286), "CORRIDA PAUSADA", fill=(255, 255, 255, 255), font=self.f_lg, anchor="mm")
            d.text((640, 342), "P / ESC : Continuar Corrida", fill=(46, 229, 157, 255), font=self.f_md, anchor="mm")
            d.text((640, 382), "R : Reiniciar Largada", fill=(255, 212, 59, 255), font=self.f_md, anchor="mm")
            d.text((640, 422), "BACKSPACE : Voltar à Garagem 3D", fill=(203, 213, 225, 255), font=self.f_md, anchor="mm")
        elif state == "FINISHED":
            d.rectangle((0, 0, self.w, self.h), fill=(4, 8, 18, 175))
            d.rounded_rectangle((390, 175, 890, 545), radius=20, fill=(12, 18, 34, 245), outline=(255, 212, 59, 200), width=2)
            d.text((640, 222), f"FIM DE PROVA — P{pos}!", fill=(255, 212, 59, 255), font=self.f_lg, anchor="mm")
            d.text((640, 260), f"Melhor Volta: {self.fmt_time(player['best_lap'])}", fill=(192, 132, 252, 255), font=self.f_md, anchor="mm")
            for idx, e in enumerate(standings[:6]):
                col = (255, 212, 59, 255) if e["is_p"] else (226, 232, 240, 255)
                d.text((510, 300 + idx * 30), f"{idx + 1}º   {e['name']}", fill=col, font=self.f_md)
            d.text((640, 505), "ENTER: Correr Novamente   •   BACKSPACE: Garagem 3D", fill=(46, 229, 157, 255), font=self.f_sm, anchor="mm")

        update_texture_from_pil(self.tex, img)


# ==============================================================================
# 9. APLICAÇÃO PRINCIPAL 3D (PANDA3D OPENGL DESKTOP)
# ==============================================================================
class Interlagos3DSimulator(ShowBase):
    def __init__(self, headless: bool = False):
        if headless:
            loadPrcFileData("", "window-type none")
            loadPrcFileData("", "audio-library-name null")
        else:
            loadPrcFileData("", "window-title INTERLAGOS GP 3D REAL — Simulador Desktop Python (OpenGL)")
            loadPrcFileData("", "win-size 1280 720")
            loadPrcFileData("", "sync-video true")
            loadPrcFileData("", "multisamples 4")
            loadPrcFileData("", "framebuffer-multisample 1")
            loadPrcFileData("", "show-frame-rate-meter false")

        super().__init__()
        self.headless = headless
        if not headless:
            self.disableMouse()
            self.camLens.setFov(62)
            self.camLens.setNearFar(0.4, 2400.0)
            self.render.setShaderAuto()

        self.is_fullscreen = False
        self.audio = AudioEngine() if not headless else None

        # Estado do jogo
        self.state = "MENU"  # MENU, COUNTDOWN, RACING, PAUSED, FINISHED
        self.selected_car = 0
        self.total_laps = 3
        self.weather_mode = "CHUVA"  # CHUVA, DINAMICO, SECO
        self.wetness = 0.85
        self.lightning_t = 0.0
        self.next_lightning = 7.5
        self.hit_flash = 0.0
        self.cam_idx = 0
        self.drone_angle = 0.65
        self.drone_dist = 11.5
        self.drone_auto = True
        self.menu_angle = 0.65
        self.mouse_dragging = False
        self.last_mouse_x = 0.0
        self.lights_stage = 0
        self.lights_timer = 0.0
        self.race_time = 0.0
        self.slowmo_t = 0.0
        self.hud_accum = 0.0

        self.keys: Dict[str, bool] = {}
        self.player: dict = {}
        self.ai_list: List[dict] = []
        self.player_rig: Optional[CarRig3D] = None
        self.ai_rigs: List[CarRig3D] = []
        self.f1_bulbs: List[NodePath] = []

        # Constrói circuito, luzes, mundo 3D, chuva, partículas e HUD
        self.track = InterlagosTrack(n_samples=960)
        self._init_assets()
        self._init_lighting()
        self._build_world()
        self.rain3d = Rain3DSystem(self.render, count=680)
        self.particles = Particle3DPool(self.render, self.assets["puff_tex"], size=96)
        self.hud = BroadcastHUD(self, self.track) if not headless else None

        self._setup_grid()
        if not headless:
            self._bind_controls()
            self.hud.draw_menu(self.selected_car, self.weather_mode, self.total_laps, self.is_fullscreen)
            self.taskMgr.add(self._update_task, "main_sim_loop")

    def _init_assets(self) -> None:
        self.assets = {
            "asphalt_tex": make_asphalt_texture(),
            "shadow_tex": make_shadow_texture(),
            "puff_tex": make_puff_texture(),
            "wraps": {k: make_wrap_texture(k) for k in ("nebula", "senna", "divo", "nevera")},
            "mat_tire": make_material((0.08, 0.09, 0.12), shininess=8.0, spec=0.14),
            "mat_rim_silver": make_material((0.84, 0.88, 0.94), shininess=96.0, spec=0.95),
            "mat_rim_dark": make_material((0.18, 0.20, 0.25), shininess=72.0, spec=0.75),
            "mat_rim_purple": make_material((0.62, 0.20, 0.98), shininess=96.0, spec=0.95),
            "mat_glass": make_material((0.06, 0.12, 0.22), shininess=110.0, spec=1.0),
            "mat_carbon": make_material((0.11, 0.13, 0.17), shininess=38.0, spec=0.45),
            "mat_purple": make_material((0.60, 0.18, 0.98), shininess=64.0, spec=0.80),
        }

    def _init_lighting(self) -> None:
        self.amb_light = AmbientLight("ambient")
        self.amb_light.setColor(LColor(0.46, 0.50, 0.58, 1.0))
        self.amb_np = self.render.attachNewNode(self.amb_light)
        self.render.setLight(self.amb_np)

        self.sun_light = DirectionalLight("sun")
        self.sun_light.setColor(LColor(0.95, 0.93, 0.88, 1.0))
        self.sun_np = self.render.attachNewNode(self.sun_light)
        self.sun_np.setHpr(35, -52, 0)
        self.render.setLight(self.sun_np)

        # Luz traseira suave de preenchimento (rim light) para destacar a lataria na chuva
        fill = DirectionalLight("fill")
        fill.setColor(LColor(0.28, 0.34, 0.44, 1.0))
        fill_np = self.render.attachNewNode(fill)
        fill_np.setHpr(-140, -25, 0)
        self.render.setLight(fill_np)

        self.fog = Fog("interlagos_fog")
        self.fog.setColor(0.24, 0.28, 0.35)
        self.fog.setLinearRange(90.0, 560.0)
        self.render.setFog(self.fog)

    def _build_world(self) -> None:
        self.world = self.render.attachNewNode("interlagos_world")

        # 1. Taludes verdes + vale base profundo (sem cruzar trechos mais baixos!)
        grass_mat = make_material((0.18, 0.44, 0.20), shininess=4.0, spec=0.05)
        for side in (-1, 1):
            emb = build_embankment_side(self.track, side, ROAD_HALF_W + 4.2, ROAD_HALF_W + 28.0, -0.08, -7.0, f"emb_{side}")
            emb.setMaterial(grass_mat)
            emb.reparentTo(self.world)

        cm = CardMaker("valley_floor")
        cm.setFrame(-2400, 2400, -2400, 2400)
        floor = self.world.attachNewNode(cm.generate())
        floor.setP(-90)
        floor.setZ(-6.0)
        floor.setMaterial(make_material((0.14, 0.36, 0.16), shininess=2.0, spec=0.03))

        # 2. Área de escape + Pista oficial de Interlagos com zebras verde/amarelo/branco
        runoff = build_closed_ribbon(self.track, ROAD_HALF_W + 4.6, -0.06, 18.0, "runoff")
        runoff.setMaterial(make_material((0.32, 0.34, 0.38), shininess=10.0, spec=0.20))
        runoff.reparentTo(self.world)

        self.road_mat = make_material((1.0, 1.0, 1.0), shininess=56.0, spec=0.75)
        road = build_closed_ribbon(self.track, ROAD_HALF_W, 0.0, 14.0, "interlagos_road")
        road.setTexture(self.assets["asphalt_tex"])
        road.setMaterial(self.road_mat)
        road.reparentTo(self.world)

        # 3. Muretas FIA contínuas 3D
        build_barrier_walls(self.track, self.world)

        # 4. Pórtico F1 de Largada/Chegada com 5 luzes 3D reais (em s = 88, à frente de todo o grid!)
        gantry = self.world.attachNewNode("f1_gantry")
        post_mat = make_material((0.84, 0.87, 0.91), 24, 0.4)
        for sx in (-ROAD_HALF_W - 2.2, ROAD_HALF_W + 2.2):
            post = make_box_node(0.85, 0.85, 7.8, "gpost")
            post.setPos(sx, 0, 3.9)
            post.setMaterial(post_mat)
            post.reparentTo(gantry)
        bar = make_box_node((ROAD_HALF_W + 2.6) * 2, 0.95, 1.85, "gbar")
        bar.setPos(0, 0, 7.1)
        bar.setMaterial(make_material((0.08, 0.12, 0.22), 24, 0.3))
        bar.reparentTo(gantry)
        trim = make_box_node((ROAD_HALF_W + 2.6) * 2, 1.02, 0.36, "gtrim")
        trim.setPos(0, 0, 6.2)
        trim.setColor(0.09, 0.65, 0.29, 1.0)
        trim.setLightOff()
        trim.reparentTo(gantry)

        self.f1_bulbs = []
        for k in range(5):
            bulb = make_box_node(0.62, 0.40, 0.62, f"bulb_{k}")
            bulb.setPos((k - 2) * 1.9, -0.45, 5.55)
            bulb.setColor(0.24, 0.06, 0.08, 1.0)
            bulb.setLightOff()
            bulb.reparentTo(gantry)
            self.f1_bulbs.append(bulb)
        gantry.setMat(track_matrix(self.track.sample(88.0), 0.0, 0.0))

        # 5. Prédio dos Boxes (Reta dos Boxes, lado esquerdo, fora da mureta!)
        pit_mat = make_material((0.82, 0.85, 0.89), 18, 0.3)
        gar_mat = make_material((0.11, 0.14, 0.20), 12, 0.2)
        grn_mat = make_material((0.09, 0.58, 0.30), 20, 0.3)
        for s in range(0, int(TRACK_LENGTH_M), 26):
            u = s / TRACK_LENGTH_M
            if u < 0.085 or u > 0.965:
                sp = self.track.sample(float(s))
                pit = self.world.attachNewNode(f"pit_{s}")
                b = make_box_node(12.0, 22.0, 7.5, "pb")
                b.setPos(0, 0, 3.75)
                b.setMaterial(pit_mat)
                b.reparentTo(pit)
                door = make_box_node(0.45, 18.0, 3.8, "pd")
                door.setPos(6.05, 0, 1.9)
                door.setMaterial(gar_mat)
                door.reparentTo(pit)
                tr = make_box_node(12.3, 22.2, 1.1, "pt")
                tr.setPos(0, 0, 7.4)
                tr.setMaterial(grn_mat)
                tr.reparentTo(pit)
                pit.setMat(track_matrix(sp, -(ROAD_HALF_W + 14.5), 0.0))

        # 6. Arquibancadas de Interlagos (Reta dos Boxes, S do Senna, Subida dos Boxes)
        gs_mat = make_material((0.24, 0.27, 0.34), 14, 0.2)
        roof_mat = make_material((0.88, 0.91, 0.95), 24, 0.35)
        cy_mat = make_material((0.94, 0.78, 0.14), 10, 0.15)
        cg_mat = make_material((0.14, 0.62, 0.34), 10, 0.15)
        for s in range(0, int(TRACK_LENGTH_M), 38):
            u = s / TRACK_LENGTH_M
            if u < 0.16 or u > 0.87:
                side = -1 if (0.87 < u < 0.955) else 1
                sp = self.track.sample(float(s))
                gs = self.world.attachNewNode(f"gs_{s}")
                base = make_box_node(14.0, 32.0, 9.5, "gsb")
                base.setPos(0, 0, 4.75)
                base.setMaterial(gs_mat)
                base.reparentTo(gs)
                roof = make_box_node(16.0, 34.0, 0.9, "gsr")
                roof.setPos(0, 0, 10.2)
                roof.setMaterial(roof_mat)
                roof.reparentTo(gs)
                for r in range(4):
                    tier = make_box_node(0.55, 29.0, 1.1, "gst")
                    tier.setPos(-side * 7.1, 0, 2.0 + r * 1.8)
                    tier.setMaterial(cy_mat if r % 2 == 0 else cg_mat)
                    tier.reparentTo(gs)
                gs.setMat(track_matrix(sp, side * (ROAD_HALF_W + 17.5), 0.0))

        # 7. Placas de frenagem 150 / 100 / 50
        b_tex = {lbl: make_board_texture(lbl) for lbl in ("150", "100", "50")}
        for bu in (0.085, 0.372, 0.682, 0.822):
            base_s = bu * TRACK_LENGTH_M
            for lbl, dist in (("150", 150.0), ("100", 100.0), ("50", 50.0)):
                sp = self.track.sample(base_s - dist)
                for side in (-1, 1):
                    brd = make_box_node(1.6, 0.18, 1.2, f"brd_{lbl}")
                    brd.setTexture(b_tex[lbl])
                    brd.setLightOff()
                    brd.setMat(track_matrix(sp, side * (ROAD_HALF_W + 3.2), 1.45))
                    brd.reparentTo(self.world)

        # 8. Árvores 3D de Interlagos (verificadas para NUNCA cair sobre a pista!)
        tr_mat = make_material((0.36, 0.24, 0.14), 6, 0.08)
        cr_mat = make_material((0.14, 0.42, 0.18), 8, 0.10)
        trees_root = self.world.attachNewNode("trees_root")
        for i in range(190):
            s = (i / 190.0) * TRACK_LENGTH_M
            sp = self.track.sample(s)
            side = -1 if i % 2 == 0 else 1
            dist = ROAD_HALF_W + 21.0 + ((i * 19) % 34)
            pos = sp.pos + sp.right * (side * dist)
            if not self.track.is_clear_of_track(pos.x, pos.y, ROAD_HALF_W + 13.5):
                continue
            sc = 0.85 + ((i * 7) % 10) * 0.075
            tn = trees_root.attachNewNode(f"tree_{i}")
            trunk = make_cylinder_z_node(0.68, 0.40, 6.2, 6, "trunk")
            trunk.setMaterial(tr_mat)
            trunk.reparentTo(tn)
            crown1 = make_cylinder_z_node(3.4, 1.8, 4.4, 7, "cr1")
            crown1.setZ(5.2)
            crown1.setMaterial(cr_mat)
            crown1.reparentTo(tn)
            crown2 = make_cylinder_z_node(2.4, 0.3, 3.6, 7, "cr2")
            crown2.setZ(9.2)
            crown2.setMaterial(cr_mat)
            crown2.reparentTo(tn)
            tn.setPos(pos.x, pos.y, pos.z - 0.6)
            tn.setScale(sc)
        trees_root.flattenStrong()  # Junta todas as árvores em poucos draw calls GPU = 60+ FPS!

        # 9. Skyline distante de São Paulo
        sky_root = self.world.attachNewNode("sp_skyline")
        bld_mat = make_material((0.28, 0.32, 0.40), 10, 0.15)
        for i in range(72):
            ang = (i / 72.0) * math.tau
            rad = 1150.0 + ((i * 47) % 340)
            h = 48.0 + ((i * 31) % 115)
            w = 24.0 + ((i * 13) % 28)
            bld = make_box_node(w, w, h, f"bld_{i}")
            bld.setPos(math.cos(ang) * rad, math.sin(ang) * rad, h * 0.5 - 6.0)
            bld.setH(math.degrees(ang))
            bld.setMaterial(bld_mat)
            bld.reparentTo(sky_root)
        sky_root.flattenStrong()

    def _setup_grid(self) -> None:
        if self.player_rig is not None:
            self.player_rig.root.removeNode()
        for r in self.ai_rigs:
            r.root.removeNode()
        self.ai_rigs = []
        self.ai_list = []

        self.player_rig = CarRig3D(self.selected_car, self.assets, self.render)
        self.player = {
            "s": 6.0, "lane_x": -2.4, "speed": 0.0, "lat_vel": 0.0, "steer": 0.0, "slip": 0.0,
            "gear": 1, "manual": False, "rpm": 3400.0, "throttle": 0.0, "brake": 0.0,
            "ers": 100.0, "ers_on": False, "drs_on": False, "slipstream": 0.0,
            "tire_temp": 78.0, "damage": 0.0, "spin_deg": 0.0, "spin_vel": 0.0, "hit_cd": 0.0,
            "backfire": 0.0, "shake": 0.0, "lap": 1, "lap_time": 0.0, "best_lap": None,
            "cur_sec": 1, "sec_start": 0.0, "sec_times": [None, None, None], "total_dist": 0.0,
            "msg": "", "msg_t": 0.0,
        }
        self.player_rig.update_visual(self.track.sample(self.player["s"]), self.player["lane_x"], 0, 0, 0, False, False, False, False, 0.0)

        for idx, rd in enumerate(AI_ROSTER):
            rig = CarRig3D(rd["car_id"], self.assets, self.render)
            self.ai_rigs.append(rig)
            row = idx // 2
            start_s = 18.0 + (4 - row) * 14.0 + (idx % 2) * 5.5
            start_x = -2.8 if idx % 2 == 0 else 2.8
            ai = {
                "name": rd["name"], "dot": rd["dot"], "skill": rd["skill"], "rig": rig,
                "s": start_s, "lane_x": start_x, "target_x": start_x, "speed": 0.0, "lat_vel": 0.0,
                "braking": False, "spin_deg": 0.0, "spin_vel": 0.0, "spin_timer": 0.0,
                "total_dist": start_s - 6.0, "lane_timer": 0.4 + idx * 0.2,
            }
            self.ai_list.append(ai)
            rig.update_visual(self.track.sample(start_s), start_x, 0, 0, 0, False, False, False, False, 0.0)

        self.wetness = 0.85 if self.weather_mode == "CHUVA" else (0.15 if self.weather_mode == "DINAMICO" else 0.0)
        self.race_time = 0.0
        self.slowmo_t = 0.0
        self.hit_flash = 0.0
        self._set_f1_bulbs(0)

    def _set_f1_bulbs(self, n_on: int) -> None:
        for i, b in enumerate(self.f1_bulbs):
            if i < n_on:
                b.setColor(1.0, 0.14, 0.18, 1.0)
            else:
                b.setColor(0.24, 0.06, 0.08, 1.0)

    def _bind_controls(self) -> None:
        held_keys = ["w", "s", "a", "d", "arrow_up", "arrow_down", "arrow_left", "arrow_right",
                     "space", "lshift", "rshift", "j", "l"]
        for k in held_keys:
            self.keys[k] = False
            self.accept(k, self._on_key_down, [k])
            self.accept(f"{k}-up", self._on_key_up, [k])

        self.accept("enter", self._on_enter)
        self.accept("backspace", self._on_backspace)
        self.accept("r", self._on_restart)
        self.accept("p", self._on_pause_toggle)
        self.accept("escape", self._on_pause_toggle)
        self.accept("t", self._cycle_weather)
        self.accept("c", self._cycle_camera)
        self.accept("k", self._toggle_drone_auto)
        self.accept("m", self._toggle_manual)
        self.accept("q", self._shift_down)
        self.accept("e", self._shift_up)
        self.accept("n", self._toggle_mute)
        self.accept("f", self.toggle_fullscreen)
        self.accept("f11", self.toggle_fullscreen)
        for d in range(1, 6):
            self.accept(str(d), self._set_cam, [d - 1])

        # Controle do Drone 360° e Showroom 3D com Mouse (arrastar + scroll zoom)
        self.accept("mouse1", self._on_mouse_down)
        self.accept("mouse1-up", self._on_mouse_up)
        self.accept("wheel_up", self._on_wheel, [-1.1])
        self.accept("wheel_down", self._on_wheel, [1.1])

    def _on_key_down(self, k: str) -> None:
        self.keys[k] = True
        if self.state == "MENU":
            if k in ("a", "arrow_left"):
                self.selected_car = (self.selected_car - 1) % len(CAR_SPECS)
                self._setup_grid()
                self._refresh_menu_hud()
            elif k in ("d", "arrow_right"):
                self.selected_car = (self.selected_car + 1) % len(CAR_SPECS)
                self._setup_grid()
                self._refresh_menu_hud()
            elif k == "l":
                self.total_laps = 5 if self.total_laps == 3 else (0 if self.total_laps == 5 else 3)
                self._refresh_menu_hud()
            elif k == "space":
                self.start_race()

    def _on_key_up(self, k: str) -> None:
        self.keys[k] = False

    def _on_enter(self) -> None:
        if self.state in ("MENU", "FINISHED"):
            self.start_race()

    def _on_backspace(self) -> None:
        if self.state in ("PAUSED", "FINISHED"):
            self.open_menu()

    def _on_restart(self) -> None:
        if self.state in ("PAUSED", "FINISHED"):
            self.start_race()

    def _on_pause_toggle(self) -> None:
        if self.state == "RACING":
            self.state = "PAUSED"
            if self.audio:
                self.audio.update(3400, 0, 0, 0, False)
            self._refresh_race_hud()
        elif self.state == "PAUSED":
            self.state = "RACING"
        elif self.state == "MENU":
            self.userExit()

    def _cycle_weather(self) -> None:
        ord_w = ("CHUVA", "DINAMICO", "SECO")
        self.weather_mode = ord_w[(ord_w.index(self.weather_mode) + 1) % 3]
        self.wetness = 0.85 if self.weather_mode == "CHUVA" else (0.0 if self.weather_mode == "SECO" else 0.25)
        if self.state == "MENU":
            self._refresh_menu_hud()

    def _cycle_camera(self) -> None:
        self.cam_idx = (self.cam_idx + 1) % len(CAM_MODES)

    def _set_cam(self, idx: int) -> None:
        self.cam_idx = idx

    def _toggle_drone_auto(self) -> None:
        self.drone_auto = not self.drone_auto

    def _toggle_manual(self) -> None:
        self.player["manual"] = not self.player["manual"]

    def _shift_up(self) -> None:
        if self.player["manual"] and self.player["gear"] < 7:
            self.player["gear"] += 1

    def _shift_down(self) -> None:
        if self.player["manual"] and self.player["gear"] > 1:
            self.player["gear"] -= 1
            self.player["backfire"] = 0.14

    def _toggle_mute(self) -> None:
        if self.audio:
            self.audio.muted = not self.audio.muted

    def toggle_fullscreen(self) -> None:
        if self.headless:
            return
        self.is_fullscreen = not self.is_fullscreen
        props = WindowProperties()
        if self.is_fullscreen:
            pw = self.pipe.getDisplayWidth()
            ph = self.pipe.getDisplayHeight()
            props.setFullscreen(True)
            props.setSize(pw, ph)
        else:
            props.setFullscreen(False)
            props.setSize(1280, 720)
        self.win.requestProperties(props)
        if self.state == "MENU":
            self._refresh_menu_hud()

    def _on_mouse_down(self) -> None:
        if self.mouseWatcherNode.hasMouse():
            self.mouse_dragging = True
            self.last_mouse_x = self.mouseWatcherNode.getMouseX()

    def _on_mouse_up(self) -> None:
        self.mouse_dragging = False

    def _on_wheel(self, delta: float) -> None:
        if self.cam_idx == 2:
            self.drone_dist = max(6.2, min(20.0, self.drone_dist + delta))

    def _refresh_menu_hud(self) -> None:
        if self.hud:
            self.hud.draw_menu(self.selected_car, self.weather_mode, self.total_laps, self.is_fullscreen)

    def open_menu(self) -> None:
        self.state = "MENU"
        if self.audio:
            self.audio.update(3400, 0, 0, 0, False)
        self._setup_grid()
        self._refresh_menu_hud()

    def start_race(self) -> None:
        self._setup_grid()
        self.state = "COUNTDOWN"
        self.lights_stage = 0
        self.lights_timer = 0.50
        self._refresh_race_hud()

    def _get_standings(self) -> List[dict]:
        arr = [{"name": "VOCÊ", "dist": self.player["total_dist"], "is_p": True}]
        for ai in self.ai_list:
            arr.append({"name": ai["name"], "dist": ai["total_dist"], "is_p": False})
        arr.sort(key=lambda x: x["dist"], reverse=True)
        return arr

    @staticmethod
    def _gear_tops(spec: dict) -> List[float]:
        vm = spec["top"] / 3.6
        return [0.0, vm * 0.27, vm * 0.41, vm * 0.55, vm * 0.69, vm * 0.82, vm * 0.93, vm * 1.04]

    def _update_weather(self, dt: float) -> None:
        if self.weather_mode == "CHUVA":
            tgt = 0.88
        elif self.weather_mode == "SECO":
            tgt = 0.0
        else:
            tgt = max(0.0, min(1.0, 0.5 + 0.5 * math.sin(self.race_time * 0.055 - 0.8)))
        self.wetness += (tgt - self.wetness) * min(1.0, dt * 0.6)

        w = self.wetness
        sky_r = 0.36 * (1 - w) + 0.22 * w
        sky_g = 0.63 * (1 - w) + 0.26 * w
        sky_b = 0.90 * (1 - w) + 0.33 * w
        if not self.headless:
            self.setBackgroundColor(sky_r, sky_g, sky_b, 1.0)
        self.fog.setColor(sky_r, sky_g, sky_b)
        self.fog.setLinearRange(85.0, 700.0 - w * 260.0)

        # Brilho espelhado suave do asfalto molhado + iluminação atmosférica
        self.road_mat.setShininess(14.0 + w * 46.0)
        sp_v = 0.10 + w * 0.34
        self.road_mat.setSpecular(LColor(sp_v, sp_v, sp_v, 1.0))
        sun_i = 1.05 - w * 0.48
        self.sun_light.setColor(LColor(sun_i, sun_i * 0.98, sun_i * 0.94, 1.0))
        amb_i = 0.52 - w * 0.14
        self.amb_light.setColor(LColor(amb_i * 0.92, amb_i * 0.96, amb_i * 1.06, 1.0))

        # Relâmpagos na chuva forte
        if w > 0.68:
            self.next_lightning -= dt
            if self.next_lightning <= 0.0:
                self.lightning_t = 0.22
                self.next_lightning = random.uniform(6.0, 15.0)
        if self.lightning_t > 0.0:
            self.lightning_t = max(0.0, self.lightning_t - dt)
        if self.hit_flash > 0.0:
            self.hit_flash = max(0.0, self.hit_flash - dt * 3.8)

        cam_pos = self.camera.getPos() if not self.headless else self.player_rig.root.getPos()
        self.rain3d.update(dt, cam_pos, w)

    def step_simulation(self, dt: float) -> None:
        p = self.player
        spec = CAR_SPECS[self.selected_car]
        g_tops = self._gear_tops(spec)
        sp = self.track.sample(p["s"])

        want_gas = 1.0 if (self.keys.get("w") or self.keys.get("arrow_up")) else 0.0
        want_brk = 1.0 if (self.keys.get("s") or self.keys.get("arrow_down")) else 0.0
        want_str = (1.0 if (self.keys.get("d") or self.keys.get("arrow_right")) else 0.0) - (
            1.0 if (self.keys.get("a") or self.keys.get("arrow_left")) else 0.0
        )
        want_boost = bool(self.keys.get("space") or self.keys.get("lshift") or self.keys.get("rshift"))

        p["throttle"] += (want_gas - p["throttle"]) * min(1.0, dt * 10.0)
        p["brake"] += (want_brk - p["brake"]) * min(1.0, dt * 12.0)
        p["steer"] += (want_str - p["steer"]) * min(1.0, dt * (7.0 if want_str else 10.0))

        abs_x = abs(p["lane_x"])
        on_curb = (ROAD_HALF_W - 0.8) < abs_x <= (ROAD_HALF_W + 1.2)
        off_track = abs_x > (ROAD_HALF_W + 1.2)

        # Vácuo (Slipstream)
        p["slipstream"] = 0.0
        for ai in self.ai_list:
            dz = (ai["s"] - p["s"]) % TRACK_LENGTH_M
            if 6.0 < dz < 48.0 and abs(ai["lane_x"] - p["lane_x"]) < 2.4 and p["speed"] > 32.0:
                p["slipstream"] = max(p["slipstream"], 1.0 - dz / 48.0)

        p["drs_on"] = sp.drs and self.wetness < 0.35 and want_boost and p["brake"] < 0.1 and p["speed"] > 34.0
        if want_boost and p["ers"] > 2.0 and p["throttle"] > 0.2:
            p["ers_on"] = True
            p["ers"] = max(0.0, p["ers"] - 22.0 * dt)
        else:
            p["ers_on"] = False
            p["ers"] = min(100.0, p["ers"] + (2.5 + (22.0 * p["brake"] if p["speed"] > 18.0 else 0.0)) * dt)

        dmg_perf = 1.0 - (p["damage"] / 100.0) * 0.26
        wet_grip = 1.0 - self.wetness * (0.34 if on_curb else 0.20)
        surf_grip = (0.56 if off_track else (0.90 if on_curb else 1.0)) * wet_grip
        total_grip = spec["grip"] * surf_grip * (1.0 - (p["damage"] / 100.0) * 0.20)

        if not p["manual"]:
            if p["gear"] < 7 and p["speed"] > g_tops[p["gear"]] * 0.94:
                p["gear"] += 1
            elif p["gear"] > 1 and p["speed"] < g_tops[p["gear"] - 1] * 0.78:
                p["gear"] -= 1
                p["backfire"] = 0.14

        vmax = (spec["top"] / 3.6) * dmg_perf * (
            1.0 + (0.075 if p["drs_on"] else 0.0) + (0.055 if p["ers_on"] else 0.0) + p["slipstream"] * 0.05
        )
        torque = max(0.32, 1.38 - 0.52 * (p["gear"] / 7.0)) * (1.2 if p["ers_on"] else 1.0) * (
            0.15 if p["speed"] > g_tops[p["gear"]] * 1.02 else 1.0
        )
        accel_f = p["throttle"] * 21.0 * spec["accel"] * dmg_perf * torque * (0.7 if off_track else 1.0)
        brake_f = p["brake"] * (35.0 + 0.18 * p["speed"]) * spec["brake"] * surf_grip
        drag_f = 0.00142 * (0.78 if p["drs_on"] else 1.0) * (1.0 - 0.25 * p["slipstream"]) * p["speed"] * p["speed"]
        roll_f = (18.0 if off_track else (1.3 + self.wetness * 1.8)) + abs(p["spin_deg"]) * 0.24
        slope_f = -sp.slope * 18.0

        p["speed"] = max(0.0, min(vmax, p["speed"] + (accel_f - brake_f - drag_f - roll_f + slope_f) * dt))

        # Dinâmica lateral + contra-esterço
        sn = p["speed"] / 88.0
        centrif = -sp.curv * sn * sn * 11.5
        steer_auth = p["steer"] * (14.5 + 4.5 * min(1.0, sn)) * total_grip
        p["lat_vel"] += ((steer_auth + centrif) - p["lat_vel"]) * min(1.0, dt * 7.8 * total_grip)
        p["lane_x"] += p["lat_vel"] * dt * (0.45 + 0.65 * min(1.0, p["speed"] / 24.0))

        if abs(p["spin_vel"]) > 1.5 or abs(p["spin_deg"]) > 0.8:
            p["spin_vel"] -= p["steer"] * 155.0 * dt
            p["spin_deg"] += p["spin_vel"] * dt
            p["spin_vel"] *= max(0.0, 1.0 - 3.6 * dt)
            p["spin_deg"] *= max(0.0, 1.0 - 4.2 * dt)
            p["spin_deg"] = max(-62.0, min(62.0, p["spin_deg"]))
        else:
            p["spin_deg"] = 0.0
            p["spin_vel"] = 0.0

        p["slip"] = min(1.0, max(
            0.0,
            (abs(centrif) * 0.06 + abs(p["steer"]) * sn * 0.28) / max(0.4, total_grip)
            - 0.28 + (0.45 if (p["brake"] > 0.75 and p["speed"] > 40.0) else 0.0),
        ))
        p["tire_temp"] = max(58.0, min(122.0, p["tire_temp"] + (
            p["slip"] * 22.0 + p["brake"] * 7.0 - (p["tire_temp"] - (74.0 - self.wetness * 18.0)) * (0.18 + self.wetness * 0.2)
        ) * dt))

        # Colisão com a mureta lateral 3D
        wall_lim = ROAD_HALF_W + 3.5
        if abs(p["lane_x"]) > wall_lim:
            sd = 1.0 if p["lane_x"] > 0 else -1.0
            p["lane_x"] = sd * (wall_lim - 0.25)
            w_imp = abs(p["lat_vel"]) * 3.5 + p["speed"] * 0.35
            if p["hit_cd"] <= 0.0 and w_imp > 16.0:
                dmg = min(20.0, w_imp * 0.22)
                p["damage"] = min(100.0, p["damage"] + dmg)
                p["hit_cd"] = 0.45
                p["shake"] = 0.55
                p["spin_vel"] += -sd * 110.0
                p["msg"] = f"IMPACTO NA BARREIRA! (-{int(round(dmg))}% CHASSI)"
                p["msg_t"] = 1.6
                self.hit_flash = 0.55
                if self.audio:
                    self.audio.play_crash(False)
                self.particles.spawn(self.player_rig.root.getPos() + Vec3(0, 0, 0.7), (1.0, 0.80, 0.20), 10, 12.0, 18.0, 0.45, 0.8)
            p["speed"] *= 0.82
            p["lat_vel"] = -sd * max(4.0, abs(p["lat_vel"]) * 0.55)

        if p["hit_cd"] > 0.0:
            p["hit_cd"] -= dt
        if p["backfire"] > 0.0:
            p["backfire"] -= dt
        if p["shake"] > 0.0:
            p["shake"] = max(0.0, p["shake"] - dt * 1.8)
        if p["msg_t"] > 0.0:
            p["msg_t"] -= dt

        # Reparo nos boxes (lado esquerdo da Reta dos Boxes)
        u_trk = p["s"] / TRACK_LENGTH_M
        if p["damage"] > 0.0 and (u_trk < 0.06 or u_trk > 0.96) and p["lane_x"] < -3.5:
            p["damage"] = max(0.0, p["damage"] - 26.0 * dt)

        g_lo, g_hi = g_tops[p["gear"] - 1] * 0.65, g_tops[p["gear"]]
        frac = max(0.0, min(1.06, (p["speed"] - g_lo) / max(1.0, g_hi - g_lo)))
        p["rpm"] += ((3600.0 + frac * 9100.0) - p["rpm"]) * min(1.0, dt * 14.0)

        prev_s = p["s"]
        ds = p["speed"] * dt
        p["s"] = (p["s"] + ds) % TRACK_LENGTH_M
        p["total_dist"] += ds
        p["lap_time"] += dt

        new_sp = self.track.sample(p["s"])
        if new_sp.sector != p["cur_sec"]:
            if p["cur_sec"] in (1, 2) and new_sp.sector == p["cur_sec"] + 1:
                p["sec_times"][p["cur_sec"] - 1] = p["lap_time"] - p["sec_start"]
                p["sec_start"] = p["lap_time"]
            p["cur_sec"] = new_sp.sector

        if prev_s > TRACK_LENGTH_M * 0.85 and p["s"] < TRACK_LENGTH_M * 0.15:
            p["sec_times"][2] = p["lap_time"] - p["sec_start"]
            if p["lap_time"] > 25.0:
                if p["best_lap"] is None or p["lap_time"] < p["best_lap"]:
                    p["best_lap"] = p["lap_time"]
                p["lap"] += 1
                p["lap_time"] = 0.0
                p["sec_start"] = 0.0
                if self.total_laps > 0 and p["lap"] > self.total_laps:
                    self.state = "FINISHED"
                    if self.audio:
                        self.audio.update(3400, 0, 0, 0, False)
                        self.audio.play_beep(True)

        rain_blink = self.wetness > 0.22 and (int(self.race_time * 6.0) % 2 == 0)
        self.player_rig.update_visual(
            new_sp, p["lane_x"], p["steer"], p["spin_deg"], p["speed"],
            p["brake"] > 0.15, p["drs_on"], p["ers_on"] or p["backfire"] > 0.0, rain_blink, dt,
        )

        # Spray d'água 3D suave atrás dos pneus traseiros + fumaça de motor danificado
        if p["speed"] > 18.0 and self.wetness > 0.25 and random.random() < 0.65:
            rear_p = self.player_rig.root.getPos() - new_sp.fwd * 2.3 + new_sp.up * 0.45
            self.particles.spawn(rear_p, (0.82, 0.90, 0.98), 2, 2.8, 1.8, 0.36, 1.45)
        if p["damage"] > 55.0 and random.random() < 0.32:
            self.particles.spawn(self.player_rig.root.getPos() + Vec3(0, 0, 0.9), (0.24, 0.26, 0.30), 1, 2.5, -3.0, 0.55, 1.8)

        # Atualiza IA e Colisões 3D Reais
        for idx, ai in enumerate(self.ai_list):
            if ai["spin_timer"] > 0.0:
                ai["spin_timer"] -= dt
                ai["spin_deg"] += ai["spin_vel"] * dt
                ai["spin_vel"] *= max(0.0, 1.0 - 2.6 * dt)
                ai["lane_x"] = max(-wall_lim + 0.5, min(wall_lim - 0.5, ai["lane_x"] + ai["lat_vel"] * dt))
                ai["lat_vel"] *= max(0.0, 1.0 - 3.2 * dt)
                ai["speed"] = max(8.0, ai["speed"] - 20.0 * dt)
                ai["braking"] = True
                if random.random() < 0.42:
                    self.particles.spawn(ai["rig"].root.getPos() + Vec3(0, 0, 0.5), (0.88, 0.90, 0.94), 1, 4.0, 2.0, 0.42, 2.0)
            else:
                # Normaliza retorno suave do giro para 0° (nunca fica travado de lado!)
                ai["spin_deg"] = ((ai["spin_deg"] + 180.0) % 360.0) - 180.0
                ai["spin_deg"] *= max(0.0, 1.0 - 7.0 * dt)
                sf = self.track.sample(ai["s"])
                max_c = 0.0
                for look in (15.0, 45.0, 80.0, 120.0, 150.0):
                    max_c = max(max_c, abs(self.track.sample(ai["s"] + look).curv))
                wet_p = 1.0 - self.wetness * 0.13
                base_top = 88.0 * ai["skill"] * wet_p * (1.045 if (sf.drs and self.wetness < 0.35) else 1.0)
                corn_lim = max(28.0, (96.0 - max_c * (36.0 + self.wetness * 10.0)) * wet_p) * ai["skill"]
                diff = p["total_dist"] - ai["total_dist"]
                rub = 1.055 if diff > 160.0 else (0.945 if diff < -220.0 else 1.0)
                tgt = min(base_top, corn_lim) * rub
                if ai["speed"] > tgt + 2.5:
                    ai["braking"] = True
                    ai["speed"] = max(tgt, ai["speed"] - 28.0 * dt)
                else:
                    ai["braking"] = False
                    ai["speed"] = min(tgt, ai["speed"] + 17.5 * ai["skill"] * dt)

                ai["lane_timer"] -= dt
                if ai["lane_timer"] <= 0.0:
                    ai["lane_timer"] = 0.5 + random.random() * 0.6
                    ai["target_x"] = max(-ROAD_HALF_W + 2.0, min(ROAD_HALF_W - 2.0, sf.curv * 4.5 + ((idx % 3) - 1) * 2.2))
                ai["lane_x"] += (ai["target_x"] - ai["lane_x"]) * min(1.0, dt * 3.0)

            ads = ai["speed"] * dt
            ai["s"] = (ai["s"] + ads) % TRACK_LENGTH_M
            ai["total_dist"] += ads
            ai_sp = self.track.sample(ai["s"])
            ai["rig"].update_visual(
                ai_sp, ai["lane_x"], 0.0, ai["spin_deg"], ai["speed"],
                ai["braking"], ai_sp.drs and self.wetness < 0.35, False, rain_blink, dt,
            )
            if self.wetness > 0.32 and ai["speed"] > 20.0 and random.random() < 0.22:
                self.particles.spawn(ai["rig"].root.getPos() + Vec3(0, 0, 0.5), (0.84, 0.90, 0.96), 1, 3.8, 2.0, 0.30, 1.8)

            # Colisão 3D real carro-a-carro!
            dz = ai["s"] - p["s"]
            if dz > TRACK_LENGTH_M * 0.5:
                dz -= TRACK_LENGTH_M
            elif dz < -TRACK_LENGTH_M * 0.5:
                dz += TRACK_LENGTH_M
            if abs(dz) < 4.6 and abs(ai["lane_x"] - p["lane_x"]) < 2.2:
                push = 1.0 if p["lane_x"] >= ai["lane_x"] else -1.0
                p["lane_x"] += push * 0.35
                ai["lane_x"] -= push * 0.45
                if p["hit_cd"] <= 0.0:
                    rel_z = p["speed"] - ai["speed"]
                    imp_kmh = math.hypot(rel_z, p["lat_vel"] - ai["lat_vel"]) * 3.6
                    heavy = imp_kmh > 48.0 or (dz > 0 and rel_z > 12.0)
                    p["hit_cd"] = 0.42
                    if dz > 0 and rel_z > 2.0:
                        p["speed"] = max(8.0, p["speed"] - rel_z * 0.58 - 5.0)
                        ai["speed"] += min(18.0, rel_z * 0.52 + 4.0)
                    else:
                        p["speed"] *= 0.90
                    p["lat_vel"] += push * (12.0 if heavy else 7.0)
                    p["spin_vel"] += -push * (150.0 if heavy else 52.0)
                    ai["lat_vel"] -= push * (14.0 if heavy else 7.0)
                    ai["spin_vel"] += push * (280.0 if heavy else 105.0)
                    ai["spin_timer"] = 1.4 if heavy else 0.75

                    dmg = min(36.0, max(5.0, imp_kmh * 0.26))
                    p["damage"] = min(100.0, p["damage"] + dmg)
                    p["shake"] = 0.85 if heavy else 0.40
                    if heavy:
                        self.slowmo_t = 0.22
                    p["msg"] = (
                        f"BATIDA FORTE ({int(round(imp_kmh))} KM/H)! -{int(round(dmg))}% CHASSI"
                        if heavy else f"TOQUE COM {ai['name']}! -{int(round(dmg))}% CHASSI"
                    )
                    p["msg_t"] = 1.8
                    self.hit_flash = 0.90 if heavy else 0.45
                    if self.audio:
                        self.audio.play_crash(heavy)
                    hit_pos = (self.player_rig.root.getPos() + ai["rig"].root.getPos()) * 0.5 + Vec3(0, 0, 0.8)
                    self.particles.spawn(hit_pos, (1.0, 0.80, 0.20), 18 if heavy else 8, 16.0, 20.0, 0.50, 0.75)
                    self.particles.spawn(hit_pos, (0.12, 0.14, 0.18), 12 if heavy else 4, 14.0, 22.0, 0.70, 1.15)
                    self.particles.spawn(hit_pos, (0.86, 0.90, 0.94), 8 if heavy else 3, 7.0, 2.0, 0.55, 2.1)

        if self.audio:
            self.audio.update(p["rpm"], p["throttle"], p["slip"], self.wetness, True)

    def _update_camera(self, dt: float) -> None:
        if self.headless:
            return
        # Arraste do mouse para girar Showroom 3D ou Drone 360°
        if self.mouse_dragging and self.mouseWatcherNode.hasMouse():
            mx = self.mouseWatcherNode.getMouseX()
            dx = mx - self.last_mouse_x
            self.last_mouse_x = mx
            if self.state == "MENU":
                self.menu_angle += dx * 3.8
            elif self.cam_idx == 2:
                self.drone_angle += dx * 3.8

        sp = self.track.sample(self.player["s"])
        car_pos = self.player_rig.root.getPos()

        if self.state == "MENU":
            if not self.mouse_dragging:
                self.menu_angle += dt * 0.42
            r = 7.4
            self.camLens.setFov(56.0)
            self.camera.setPos(car_pos.x + math.sin(self.menu_angle) * r,
                               car_pos.y + math.cos(self.menu_angle) * r,
                               car_pos.z + 2.4)
            self.camera.lookAt(car_pos + Vec3(0, 0, 0.7))
            return

        mode = CAM_MODES[self.cam_idx][0]
        if mode == "DRONE_360":
            if self.keys.get("j"):
                self.drone_angle -= 1.8 * dt
            elif self.keys.get("l"):
                self.drone_angle += 1.8 * dt
            elif self.drone_auto and not self.mouse_dragging:
                self.drone_angle += 0.58 * dt
        elif mode == "DRONE_FLY":
            self.drone_angle = math.sin(self.race_time * 0.62) * 2.15

        fov_tgt = (
            60.0 + (9.0 if (self.player["drs_on"] or self.player["ers_on"]) else 0.0) + min(6.0, self.player["speed"] * 0.06)
            if mode == "CHASE" else (63.0 if mode == "HOOD" else (52.0 if mode == "HELI" else 55.0))
        )
        cur_fov = self.camLens.getHfov()
        self.camLens.setFov(cur_fov + (fov_tgt - cur_fov) * min(1.0, dt * 6.0))

        sh = self.player["shake"]
        sh_x = random.uniform(-0.5, 0.5) * sh * 0.55 if sh > 0 else 0.0
        sh_z = random.uniform(-0.5, 0.5) * sh * 0.40 if sh > 0 else 0.0

        if mode == "HOOD":
            goal = car_pos + sp.fwd * 0.40 + sp.up * 1.40
            look = car_pos + sp.fwd * 32.0 + sp.up * 1.0
            self.camera.setPos(goal)
            self.camera.lookAt(look)
        elif mode in ("DRONE_360", "DRONE_FLY"):
            r = self.drone_dist if mode == "DRONE_360" else 9.2
            h = (3.8 if mode == "DRONE_360" else 2.9) + abs(math.sin(self.drone_angle)) * 1.1
            goal = car_pos - sp.fwd * (math.cos(self.drone_angle) * r) + sp.right * (math.sin(self.drone_angle) * r) + sp.up * h
            cur = self.camera.getPos()
            self.camera.setPos(cur + (goal - cur) * min(1.0, dt * 9.0))
            look = car_pos + sp.up * 0.85 + sp.fwd * (math.cos(self.drone_angle) * 2.2)
            self.camera.lookAt(look)
        elif mode == "HELI":
            goal = car_pos - sp.fwd * 15.0 + sp.up * 11.5
            cur = self.camera.getPos()
            self.camera.setPos(cur + (goal - cur) * min(1.0, dt * 7.0))
            self.camera.lookAt(car_pos + sp.fwd * 18.0)
        else:
            goal = car_pos - sp.fwd * 6.8 + sp.right * (self.player["steer"] * 0.55 + sh_x) + sp.up * (2.55 + sh_z)
            cur = self.camera.getPos()
            self.camera.setPos(cur + (goal - cur) * min(1.0, dt * 11.0))
            self.camera.lookAt(car_pos + sp.fwd * 22.0 + sp.up * 1.1)

    def _refresh_race_hud(self) -> None:
        if not self.hud:
            return
        sp = self.track.sample(self.player["s"])
        self.hud.draw_race(
            state=self.state,
            player=self.player,
            ai_list=self.ai_list,
            standings=self._get_standings(),
            corner_name=sp.name,
            is_drs_zone=sp.drs,
            wetness=self.wetness,
            cam_idx=self.cam_idx,
            drone_deg=math.degrees(self.drone_angle),
            lights_stage=self.lights_stage,
            total_laps=self.total_laps,
            hit_flash=self.hit_flash,
            lightning_t=self.lightning_t,
            muted=bool(self.audio and self.audio.muted),
        )

    def _update_task(self, task):
        raw_dt = min(0.05, max(0.001, ClockObject.getGlobalClock().getDt()))
        dt = raw_dt
        if self.slowmo_t > 0.0 and self.state == "RACING":
            self.slowmo_t = max(0.0, self.slowmo_t - raw_dt)
            dt *= 0.36

        if self.state != "PAUSED":
            self._update_weather(raw_dt)
            self.particles.update(dt)

        if self.state == "COUNTDOWN":
            self.lights_timer -= raw_dt
            if self.lights_timer <= 0.0:
                self.lights_stage += 1
                if self.lights_stage <= 5:
                    self._set_f1_bulbs(self.lights_stage)
                    if self.audio:
                        self.audio.play_beep(False)
                    self.lights_timer = 0.65
                else:
                    self._set_f1_bulbs(0)
                    if self.audio:
                        self.audio.play_beep(True)
                    self.state = "RACING"
            rev = 1.0 if (self.keys.get("w") or self.keys.get("arrow_up")) else 0.0
            self.player["rpm"] += ((3400.0 + rev * 6800.0) - self.player["rpm"]) * min(1.0, raw_dt * 8.0)
            if self.audio:
                self.audio.update(self.player["rpm"], rev, 0.0, self.wetness, True)
        elif self.state == "RACING":
            self.race_time += dt
            self.step_simulation(dt)

        self._update_camera(raw_dt)

        if self.state in ("COUNTDOWN", "RACING"):
            self.hud_accum += raw_dt
            if self.hud_accum >= 0.05:  # 20 Hz no HUD 2D enquanto 3D roda a 60+ FPS!
                self.hud_accum = 0.0
                self._refresh_race_hud()
        elif self.state == "FINISHED" and self.hud_accum >= 0.0:
            self.hud_accum = -1.0
            self._refresh_race_hud()

        return task.cont

    def destroy(self) -> None:
        if self.audio:
            self.audio.shutdown()
        super().destroy()


if __name__ == "__main__":
    app = Interlagos3DSimulator(headless=False)
    app.run()
