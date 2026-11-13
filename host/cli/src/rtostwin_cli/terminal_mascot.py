"""Small terminal-cell adaptation of the supplied segmented circular mark."""
import math
import time

ACCENT = '#a6e3a1'
ACCENT_RGB = '166;227;161'
_ARCS = (((0, 90), (125, 210), (235, 335)),
         ((25, 110), (170, 285), (325, 360)),
         ((10, 105), (155, 320)))
_BLOCKS = (' ', '▀', '▄', '█')


class OrbitMascot:
    """Fixed-size ring raster with pointer lean and eased rotation on hover."""
    width, height = 32, 16
    min_columns = 56

    def __init__(self, *, motion=True):
        self.motion = motion
        self.reset()

    def reset(self):
        """Restart the resting pose after the header is hidden for a command."""
        self.pointer = None
        self._touched = -math.inf
        self._from = (0.0, 0.0, 0.0)
        self._to = (0.0, 0.0, 0.0)

    def _pose(self, now):
        age = max(0.0, now - self._touched)
        ease = math.exp(-age * 8.0) if age < .8 else 0.0
        return tuple(target + (start - target) * ease for start, target in zip(self._from, self._to))

    def point(self, x, y, *, now=None):
        if not self.motion:
            return False
        now = time.monotonic() if now is None else now
        inside = 0 <= x < self.width and 0 <= y < self.height
        pointer = (x, y) if inside else None
        if pointer == self.pointer:
            return False
        pose = self._pose(now)
        if pointer is not None:
            self._from = (pose[0] % 360, pose[1], pose[2])
            self._to = (self._from[0] + 50,
                        (x / (self.width - 1) - .5) * 1.4,
                        (y / (self.height - 1) - .5) * 1.4)
        else:
            self._from = ((pose[0] + 180) % 360 - 180, pose[1], pose[2])
            self._to = (0.0, 0.0, 0.0)
        self._touched = now
        self.pointer = pointer
        return True

    @property
    def moving(self):
        return self.motion and time.monotonic() - self._touched < .8

    def frame(self, now=None, *, plain=False):
        if plain:
            return ('   .----.   ', '  / .--. \\  ', ' | / () \\ | ',
                    ' | \\ -- / | ', '  \\ `--\' /  ', '   `----\'   ')
        now = time.monotonic() if now is None else now
        angle, lx, ly = self._pose(now) if self.motion else (0.0, 0.0, 0.0)
        lean = (lx, ly)
        rings = []
        for index, radius in enumerate((14.1, 9.8, 5.5)):
            phase = angle * (1.0, -.8, 1.2)[index]
            caps = [(radius * math.cos(math.radians(end + phase)),
                     radius * math.sin(math.radians(end + phase)))
                    for arc in _ARCS[index] for end in arc]
            rings.append((radius, phase, _ARCS[index], caps))
        pixels = []
        # A full-width half-block is a square pixel in a typical 1:2 terminal
        # cell. Use a square raster rather than stretched quadrant samples.
        for y in range(32):
            row = []
            for x in range(32):
                dx, dy = x - 15.5, y - 15.5
                radius = math.hypot(dx, dy)
                theta = math.degrees(math.atan2(dy, dx)) % 360
                on = math.hypot(dx - lean[0], dy - lean[1]) <= 2.1
                for ring, phase, arcs, caps in rings:
                    at = (theta - phase) % 360
                    if (abs(radius - ring) <= 1.15 and any(start <= at <= stop for start, stop in arcs)
                            or any(math.hypot(dx - cx, dy - cy) <= 1.15 for cx, cy in caps)):
                        on = True
                row.append(on)
            pixels.append(row)
        rows = []
        for y in range(0, 32, 2):
            line = []
            for x in range(32):
                mask = int(pixels[y][x]) | (int(pixels[y + 1][x]) << 1)
                line.append(_BLOCKS[mask])
            rows.append(''.join(line))
        return tuple(rows)
