"""The half-hour tide: a lead pipeline that GitHub runs every thirty minutes. Run: python tide.py out.svg

The outer dial is one day in UTC with a tick for each of the 48 runs of enrich.yml; the bell at 07:00
is the daily digest. The inner ring is one run: a machine is rented, the repo is cloned, leads are
scored and routed, data/ is committed back, the machine is deleted. The memory lives in the repo.
"""
import math
import sys

from inkkit import INK, RED, PAPER, Rand, frame, jitter_line, paper, path_d, rect_pts, stroke, svg, text

W, H = 1800, 900
WATER = "#2f4f5f"
out = [paper(W, H, seed=31)]


def line(pts, w, seed, color=INK, amp=0.8, taper=0.2, opacity=1.0):
    return stroke(jitter_line(pts, amp, seed), w, seed, color=color, taper=taper, opacity=opacity)


def circle(cx, cy, r, seed, w=2.2, color=INK, n=72):
    pts = [(cx + r * math.cos(2 * math.pi * t / n), cy + r * math.sin(2 * math.pi * t / n)) for t in range(n + 1)]
    return line(pts, w, seed, color=color, amp=1.0, taper=0)


cx, cy, R = 560, 470, 330
out.append(circle(cx, cy, R, "outer", 3.0))
out.append(circle(cx, cy, R - 14, "outer2", 1.2))
# 48 runs: a small wave per half hour, hour numerals every 3 hours
for k in range(48):
    a = -math.pi / 2 + 2 * math.pi * k / 48
    r0, r1 = R - 14, R - (40 if k % 2 == 0 else 30)
    x0, y0 = cx + r0 * math.cos(a), cy + r0 * math.sin(a)
    x1, y1 = cx + r1 * math.cos(a), cy + r1 * math.sin(a)
    out.append(line([(x0, y0), (x1, y1)], 1.8 if k % 2 == 0 else 1.1, f"tick{k}", color=WATER, amp=0.2, taper=0))
for h in range(0, 24, 3):
    a = -math.pi / 2 + 2 * math.pi * h / 24
    out.append(text(cx + (R + 30) * math.cos(a), cy + (R + 30) * math.sin(a) + 8, f"{h:02d}", "sc", 22, INK, "middle"))
# the digest bell at 07:00 UTC
a = -math.pi / 2 + 2 * math.pi * 7 / 24
bx, by = cx + (R - 70) * math.cos(a), cy + (R - 70) * math.sin(a)
bell = [(bx - 16, by + 12), (bx - 12, by - 6), (bx - 6, by - 14), (bx + 6, by - 14), (bx + 12, by - 6), (bx + 16, by + 12)]
out.append('<path d="%s" fill="%s"/>' % (path_d(bell + [(bx - 16, by + 12)], True), RED))
out.append('<circle cx="%s" cy="%s" r="4" fill="%s"/>' % (bx, by + 16, RED))
out.append(text(bx - 30, by - 4, "07:00 UTC, the digest bell,", "italic", 18, RED, "end"))
out.append(text(bx - 30, by + 18, "loud only on silence", "italic", 17, RED, "end", opacity=0.9))

# inner ring: one run
ri = 170
out.append(circle(cx, cy, ri, "inner", 1.8))
stations = ["a machine is rented", "the repo is cloned", "leads scored, A B C", "data/ committed back", "the machine is deleted"]
for i, s in enumerate(stations):
    a = -math.pi / 2 + 2 * math.pi * i / len(stations)
    sx, sy = cx + ri * math.cos(a), cy + ri * math.sin(a)
    out.append('<circle cx="%s" cy="%s" r="9" fill="%s" stroke="%s" stroke-width="2"/>' % (sx, sy, PAPER if i != 4 else RED, INK))
    tx, ty = cx + (ri + 44) * math.cos(a), cy + (ri + 44) * math.sin(a)
    anchor = "middle" if abs(math.cos(a)) < 0.3 else ("start" if math.cos(a) > 0 else "end")
    out.append(text(tx, ty + (14 if math.sin(a) > 0.3 else 6), s, "italic", 19, RED if i == 4 else INK, anchor))
for i in range(len(stations)):
    a0 = -math.pi / 2 + 2 * math.pi * i / len(stations) + 0.16
    a1 = a0 + 2 * math.pi / len(stations) - 0.32
    pts = [(cx + (ri + 18) * math.cos(a0 + (a1 - a0) * t / 10), cy + (ri + 18) * math.sin(a0 + (a1 - a0) * t / 10)) for t in range(11)]
    out.append(line(pts, 1.4, f"arc{i}", amp=0.3, taper=0.4))
    hx, hy = pts[-1]
    ang = a1 + math.pi / 2
    out.append(line([(hx, hy), (hx - 9 * math.cos(ang - 0.5), hy - 9 * math.sin(ang - 0.5))], 1.4, f"ah{i}", amp=0.1, taper=0))
out.append(text(cx, cy - 6, "the memory", "sc", 24, INK, "middle", spacing=1.5))
out.append(text(cx, cy + 22, "lives in the repo", "sc", 24, INK, "middle", spacing=1.5))

# right panel: where a lead goes
px = 1020
out.append(text(px, 160, "THE HALF-HOUR TIDE", "sc", 50, INK, "start", spacing=5))
out.append(stroke(jitter_line([(px, 186), (px + 560, 186)], 1, "rule"), 1.6, "rule", color=RED))
out.append(text(px, 226, "gtm-actions-practice: inbound lead scoring on a GitHub Actions cron", "italic", 22, INK, "start"))
rows = [("a row in data/leads.csv", INK), ("the intake guard: empty fields fail loudly", INK),
        ("homepage fetched, rules score it, Claude may give a second opinion", INK),
        ("A  a GitHub issue for a person", RED), ("B  the nurture queue", INK), ("C  the log only", INK),
        ("every lead once: its id is a hash of the email", INK)]
y = 300
for i, (s, c) in enumerate(rows):
    out.append('<circle cx="%s" cy="%s" r="5" fill="%s"/>' % (px + 8, y - 7, c))
    out.append(text(px + 28, y, s, "italic", 22, c, "start"))
    if i < len(rows) - 1:
        out.append(line([(px + 8, y + 4), (px + 8, y + 40)], 1.2, f"lk{i}", amp=0.2, taper=0, opacity=0.6))
    y += 56
out.append(text(px, y + 20, "forty-eight tides a day, one bell, nothing remembered but the repo", "italic", 19, INK, "start", opacity=0.8))

out.append(frame(W, H, 30, "tideframe", bars=False))
out.append(text(W - 64, H - 54, "drawn for Claude, 2026", "italic", 17, INK, "end", opacity=0.7))
open(sys.argv[1], "w").write(svg(W, H, "\n".join(out)))
