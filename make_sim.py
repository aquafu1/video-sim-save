"""Make a '1,000 simulations' matchup Short, ~50 seconds, 1080x1920 (9:16).

Usage:  python make_sim.py matchup.json out.mp4

Scenes:
  1. Hook (3s)            matchup + "WHO WINS?"
  2. Tale of the tape     one stat row every 3s, better value highlighted
  3. Simulation (20s)     counter to N, live W/D/L tallies, live "SIM #437: 2-1" ticker
  4. Breakdown (7.5s)     most common score, biggest win for each side
  5. Reveal (6s)          winner + win %, "who you got?" call to action

Each stat row in matchup.json is [label, team A value, team B value, better side "a" | "b" | ""].
"""
import json
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
BG = (243, 240, 233)
INK = (20, 20, 20)
GREY = (90, 90, 90)
FAINT = (225, 221, 212)
FONT_BOLD = "/usr/share/fonts/truetype/liberation/LiberationSansNarrow-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
_fonts = {}


def font(size, bold=True):
    key = (size, bold)
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size)
    return _fonts[key]


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def team_ink(t):
    return rgb(t["accent"]) if t["color"].upper() == "#FFFFFF" else rgb(t["color"])


def mix(c, a):
    return tuple(int(BG[k] + (c[k] - BG[k]) * a) for k in range(3))


def ease(t):
    return 1 - (1 - min(max(t, 0), 1)) ** 3


def simulate(cfg, seed=7):
    rng = np.random.default_rng(seed)
    n = cfg.get("sims", 1000)
    a, b = cfg["a"]["rating"], cfg["b"]["rating"]
    if cfg.get("sport", "soccer") == "soccer":
        ga, gb = rng.poisson(a, n), rng.poisson(b, n)
    else:
        ga = np.rint(rng.normal(a, 11, n)).astype(int)
        gb = np.rint(rng.normal(b, 11, n)).astype(int)
        gb = np.where(ga == gb, gb + 1, gb)
    res = np.where(ga > gb, 0, np.where(gb > ga, 1, 2))
    return ga, gb, res


def centered(d, text, y, f, fill, cx=W / 2):
    d.text((cx - d.textlength(text, font=f) / 2, y), text, font=f, fill=fill)


