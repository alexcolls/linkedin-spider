"""A 3D spider drawn in braille dots: it spins, climbs its thread and walks."""

import math
from typing import Dict, List, Tuple

from rich.color import Color, blend_rgb
from rich.color_triplet import ColorTriplet
from rich.style import Style
from rich.text import Text

Vec = Tuple[float, float, float]

# The spider's own coordinates: x forward, y up, z to its right.
# Cephalothorax and abdomen as ellipsoids: centre and radii
BODY: List[Tuple[Vec, Vec]] = [
    ((0.7, 0.15, 0.0), (0.7, 0.45, 0.6)),
    ((-0.8, 0.35, 0.0), (1.05, 0.75, 0.85)),
]
EYES: List[Vec] = [(1.3, 0.42, -0.2), (1.3, 0.42, 0.2)]
# Each leg's angle from forward and its length, front to back
LEGS = [(0.7, 1.15), (1.25, 1.0), (1.85, 0.95), (2.4, 1.1)]
THREAD: Vec = (0.0, 0.8, 0.0)  # where the silk leaves the body
CENTRE = -0.2  # the height drawn at the middle of the frame

_l = math.sqrt(0.5**2 + 0.7**2 + 0.5**2)
LIGHT: Vec = (-0.5 / _l, 0.7 / _l, 0.5 / _l)  # from the upper left, in front

SHADES = [
    Style(
        color=Color.from_triplet(
            blend_rgb(ColorTriplet(90, 0, 0), ColorTriplet(255, 120, 100), i / 5)
        )
    )
    for i in range(6)
]
# The bit of each dot in a braille character, by [row][column]
BRAILLE = ((0x01, 0x08), (0x02, 0x10), (0x04, 0x20), (0x40, 0x80))


def legs(step: float) -> List[List[Vec]]:
    """Hip, knee and foot of each leg, walking an alternating tetrapod gait."""
    (bx, by, _), _ = BODY[0]
    joints = []
    for side in (-1, 1):
        for i, (angle, length) in enumerate(LEGS):
            # L1 R2 L3 R4 step together, then the other four
            phase = step + math.pi * ((i + (side > 0)) % 2)
            a = angle + 0.25 * math.sin(phase)
            lift = 0.35 * max(0.0, math.cos(phase))
            dx, dz = math.cos(a), side * math.sin(a)
            hip = (bx + 0.4 * dx, by, 0.5 * dz)
            knee = (hip[0] + dx * length, by + 0.9 + lift / 2, hip[2] + dz * length)
            foot = (
                hip[0] + 2.2 * dx * length,
                -0.75 + lift,
                hip[2] + 2.2 * dz * length,
            )
            joints.append([hip, knee, foot])
    return joints


