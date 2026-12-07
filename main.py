import math
import shutil
import sys
import time

FPS = 30
SHADES = " .oO0@"          # dark -> bright
CAM_DIST = 10.0            # how far the camera sits from the shape
FOV = 2.5                  # bigger = shape fills more of the screen
LIGHT = (0.0, 0.7, -0.7)   # direction toward the light (up and toward the camera)

TILT = 0.3                 # how far the camera looks down on the scene (radians)
SPIN_SPEED = 0.05          # how fast the scene turns each frame (radians)

GOLDEN_ANGLE = math.pi * (3 - math.sqrt(5))    # about 137.5 degrees

# --- sunflower settings --- #
SEED_COUNT = 330           # seeds in the center
CENTER_RADIUS = 1.3        # size of the seed disc
DOME_HEIGHT = 0.25         # how much the seed disc bulges toward the camera
SEED_SIZE = 0.075          # size of each little seed bump
SEED_RINGS = [(0.0, 1), (0.8, 6), (1.4, 10)]   # (angle from center, points) per bump
PETAL_STEPS_LENGTH = 30    # points along each petal
PETAL_STEPS_WIDTH = 9      # points across each petal
PETAL_CUP = 1.4            # how much the petal edges curl backward
STEM_LENGTH = 2.6
STEM_RADIUS = 0.09


def rgb(r, g, b):
    """Make a 256-color code from red/green/blue levels, each 0 to 5."""
    return 16 + 36 * r + 6 * g + b


def normalize(v):
    """Scale a vector so its length is 1."""
    length = math.sqrt(v[0] ** 2 + v[1] ** 2 + v[2] ** 2)
    return (v[0] / length, v[1] / length, v[2] / length)


def rotate(point, tilt, spin):
    """Spin a 3D point around the vertical (Y) axis, then tilt it toward the camera."""
    x, y, z = point
    x, z = x * math.cos(spin) + z * math.sin(spin), -x * math.sin(spin) + z * math.cos(spin)
    y, z = y * math.cos(tilt) - z * math.sin(tilt), y * math.sin(tilt) + z * math.cos(tilt)
    return x, y, z


# ---------------------------------------------------------------- sunflower

def sunflower_seeds():
    """The seed disc: seeds placed in a golden-angle spiral, each a tiny bump."""
    points = []
    spacing = CENTER_RADIUS / math.sqrt(SEED_COUNT)
    dark, mid, light = rgb(2, 1, 0), rgb(3, 1, 0), rgb(4, 2, 0)

    for i in range(SEED_COUNT):
        r = spacing * math.sqrt(i)
        angle = i * GOLDEN_ANGLE
        dx, dy = math.cos(angle), math.sin(angle)
        t = r / CENTER_RADIUS                           # 0 at the middle, 1 at the edge

        # The disc is a gentle dome, so its surface tilts outward as r grows.
        slope = 2 * DOME_HEIGHT * r / CENTER_RADIUS ** 2
        dome_normal = normalize((slope * dx, slope * dy, -1))
        seed_z = -DOME_HEIGHT * (1 - t * t)

        color = dark if t < 0.4 else mid if t < 0.8 else light
        if i % 5 == 0:
            color = light                               # a few bright seeds for texture

        for ring_angle, count in SEED_RINGS:
            for k in range(count):
                around = 2 * math.pi * k / count
                offset = (math.sin(ring_angle) * math.cos(around),
                          math.sin(ring_angle) * math.sin(around),
                          -math.cos(ring_angle))
                position = (r * dx + SEED_SIZE * offset[0],
                            r * dy + SEED_SIZE * offset[1],
                            seed_z + SEED_SIZE * offset[2])
                normal = normalize((dome_normal[0] * 0.6 + offset[0],
                                    dome_normal[1] * 0.6 + offset[1],
                                    dome_normal[2] * 0.6 + offset[2]))
                points.append((position, normal, color))
    return points


def petal_layer(count, start_angle, length, width, z_offset, droop, palette):
    """A ring of petals. Each petal gets a front side and a back side."""
    points = []
    base_radius = CENTER_RADIUS * 0.85
    back_color = rgb(3, 2, 0)

    for k in range(count):
        phi = start_angle + 2 * math.pi * k / count
        dx, dy = math.cos(phi), math.sin(phi)           # direction the petal points
        tx, ty = -dy, dx                                # direction across the petal

        for iu in range(PETAL_STEPS_LENGTH + 1):
            u = iu / PETAL_STEPS_LENGTH                 # 0 at the base, 1 at the tip
            r = base_radius + length * u
            half_width = width * math.sin(math.pi * u) ** 0.7   # narrow at both ends
            z = z_offset + droop * u * u                # tips droop away from the camera
            z_along = 2 * droop * u / length            # how steeply z changes along the petal
            color = palette[0] if u < 0.25 else palette[1] if u < 0.7 else palette[2]

            for iv in range(PETAL_STEPS_WIDTH + 1):
                v = -1 + 2 * iv / PETAL_STEPS_WIDTH     # -1 to +1 across the petal
                side = v * half_width
                position = (dx * r + tx * side,
                            dy * r + ty * side,
                            z + PETAL_CUP * side * side)
                z_across = 2 * PETAL_CUP * side
                front = normalize((z_along * dx + z_across * tx, z_along * dy + z_across * ty, -1))
                back = (-front[0], -front[1], -front[2])
                points.append((position, front, color))
                points.append((position, back, back_color))
    return points