def badge(d, cx, cy, team, r=130):
    col, acc = rgb(team["color"]), rgb(team["accent"])
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=col, outline=acc, width=max(6, r // 9))
    f = font(int(r * 0.7))
    d.text((cx - d.textlength(team["short"], font=f) / 2, cy - r * 0.45), team["short"], font=f, fill=acc)


def header(d, cfg, n, by=560, r=130):
    a, b = cfg["a"], cfg["b"]
    centered(d, f"{n:,} SIMS", 110, font(170), FAINT)
    ax, bx = 270, 810
    badge(d, ax, by, a, r)
    badge(d, bx, by, b, r)
    centered(d, "VS", by - 45, font(90), (150, 150, 150))
    for x, t in ((ax, a), (bx, b)):
        centered(d, t["name"], by + r + 35, font(64), team_ink(t), cx=x)
        centered(d, t["line"], by + r + 115, font(36, False), GREY, cx=x)
    return ax, bx


def new():
    img = Image.new("RGB", (W, H), BG)
    return img, ImageDraw.Draw(img)


def scene_hook(cfg, n, t):
    img, d = new()
    header(d, cfg, n)
    a = ease(t / 0.4)
    centered(d, "WHO WINS?", 1050, font(190), mix(INK, a))
    centered(d, f"WE RAN IT {n:,} TIMES", 1290, font(56, False), mix(GREY, a))
    return img


def scene_tape(cfg, n, shown, t):
    img, d = new()
    ax, bx = header(d, cfg, n, by=400, r=110)
    centered(d, "TALE OF THE TAPE", 720, font(70), INK)
    for i, (label, va, vb, better) in enumerate(cfg["stats"][:shown]):
        a = ease(t / 0.35) if i == shown - 1 else 1.0
        y = 840 + i * 165 + int((1 - a) * 40)
        d.rounded_rectangle((80, y - 10, W - 80, y + 130), 22, fill=mix((233, 229, 220), a))
        centered(d, label, y + 8, font(34, False), mix(GREY, a))
        for x, v, side, tm in ((ax, va, "a", cfg["a"]), (bx, vb, "b", cfg["b"])):
            win = better == side
            fs = 74 if len(str(v)) <= 7 else 58
            centered(d, str(v), y + 45 + (74 - fs) // 2, font(fs), mix(team_ink(tm) if win else (160, 160, 160), a), cx=x)
            if win:
                cx0 = 125 if side == "a" else W - 125
                cy = y + 85
                d.line([(cx0 - 18, cy), (cx0 - 4, cy + 14), (cx0 + 20, cy - 16)], fill=mix(team_ink(tm), a), width=8)
    return img


def scene_sim(cfg, ga, gb, res, k, reveal=False):
    img, d = new()
    ax, bx = header(d, cfg, len(res))
    done = res[:k]
    wa, wb, dr = int((done == 0).sum()), int((done == 1).sum()), int((done == 2).sum())
    centered(d, f"{k:,}", 900, font(260), INK)
    centered(d, "SIMULATIONS", 1175, font(44, False), GREY)
    if k and not reveal:
        centered(d, f"SIM #{k}:  {ga[k - 1]} - {gb[k - 1]}", 1245, font(46), (120, 120, 120))
    for x, v in ((ax, wa), (bx, wb)):
        centered(d, str(v), 1330, font(110), INK, cx=x)
        centered(d, "WINS", 1455, font(34, False), GREY, cx=x)
    if cfg.get("sport", "soccer") == "soccer":
        centered(d, str(dr), 1350, font(70), (130, 130, 130))
        centered(d, "DRAWS", 1440, font(30, False), (130, 130, 130))
    x0, x1, y = 140, W - 140, 1560
    d.rounded_rectangle((x0, y, x1, y + 26), 13, fill=(222, 218, 210))
    if k:
        if wa:
            d.rounded_rectangle((x0, y, max(x0 + (x1 - x0) * wa / k, x0 + 26), y + 26), 13, fill=team_ink(cfg["a"]))
        if wb:
            d.rounded_rectangle((min(x1 - (x1 - x0) * wb / k, x1 - 26), y, x1, y + 26), 13, fill=team_ink(cfg["b"]))
    return img, wa, wb, dr


def breakdown_rows(cfg, ga, gb, res):
    common = Counter(zip(ga.tolist(), gb.tolist())).most_common(1)[0]
    ia = int(np.argmax(np.where(res == 0, ga - gb, -99)))
    ib = int(np.argmax(np.where(res == 1, gb - ga, -99)))
    rows = [
        ("MOST COMMON SCORE", f"{common[0][0]} - {common[0][1]}", f"happened {common[1]} times", INK),
        (f"BIGGEST {cfg['a'].get('full', cfg['a']['name'])} WIN", f"{ga[ia]} - {gb[ia]}", "", team_ink(cfg["a"])),
        (f"BIGGEST {cfg['b'].get('full', cfg['b']['name'])} WIN", f"{ga[ib]} - {gb[ib]}", "", team_ink(cfg["b"])),
    ]
    if cfg.get("two_leg"):
        a2 = ga[: len(ga) // 2 * 2].reshape(-1, 2).sum(1)
        b2 = gb[: len(gb) // 2 * 2].reshape(-1, 2).sum(1)
        wa2, wb2 = int((a2 > b2).sum()), int((a2 < b2).sum())
        rows.append(("UCL TWO-LEGGED TIE", f"{wa2} - {wb2}", f"{len(a2) - wa2 - wb2} went to penalties",
                     team_ink(cfg["a"] if wa2 >= wb2 else cfg["b"])))
    return rows


def scene_breakdown(cfg, rows, n, shown, t):
    img, d = new()
    header(d, cfg, n, by=400, r=110)
    centered(d, "THE BREAKDOWN", 720, font(70), INK)
    four = len(rows) > 3
    step, sz, sub_dy = (240, 120, 180) if four else (300, 150, 225)
    for i, (label, score, sub, col) in enumerate(rows[:shown]):
        a = ease(t / 0.35) if i == shown - 1 else 1.0
        y = (830 if four else 850) + i * step + int((1 - a) * 40)
        centered(d, label, y, font(40, False), mix(GREY, a))
        centered(d, score, y + 52, font(sz), mix(col, a))
        if sub:
            centered(d, sub, y + sub_dy, font(32, False), mix((140, 140, 140), a))
    return img


def scene_reveal(cfg, ga, gb, res, t):
    img, wa, wb, _ = scene_sim(cfg, ga, gb, res, len(res), reveal=True)
    d = ImageDraw.Draw(img)
    a = ease(t / 0.3)
    winner = cfg["a"] if wa > wb else cfg["b"]
    centered(d, f"THE {winner.get('full', winner['name'])}", 1630, font(110), mix(INK, a))
    centered(d, f"WIN {max(wa, wb) / len(res) * 100:.1f}% OF THE TIME", 1760, font(48, False), mix(GREY, a))
    if t > 0.45:
        centered(d, "WHO YOU GOT? COMMENT BELOW", 1835, font(44), mix(team_ink(winner), ease((t - 0.45) / 0.25)))
    return img


def main(cfg_path, out):
    cfg = json.loads(Path(cfg_path).read_text())
    ga, gb, res = simulate(cfg)
    n = len(res)
    rows = breakdown_rows(cfg, ga, gb, res)
    stats = cfg.get("stats", [])

    tm = cfg.get("timing", {})
    fr = lambda sec: max(1, round(sec * FPS))
    hk = fr(tm.get("hook", 3))
    plan = [("hook", min(1, i / 90)) for i in range(hk)]
    tape_d = tm.get("tape", [3] * len(stats))
    for r in range(1, len(stats) + 1):
        k = fr(tape_d[r - 1])
        plan += [("tape", r, min(1, i / 90)) for i in range(k)]
    if stats and "tape" not in tm:
        plan += [("tape", len(stats), 1.0)] * 45
    sim = fr(tm.get("sim", 20))
    plan += [("sim", int(n * (1 - (1 - j / sim) ** 1.8))) for j in range(1, sim + 1)]
    plan += [("sim", n)] * fr(tm.get("sim_hold", 1))
    brk = tm.get("brk", [2.5] * len(rows))
    for r in range(1, len(rows) + 1):
        k = fr(brk[r - 1])
        plan += [("break", r, min(1, i / 75)) for i in range(k)]
    rv = fr(tm.get("reveal", 6))
    plan += [("reveal", min(1, i / 180)) for i in range(rv)]

    with tempfile.TemporaryDirectory() as tmp:
        last_key, img = None, None
        for idx, f in enumerate(plan):
            if f != last_key:
                kind = f[0]
                if kind == "hook":
                    img = scene_hook(cfg, n, f[1])
                elif kind == "tape":
                    img = scene_tape(cfg, n, f[1], f[2])
                elif kind == "sim":
                    img = scene_sim(cfg, ga, gb, res, f[1])[0]
                elif kind == "break":
                    img = scene_breakdown(cfg, rows, n, f[1], f[2])
                else:
                    img = scene_reveal(cfg, ga, gb, res, f[1])
                last_key = f
            img.save(f"{tmp}/{idx:05d}.png")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{tmp}/%05d.png",
                        "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-crf", "20", out], check=True)

    wa, wb, dr = int((res == 0).sum()), int((res == 1).sum()), int((res == 2).sum())
    print(f"{len(plan) / FPS:.1f}s | {cfg['a']['name']} {wa} | {cfg['b']['name']} {wb} | draws {dr}")
    for label, score, sub, _ in rows:
        print(f"  {label}: {score} {sub}")
    t_tape = 3 + len(stats) * 3 + 1.5
    if not tm: print(f"  timings: hook 0-3s | tape 3-{t_tape:.1f}s | sim {t_tape:.1f}-{t_tape + 21:.1f}s | "
          f"breakdown {t_tape + 21:.1f}-{t_tape + 28.5:.1f}s | reveal {t_tape + 28.5:.1f}-{len(plan) / FPS:.1f}s")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