def frame(
    width: int,
    height: int,
    *,
    yaw: float,
    step: float,
    drop: float = 0.0,
    thread: bool = False,
    pitch: float = 0.45,
) -> Text:
    """
    The spider as `height` lines of `width` braille characters.

    Args:
        yaw: Turn around its thread, in radians. -pi/2 faces you
        step: Gait phase, in radians: one stride every 2*pi
        drop: How far below the middle it hangs, as a share of the height
        thread: Draw the silk from the top of the frame down to it
        pitch: How far the camera looks down on it
    """
    w, h = width * 2, height * 4  # dots, about square in most fonts
    scale = min(w / 6.2, h / 4.0)
    cx, cy = w / 2, h / 2 + drop * h
    cos_y, sin_y, cos_p, sin_p = (
        math.cos(yaw),
        math.sin(yaw),
        math.cos(pitch),
        math.sin(pitch),
    )

    def view(x: float, y: float, z: float) -> Vec:
        """Spider coordinates to the screen's: right, up, and towards you."""
        x, z = x * cos_y + z * sin_y, z * cos_y - x * sin_y
        return x, y * cos_p - z * sin_p, y * sin_p + z * cos_p

    # Each dot: (depth, light). The nearest one wins; light < 0 leaves it dark
    dots: Dict[Tuple[int, int], Tuple[float, float]] = {}

    def plot(px: float, py: float, depth: float, light: float):
        if 0 <= px < w and 0 <= py < h:
            key = (int(px), int(py))
            if key not in dots or depth > dots[key][0]:
                dots[key] = (depth, light)

    def line(a: Vec, b: Vec):
        (x0, y0, z0), (x1, y1, z1) = view(*a), view(*b)
        p0x, p0y = cx + x0 * scale, cy - (y0 - CENTRE) * scale
        p1x, p1y = cx + x1 * scale, cy - (y1 - CENTRE) * scale
        n = int(max(abs(p1x - p0x), abs(p1y - p0y))) + 1
        for k in range(n + 1):
            f = k / n
            z = z0 + (z1 - z0) * f
            plot(p0x + (p1x - p0x) * f, p0y + (p1y - p0y) * f, z, 0.5 + 0.12 * z)

    # Ray-cast the bodies. The screen's axes, and the view ray, in spider coordinates
    columns = [view(1, 0, 0), view(0, 1, 0), view(0, 0, 1)]
    right, up, ray = ([c[i] for c in columns] for i in range(3))
    for centre, radii in BODY:
        vx, vy, _ = view(*centre)
        mx, my = cx + vx * scale, cy - (vy - CENTRE) * scale
        reach = max(radii) * scale + 1
        d = [ray[i] / radii[i] for i in range(3)]
        qa = sum(v * v for v in d)
        for py in range(max(0, int(my - reach)), min(h, int(my + reach) + 1)):
            sy = CENTRE + (cy - py - 0.5) / scale
            for px in range(max(0, int(mx - reach)), min(w, int(mx + reach) + 1)):
                sx = (px + 0.5 - cx) / scale
                o = [
                    (sx * right[i] + sy * up[i] - centre[i]) / radii[i]
                    for i in range(3)
                ]
                qb = 2 * sum(o[i] * d[i] for i in range(3))
                disc = qb * qb - 4 * qa * (sum(v * v for v in o) - 1)
                if disc < 0:
                    continue
                t = (-qb + math.sqrt(disc)) / (2 * qa)  # the nearer hit
                nx, ny, nz = view(*((o[i] + t * d[i]) / radii[i] for i in range(3)))
                norm = math.sqrt(nx * nx + ny * ny + nz * nz)
                shade = (nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2]) / norm
                plot(px, py, t, 0.2 + 0.8 * max(0.0, shade))

    for hip, knee, foot in legs(step):
        line(hip, knee)
        line(knee, foot)
    for eye in EYES:
        x, y, z = view(*eye)
        plot(cx + x * scale, cy - (y - CENTRE) * scale, z, -1)
    if thread:
        x, y, z = view(*THREAD)
        for py in range(int(cy - (y - CENTRE) * scale)):
            plot(cx + x * scale, py, z, 0.45)

    cells: Dict[Tuple[int, int], List[float]] = {}
    for (x, y), (_, light) in dots.items():
        if light >= 0:
            cell = cells.setdefault((x // 2, y // 4), [0, 0.0])
            cell[0] = int(cell[0]) | BRAILLE[y % 4][x % 2]
            cell[1] = max(cell[1], light)
    text = Text()
    for row in range(height):
        if row:
            text.append("\n")
        for col in range(width):
            bits, light = cells.get((col, row), (0, 0.0))
            if bits:
                style = SHADES[min(len(SHADES) - 1, int(light * len(SHADES)))]
                text.append(chr(0x2800 + int(bits)), style)
            else:
                text.append(" ")
    return text


def crawl(t: float, width: int) -> str:
    """A one-line spider walking back and forth along a thread of `width` characters."""
    body = "/\\(oo)/\\" if int(t * 6) % 2 else "\\/(oo)\\/"
    span = max(1, width - len(body))
    pos = int(t * 4) % (2 * span)
    pos = pos if pos < span else 2 * span - pos
    return "·" * pos + body + "·" * (width - len(body) - pos)