def sunflower_back():
    """A flat green disc behind the flower, so it looks right from the back."""
    points = []
    green = rgb(1, 3, 0)
    radius = CENTER_RADIUS * 1.05
    for ir in range(1, 26):
        r = radius * ir / 25
        count = max(6, int(2 * math.pi * r / 0.07))
        for k in range(count):
            a = 2 * math.pi * k / count
            points.append(((r * math.cos(a), r * math.sin(a), 0.12), (0, 0, 1), green))
    return points


def sunflower_stem():
    """A green stem hanging down behind the flower."""
    points = []
    stem_green = rgb(0, 3, 0)
    steps = int(STEM_LENGTH / 0.04)
    for i in range(steps + 1):
        y = -0.3 - (STEM_LENGTH + 0.9) * i / steps
        for k in range(12):
            a = 2 * math.pi * k / 12
            position = (STEM_RADIUS * math.cos(a), y, 0.25 + STEM_RADIUS * math.sin(a))
            points.append((position, (math.cos(a), 0, math.sin(a)), stem_green))
    return points


def sunflower_points(center=(0.0, 0.0, 0.0), scale=1.0):
    """Build a whole sunflower once. center and scale let us place it later."""
    local = []
    local += sunflower_seeds()
    local += petal_layer(16, math.pi / 16, 1.35, 0.30, 0.08, 0.25,
                         (rgb(4, 3, 0), rgb(5, 3, 0), rgb(5, 4, 0)))      # back layer
    local += petal_layer(16, 0.0, 1.2, 0.28, 0.0, 0.15,
                         (rgb(5, 3, 0), rgb(5, 4, 0), rgb(5, 5, 0)))      # front layer
    local += sunflower_back()
    local += sunflower_stem()

    cx, cy, cz = center
    return [((p[0] * scale + cx, p[1] * scale + cy, p[2] * scale + cz), n, c)
            for p, n, c in local]


#  renderer

def render_frame(points, tilt, spin, width, height):
    """Draw one frame of any list of points and return it as a string."""
    chars = [[" "] * width for _ in range(height)]
    colors = [[0] * width for _ in range(height)]
    depth = [[0.0] * width for _ in range(height)]     # stores 1/distance; bigger = closer

    for position, normal, color in points:
        x, y, z = rotate(position, tilt, spin)
        nx, ny, nz = rotate(normal, tilt, spin)
        if nz > 0:
            continue                                   # faces away from the camera

        distance = z + CAM_DIST
        if distance <= 0.1:
            continue
        scale = FOV / distance * (height / 2)

        # Terminal characters are about twice as tall as wide, so stretch x by 2.
        sx = int(width / 2 + x * scale * 2)
        sy = int(height / 2 - y * scale)
        if not (0 <= sx < width and 0 <= sy < height):
            continue

        closeness = 1 / distance
        if closeness <= depth[sy][sx]:
            continue                                   # something closer is already here
        depth[sy][sx] = closeness

        brightness = nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2]
        index = max(1, int(max(brightness, 0) * (len(SHADES) - 1)))
        chars[sy][sx] = SHADES[index]
        colors[sy][sx] = color

    return to_string(chars, colors)


def to_string(chars, colors):
    """Turn the character and color grids into one printable string."""
    lines = []
    for char_row, color_row in zip(chars, colors):
        parts = []
        current = None
        for char, color in zip(char_row, color_row):
            if char == " ":
                parts.append(" ")                      # spaces need no color
                continue
            if color != current:                       # only switch color when it changes
                parts.append(f"\033[38;5;{color}m")
                current = color
            parts.append(char)
        parts.append("\033[0m")                        # reset color at the end of the row
        lines.append("".join(parts))
    return "\n".join(lines)


def main():
    size = shutil.get_terminal_size()
    width, height = size.columns, size.lines - 1
    points = sunflower_points(center=(0.0, 0.8, 0.0))     # built once, reused every frame
    spin = 0.0

    sys.stdout.write("\033[2J\033[?25l")               # clear screen, hide cursor
    try:
        while True:
            start = time.time()
            sys.stdout.write("\033[H" + render_frame(points, TILT, spin, width, height))
            sys.stdout.flush()
            spin += SPIN_SPEED
            time.sleep(max(0, 1 / FPS - (time.time() - start)))
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write("\033[?25h\033[0m\033[2J\033[H")   # show cursor, reset color, clean up


if __name__ == "__main__":
    main()