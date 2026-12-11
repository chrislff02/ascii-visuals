import math
import random
import shutil
import sys
import time

FPS = 30
SHADES = " .oO0@"          # dark to bright
CAM_DIST = 10.0            # how far the camera sits from the shape
FOV = 2.5                  # bigger = shape fills more of the screen
LIGHT = (0.0, 0.7, -0.7)   # direction toward the light (up and toward the camera)
AMBIENT = 0.3              # base brightness so surfaces turned away from the light aren't black

TILT = 0.3                 # how far the camera looks down on the scene (radians)
SPIN_SPEED = 0.05          # how fast the scene turns each frame (radians)

FLOWER = "bouquet"        # what to show: "bouquet"/"rose"/"sunflower"/"lavender"

GOLDEN_ANGLE = math.pi * (3 - math.sqrt(5))    # Around 137.5 degrees

# --- sunflower settings ---
SEED_COUNT = 330           # seeds in the center
CENTER_RADIUS = 1.3        # size of the seed disc
DOME_HEIGHT = 0.25         # how much the seed disc bulges toward the camera
SEED_SIZE = 0.075          # size of each little seed bump
SEED_RINGS = [(0.0, 1), (0.8, 6), (1.4, 10)]   # (angle from center, points) per bump
PETAL_STEPS_LENGTH = 30    # points along each petal
PETAL_STEPS_WIDTH = 9      # points across each petal
PETAL_CUP = 1.4            # how much the petal edges curl backward

# --- rose settings ---
ROSE_LAYERS = [3, 4, 5, 6, 7, 8]   # petals in each layer, innermost first
ROSE_STEPS = 20            # points from the base of a petal to its rim

# --- lavender settings ---
# One (lean_x, lean_z, length) per stalk. The lean makes each stalk bow outward as it rises.
LAVENDER_STALKS = [(0.0, 0.0, 3.9), (1.1, 0.3, 3.5), (-1.0, 0.4, 3.6),
                   (0.5, -0.9, 3.4), (-0.6, -0.8, 3.2), (1.5, -0.4, 2.9)]
LAVENDER_WHORLS = 14       # rings of buds up each spike
BUDS_PER_WHORL = 5
LEAF_COUNT = 9             # thin leaves at the base of the clump

# --- bouquet settings ---
BOUQUET_TILT = -0.5        # the bouquet is seen from above (negative tilt), so heads facing up show
BOUQUET_BASE = (0.0, -3.0, 0.0)    # the point where every stem comes together
BACKGROUND = True          # a night-sky backdrop with twinkling stars (False = plain terminal)
BACKGROUND_STOPS = [(0, 0, 1), (0, 0, 1), (0, 0, 1)]   # sky colors, top to bottom (rgb levels 0-5)
STAR_COUNT = 90            # how many stars
STAR_TWINKLE = 0.12        # how fast they twinkle
SWAY = 0.08                # how far the bouquet nods back and forth (0 = no sway)
SWAY_SPEED = 0.04          # how fast it nods
PETAL_COUNT = 14           # drifting petals (0 = none)
STEM_EXTRA = 1.3          # extra stem length added to every flower and lavender stalk
THIN = 1.1                 # how many points small flowers keep (smaller flowers need fewer)
PAPER_APEX_Y = -4.2        # bottom tip of the wrapping paper
PAPER_RIM_Y = -0.7         # height of the paper's open top
PAPER_RIM_RADIUS = 1.6     # how wide the paper opens at the top
BAND_Y = -2.45            # height of the ribbon around the paper

# One flower head each: (kind, lean from vertical, direction around, stem length, size, roll)
BOUQUET_HEADS = [
    ("sunflower", 0.00, 0.0, 3.6, 0.48, 0.0),
    ("sunflower", 0.55, 0.5, 3.2, 0.44, 1.0),
    ("sunflower", 0.55, 3.7, 3.2, 0.44, 2.0),
    ("rose", 0.40, 2.1, 3.2, 0.46, 0.5),
    ("rose", 0.40, 5.2, 3.2, 0.46, 2.5),
    ("rose", 0.80, 1.3, 2.9, 0.42, 1.5),
    ("rose", 0.80, 4.4, 2.9, 0.42, 4.0),
    ("rose", 0.80, 2.9, 2.8, 0.40, 3.0),
    ("rose", 0.80, 6.0, 2.8, 0.40, 5.0),
]
# One lavender stalk each: (direction around, how far the tip leans out, length)
BOUQUET_LAVENDER = [(1.0, 1.3, 4.2), (2.5, 1.7, 3.9), (3.2, 1.2, 4.3),
                    (4.9, 1.6, 4.0), (5.7, 1.1, 4.2), (0.1, 1.9, 3.7)]

# --- shared by every flower ---
STEM_LENGTH = 3.5
STEM_RADIUS = 0.09


def rgb(r, g, b):
    """256-color code from red/green/blue levels, each 0 to 5."""
    return 16 + 36 * r + 6 * g + b


def normalize(v):
    """Scale a vector so its length is 1."""
    length = math.sqrt(v[0] ** 2 + v[1] ** 2 + v[2] ** 2)
    return (v[0] / length, v[1] / length, v[2] / length)


# Sunflower # 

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
                front = normalize((z_along * dx + z_across * tx,
                                   z_along * dy + z_across * ty,
                                   -1))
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


def stem_points(z):
    """A green stem hanging straight down at depth z (behind the flower head)."""
    points = []
    stem_green = rgb(0, 3, 0)
    steps = int(STEM_LENGTH / 0.04)
    for i in range(steps + 1):
        y = -0.3 - STEM_LENGTH * i / steps
        for k in range(12):
            a = 2 * math.pi * k / 12
            position = (STEM_RADIUS * math.cos(a), y, z + STEM_RADIUS * math.sin(a))
            points.append((position, (math.cos(a), 0, math.sin(a)), stem_green))
    return points


def sunflower_head():
    """Just the flower head (no stem), centered on the origin and facing the camera."""
    local = []
    local += sunflower_seeds()
    local += petal_layer(16, math.pi / 16, 1.35, 0.30, 0.08, 0.25,
                         (rgb(4, 3, 0), rgb(5, 3, 0), rgb(5, 4, 0)))      # back layer
    local += petal_layer(16, 0.0, 1.2, 0.28, 0.0, 0.15,
                         (rgb(5, 3, 0), rgb(5, 4, 0), rgb(5, 5, 0)))      # front layer
    local += sunflower_back()
    return local


def sunflower_points(center=(0.0, 0.0, 0.0), scale=1.0):
    """Build a whole sunflower once. center and scale let us place it later."""
    local = sunflower_head() + stem_points(0.25)

    cx, cy, cz = center
    return [((p[0] * scale + cx, p[1] * scale + cy, p[2] * scale + cz), n, c)
            for p, n, c in local]


# Rose #
def rose_petals():
    """Layers of curved petals. Inner layers curl shut into a bud, outer ones flare open."""
    points = []
    rng = random.Random(4)                              # same "random" rose every run
    layers = len(ROSE_LAYERS)

    for k, count in enumerate(ROSE_LAYERS):
        f = k / (layers - 1)                            # 0 = innermost layer, 1 = outermost
        radius = 0.35 + 0.95 * f                        # outer layers are wider
        height = 1.0 - 0.5 * f                          # inner layers stand taller
        closing = (1 - f) ** 1.5                        # how strongly the top curls inward
        half_width = 1.5 * math.pi / count              # petals overlap their neighbors

        for j in range(count):
            phi = GOLDEN_ANGLE * k + 2 * math.pi * j / count + rng.uniform(-0.15, 0.15)
            petal_height = height * rng.uniform(0.92, 1.08)
            petal_half_width = half_width * rng.uniform(0.9, 1.1)
            v_steps = max(6, int(radius * 1.3 * 2 * petal_half_width / 0.09))

            for iu in range(ROSE_STEPS + 1):
                s = iu / ROSE_STEPS                     # 0 at the base, 1 at the rim

                # How far from the center the petal is at this height, and how fast that changes.
                r = radius * (0.8 + 0.5 * s - 0.9 * closing * s * s) + 0.3 * f * s * s
                dr = radius * (0.5 - 1.8 * closing * s) + 0.6 * f * s
                h = petal_height * s

                # Full width until 60% of the way up, then a rounded top.
                outline = 1.0 if s < 0.6 else math.sqrt(max(0.0, 1 - ((s - 0.6) / 0.4) ** 2))

                inside = (rgb(3, 0, 0), rgb(4, 0, 0), rgb(5, 0, 1), rgb(5, 1, 2))
                outside = (rgb(2, 0, 0), rgb(3, 0, 0), rgb(4, 0, 1))
                inside_color = inside[0 if s < 0.3 else 1 if s < 0.65 else 2 if s < 0.9 else 3]
                outside_color = outside[0 if s < 0.3 else 1 if s < 0.65 else 2]

                for iv in range(v_steps + 1):
                    v = -1 + 2 * iv / v_steps           # -1 to +1 across the petal
                    a = phi + v * outline * petal_half_width
                    ca, sa = math.cos(a), math.sin(a)
                    position = (r * ca, r * sa, -h)     # -h because the camera is at -z

                    # The surface normal, plus a small sideways tilt so each petal has a ridge.
                    ridge = 0.4 * v * outline
                    inner = normalize((-petal_height * ca - ridge * sa,
                                       -petal_height * sa + ridge * ca,
                                       -dr))
                    outer = (-inner[0], -inner[1], -inner[2])
                    points.append((position, inner, inside_color))
                    points.append((position, outer, outside_color))
    return points


def rose_calyx():
    """The green cup of sepals under the flower, narrowing into the stem."""
    points = []
    green = rgb(1, 3, 0)
    for iu in range(21):
        s = iu / 20
        r = 0.9 * (1 - s) ** 0.5 + 0.09 * s             # wide at the flower, thin at the stem
        dr = -0.45 * (1 - s) ** -0.5 if s < 0.99 else -4.5
        z = 0.05 + 0.5 * s
        count = max(8, int(2 * math.pi * r / 0.07))
        for k in range(count):
            a = 2 * math.pi * k / count
            ca, sa = math.cos(a), math.sin(a)
            normal = normalize((0.5 * ca, 0.5 * sa, -dr))
            points.append(((r * ca, r * sa, z), normal, green))
    return points


def rose_head():
    """Just the rose head and its green cup (no stem), facing the camera."""
    return rose_petals() + rose_calyx()


def rose_points(center=(0.0, 0.0, 0.0), scale=1.0):
    """Build a whole rose once. center and scale let us place it later."""
    local = rose_head() + stem_points(0.55)

    cx, cy, cz = center
    return [((p[0] * scale + cx, p[1] * scale + cy, p[2] * scale + cz), n, c)
            for p, n, c in local]


# Lavender #
def cross(a, b):
    """The vector perpendicular to both a and b."""
    return (a[1] * b[2] - a[2] * b[1],
            a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0])


def stalk_position(base, lean_x, lean_z, length, t):
    """Where a stalk is at height t (0 = base, 1 = tip), and which way it points."""
    position = (base[0] + lean_x * t * t, base[1] + length * t, base[2] + lean_z * t * t)
    tangent = normalize((2 * lean_x * t, length, 2 * lean_z * t))
    return position, tangent


def side_directions(tangent):
    """Two directions that are perpendicular to the stalk and to each other."""
    n1 = normalize(cross(tangent, (0.0, 0.0, 1.0)))
    n2 = cross(tangent, n1)
    return n1, n2


def lavender_bud(center, axis, length, width, color):
    """One tiny bud: a small egg shape (ellipsoid) pointing along axis."""
    points = []
    e1 = normalize(cross(axis, (0.0, 0.0, 1.0)) if abs(axis[2]) < 0.9 else cross(axis, (1.0, 0.0, 0.0)))
    e2 = cross(axis, e1)
    for theta, count in ((0.0, 1), (math.pi / 3, 6), (2 * math.pi / 3, 6), (math.pi, 1)):
        for k in range(count):
            phi = 2 * math.pi * k / count
            st, ct = math.sin(theta), math.cos(theta)
            cp, sp = math.cos(phi), math.sin(phi)
            # Position on the egg, and the direction its surface faces there.
            position = tuple(center[i] + axis[i] * length * ct + e1[i] * width * st * cp
                             + e2[i] * width * st * sp for i in range(3))
            normal = normalize(tuple(axis[i] * ct / length + e1[i] * st * cp / width
                                     + e2[i] * st * sp / width for i in range(3)))
            points.append((position, normal, color))
    return points


def lavender_stalk(base, lean_x, lean_z, length, rng):
    """One stalk: a thin green stem with a spike of purple buds near the top."""
    points = []
    stem_green = rgb(1, 3, 1)
    stem_radius = 0.06

    # The stem, from the base all the way to the tip.
    steps = int(length / 0.03)
    for i in range(steps + 1):
        center, tangent = stalk_position(base, lean_x, lean_z, length, i / steps)
        n1, n2 = side_directions(tangent)
        for k in range(8):
            a = 2 * math.pi * k / 8
            ring = tuple(n1[j] * math.cos(a) + n2[j] * math.sin(a) for j in range(3))
            position = tuple(center[j] + stem_radius * ring[j] for j in range(3))
            points.append((position, ring, stem_green))

    # The spike: rings of buds, getting smaller and lighter toward the tip.
    for w in range(LAVENDER_WHORLS):
        u = w / (LAVENDER_WHORLS - 1)                   # 0 at the bottom of the spike, 1 at the tip
        t = 0.5 + 0.5 * u * 0.96
        center, tangent = stalk_position(base, lean_x, lean_z, length, t)
        n1, n2 = side_directions(tangent)
        spike_radius = 0.05 + 0.12 * math.sin(math.pi * min(1.0, u * 0.9 + 0.1))
        size = 1 - 0.5 * u
        colors = ((rgb(3, 1, 5), rgb(2, 0, 4)) if u < 0.4 else
                  (rgb(4, 2, 5), rgb(3, 1, 5)) if u < 0.8 else
                  (rgb(4, 3, 5), rgb(4, 2, 5)))

        for b in range(BUDS_PER_WHORL):
            a = 0.9 * w + 2 * math.pi * b / BUDS_PER_WHORL + rng.uniform(-0.2, 0.2)
            out = tuple(n1[j] * math.cos(a) + n2[j] * math.sin(a) for j in range(3))
            bud_center = tuple(center[j] + out[j] * spike_radius for j in range(3))
            axis = normalize(tuple(0.6 * out[j] + 0.8 * tangent[j] for j in range(3)))
            color = colors[0] if rng.random() < 0.65 else colors[1]
            points += lavender_bud(bud_center, axis, 0.15 * size, 0.075 * size, color)

    # One bud right at the tip.
    tip, tangent = stalk_position(base, lean_x, lean_z, length, 1.0)
    points += lavender_bud(tip, tangent, 0.12, 0.05, rgb(4, 3, 5))
    return points


def lavender_leaves(base_y, rng):
    """Thin, curved leaves fanning out from the base of the clump."""
    points = []
    leaf_green = rgb(2, 3, 2)
    for i in range(LEAF_COUNT):
        psi = 2 * math.pi * i / LEAF_COUNT + rng.uniform(-0.2, 0.2)
        dx, dz = math.cos(psi), math.sin(psi)           # direction the leaf points
        ax, az = -dz, dx                                # direction across the leaf
        reach = rng.uniform(0.9, 1.5)                   # how far it extends sideways
        rise = rng.uniform(1.4, 2.0)                    # how far it extends upward
        droop = rng.uniform(0.3, 0.6)

        for iu in range(25):
            u = iu / 24
            half_width = 0.07 * math.sin(math.pi * u) ** 0.6
            tangent = normalize((dx * reach, rise - 2 * droop * u, dz * reach))
            normal = normalize(cross(tangent, (ax, 0.0, az)))
            back = (-normal[0], -normal[1], -normal[2])
            for iv in range(5):
                v = -1 + 2 * iv / 4
                position = (dx * reach * u + ax * v * half_width,
                            base_y + rise * u - droop * u * u,
                            dz * reach * u + az * v * half_width)
                points.append((position, normal, leaf_green))
                points.append((position, back, leaf_green))
    return points


def lavender_points(center=(0.0, 0.0, 0.0), scale=1.0):
    """Build a small clump of lavender once. center and scale let us place it later."""
    rng = random.Random(11)                             # same "random" lavender every run
    base_y = -3.0
    local = []
    for lean_x, lean_z, length in LAVENDER_STALKS:
        base = (rng.uniform(-0.15, 0.15), base_y, rng.uniform(-0.15, 0.15))
        local += lavender_stalk(base, lean_x, lean_z, length, rng)
    local += lavender_leaves(base_y, rng)

    cx, cy, cz = center
    return [((p[0] * scale + cx, p[1] * scale + cy, p[2] * scale + cz), n, c)
            for p, n, c in local]


# Bouquet #
# Colors for the paper and ribbon (these need rgb(), so they live down here)
PAPER = (rgb(5, 4, 3), rgb(5, 3, 3))     # paper outside colors, alternating in folds
PAPER_INSIDE = rgb(4, 2, 2)
RIBBON = rgb(5, 0, 0)
RIBBON_DARK = rgb(3, 0, 0)


def place(points, origin=(0.0, 0.0, 0.0), scale=1.0, axes=None, keep=1.0, rng=None):
    """Move a shape: turn it with axes, resize it, move it to origin.
    keep < 1 randomly drops points (small shapes don't need as many)."""
    xa, ya, za = axes or ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
    placed = []
    for (px, py, pz), (nx, ny, nz), color in points:
        if keep < 1.0 and rng.random() > keep:
            continue
        position = (origin[0] + scale * (xa[0] * px + ya[0] * py + za[0] * pz),
                    origin[1] + scale * (xa[1] * px + ya[1] * py + za[1] * pz),
                    origin[2] + scale * (xa[2] * px + ya[2] * py + za[2] * pz))
        normal = (xa[0] * nx + ya[0] * ny + za[0] * nz,
                  xa[1] * nx + ya[1] * ny + za[1] * nz,
                  xa[2] * nx + ya[2] * ny + za[2] * nz)
        placed.append((position, normal, color))
    return placed


def facing_axes(direction, roll=0.0):
    """Axes that turn a flower head so its face points along direction.
    roll spins the head around its own face so the flowers don't all look alike."""
    zax = (-direction[0], -direction[1], -direction[2])     # "behind" the face
    up = (0.0, 1.0, 0.0) if abs(direction[1]) < 0.95 else (0.0, 0.0, -1.0)
    d = up[0] * zax[0] + up[1] * zax[1] + up[2] * zax[2]
    yax = normalize((up[0] - d * zax[0], up[1] - d * zax[1], up[2] - d * zax[2]))
    xax = cross(yax, zax)
    c, s = math.cos(roll), math.sin(roll)
    return (tuple(c * xax[i] + s * yax[i] for i in range(3)),
            tuple(-s * xax[i] + c * yax[i] for i in range(3)),
            zax)


def surface(fn, nu, nv, front, back=None):
    """Sample a two-sided surface. fn(u, v) takes two numbers from 0 to 1 and returns
    (position, normal). front/back are colors, or functions of (u, v) that return one."""
    points = []
    for i in range(nu + 1):
        u = i / nu
        for j in range(nv + 1):
            v = j / nv
            position, normal = fn(u, v)
            f = front(u, v) if callable(front) else front
            b = back if back is not None else f
            b = b(u, v) if callable(b) else b
            points.append((position, normal, f))
            points.append((position, (-normal[0], -normal[1], -normal[2]), b))
    return points


def blob(center, radius, color):
    """A small ball."""
    points = []
    for i in range(1, 12):
        theta = math.pi * i / 12
        for k in range(24):
            phi = 2 * math.pi * k / 24
            n = (math.sin(theta) * math.cos(phi), math.cos(theta), math.sin(theta) * math.sin(phi))
            points.append((tuple(center[j] + radius * n[j] for j in range(3)), n, color))
    return points


def stem_line(start, end, radius=0.085):
    """A straight green stem between two points."""
    points = []
    green = rgb(0, 3, 0)
    axis = tuple(end[i] - start[i] for i in range(3))
    length = math.sqrt(sum(a * a for a in axis))
    tangent = normalize(axis)
    n1, n2 = side_directions(tangent)
    steps = int(length / 0.03)
    for i in range(steps + 1):
        center = tuple(start[j] + axis[j] * i / steps for j in range(3))
        for k in range(8):
            a = 2 * math.pi * k / 8
            ring = tuple(n1[j] * math.cos(a) + n2[j] * math.sin(a) for j in range(3))
            points.append((tuple(center[j] + radius * ring[j] for j in range(3)), ring, green))
    return points


def paper_slope():
    """How fast the paper cone widens as it goes up."""
    return PAPER_RIM_RADIUS / (PAPER_RIM_Y - PAPER_APEX_Y)


def wrapping_paper():
    """A cone of paper with a wavy top edge and alternating folds."""
    k = paper_slope()

    def fn(u, v):
        a = 2 * math.pi * u
        rim = PAPER_RIM_Y + 0.14 * math.sin(3 * a) + 0.08 * math.sin(5 * a + 1.0)
        y = PAPER_APEX_Y + v * (rim - PAPER_APEX_Y)
        r = k * (y - PAPER_APEX_Y)
        return (r * math.cos(a), y, r * math.sin(a)), normalize((math.cos(a), -k, math.sin(a)))

    return surface(fn, 220, 36, lambda u, v: PAPER[int(u * 18) % 2], PAPER_INSIDE)


def inside_paper(points):
    """Drop any points that would poke out through the side of the paper.
    Below the paper's top edge, stems and leaves have to stay inside the cone."""
    k = paper_slope()
    kept = []
    for point in points:
        x, y, z = point[0]
        a = math.atan2(z, x)
        rim = PAPER_RIM_Y + 0.14 * math.sin(3 * a) + 0.08 * math.sin(5 * a + 1.0)
        if y < rim and math.hypot(x, z) > k * (y - PAPER_APEX_Y) - 0.05:
            continue
        kept.append(point)
    return kept


def ribbon_with_bow():
    """A ribbon band around the paper, with a bow at the front (the side facing the camera)."""
    k = paper_slope()
    r_band = k * (BAND_Y - PAPER_APEX_Y) + 0.03

    def band(u, v):
        a = 2 * math.pi * u
        y = BAND_Y + (v - 0.5) * 0.3
        r = k * (y - PAPER_APEX_Y) + 0.03
        return (r * math.cos(a), y, r * math.sin(a)), normalize((math.cos(a), -k, math.sin(a)))

    points = surface(band, 220, 5, RIBBON, RIBBON_DARK)

    # The bow sits where the paper faces the camera: straight toward -z.
    o, t, up = (0.0, 0.0, -1.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)
    p0 = (0.0, BAND_Y, -r_band)

    def at(radial, side, rise):
        """A point on the front of the bow: out from the paper, across, and up."""
        return tuple(p0[i] + o[i] * radial + t[i] * side + up[i] * rise for i in range(3))

    for side in (-1, 1):
        # Loops: two flat rings tilted upward.
        e1 = normalize(tuple(t[i] * side * math.cos(0.35) + up[i] * math.sin(0.35) for i in range(3)))
        e2 = cross(o, e1)
        center = at(0.08, side * 0.34, 0.08)

        def loop(u, v, e1=e1, e2=e2, center=center):
            a = 2 * math.pi * u
            s = 0.45 + 0.55 * v
            return (tuple(center[i] + e1[i] * 0.34 * s * math.cos(a) + e2[i] * 0.19 * s * math.sin(a)
                          for i in range(3)), o)
        points += surface(loop, 48, 4, RIBBON, RIBBON_DARK)

        # Tails: two ribbons hanging down along the paper.
        def tail(u, v, side=side):
            drop = u * 0.75
            across = side * (0.07 + 0.22 * u) + (v - 0.5) * 0.14 * (1 + 0.5 * u)
            return at(0.07 - k * drop, across, -drop), o
        points += surface(tail, 20, 4, RIBBON, RIBBON_DARK)

    points += blob(at(0.1, 0.0, 0.0), 0.12, RIBBON)       # the knot
    return points


def bouquet_points(center=(0.0, 0.0, 0.0), scale=1.0):
    """Build the whole bouquet once: paper, ribbon, stems, flower heads, lavender, leaves."""
    rng = random.Random(21)                            # same "random" bouquet every run
    base = BOUQUET_BASE
    heads = {"sunflower": (sunflower_head(), 0.12),    # the head, and how far back its stem starts
             "rose": (rose_head(), 0.55)}

    local = wrapping_paper() + ribbon_with_bow()

    for kind, lean, around, length, size, roll in BOUQUET_HEADS:
        # A longer stem would normally fan the flowers out wider. Steepen the lean so each
        # head stays above the same spot and only gets taller.
        longer = length + STEM_EXTRA
        lean = math.asin(math.sin(lean) * length / longer)
        length = longer
        d = (math.sin(lean) * math.cos(around), math.cos(lean), math.sin(lean) * math.sin(around))
        head, stem_back = heads[kind]
        position = tuple(base[i] + d[i] * length for i in range(3))
        keep = min(1.0, THIN * size * size)
        local += place(head, position, size, facing_axes(d, roll), keep, rng)
        local += inside_paper(stem_line(tuple(position[i] - d[i] * stem_back * size for i in range(3)), base))

    for around, lean, length in BOUQUET_LAVENDER:
        start = (base[0] + rng.uniform(-0.1, 0.1), base[1], base[2] + rng.uniform(-0.1, 0.1))
        local += inside_paper(lavender_stalk(start, lean * math.cos(around), lean * math.sin(around),
                                             length + STEM_EXTRA, rng))

    local += inside_paper(place(lavender_leaves(0.0, rng), base, 1.4))   # green filler around the rim

    return place(local, center, scale)


FLOWERS = {"sunflower": sunflower_points, "rose": rose_points,
           "lavender": lavender_points, "bouquet": bouquet_points}

# For each thing: (camera tilt, how high to lift it so it sits in the middle of the screen)
VIEWS = {"sunflower": (TILT, 0.8), "rose": (TILT, 0.8), "lavender": (TILT, 0.8),
         "bouquet": (BOUQUET_TILT, 0.0)}


# Background #
def background_colors(height):
    """One background color per terminal row, fading smoothly through BACKGROUND_STOPS."""
    colors = []
    segments = len(BACKGROUND_STOPS) - 1
    for row in range(height):
        t = row / max(1, height - 1) * segments
        i = min(int(t), segments - 1)
        f = t - i
        a, b = BACKGROUND_STOPS[i], BACKGROUND_STOPS[i + 1]
        r, g, bl = (round(a[k] + (b[k] - a[k]) * f) for k in range(3))
        colors.append(rgb(r, g, bl))
    return colors


def make_stars(width, height, count):
    """Pick fixed star positions once. Each star also gets its own twinkle timing."""
    rng = random.Random(5)
    return [(rng.randrange(width), rng.randrange(height), rng.uniform(0, 2 * math.pi))
            for _ in range(count)]


STAR_LOOKS = ((0.55, "*", rgb(5, 5, 5)),       # (twinkle level above this, character, color)
              (0.10, "+", rgb(4, 4, 5)),
              (-0.40, ".", rgb(3, 3, 4)))


def draw_stars(chars, colors, stars, frame):
    """Draw twinkling stars, only in empty cells so they stay behind the flowers."""
    for x, y, phase in stars:
        if chars[y][x] != " ":
            continue
        level = math.sin(frame * STAR_TWINKLE + phase)
        for threshold, char, color in STAR_LOOKS:
            if level > threshold:
                chars[y][x] = char
                colors[y][x] = color
                break


PETAL_COLORS = (rgb(5, 1, 2), rgb(5, 3, 4), rgb(5, 4, 1), rgb(3, 1, 5))   # rose, pink, sunflower, lavender


def make_petals(width, height, count):
    """Create petals at random spots. Each has a position, fall speed, sway timing and color."""
    rng = random.Random(9)
    return [[rng.uniform(0, width), rng.uniform(0, height),
             rng.uniform(0.08, 0.22), rng.uniform(0, 2 * math.pi), rng.choice(PETAL_COLORS)]
            for _ in range(count)]


def move_petals(petals, width, height, frame):
    """Let every petal fall a little, wobbling side to side. At the bottom it restarts at the top."""
    for petal in petals:
        petal[1] += petal[2]
        petal[0] += math.sin(frame * 0.08 + petal[3]) * 0.4
        if petal[1] >= height:
            petal[1] = 0.0
            petal[0] = random.uniform(0, width)


def draw_petals(chars, colors, petals, width, height):
    """Draw petals only in empty cells, so they pass behind the bouquet."""
    for x, y, speed, phase, color in petals:
        cx, cy = int(x) % width, int(y)
        if 0 <= cy < height and chars[cy][cx] == " ":
            chars[cy][cx] = "~" if int(y) % 2 else "*"
            colors[cy][cx] = color


# renderer #
def render_frame(points, tilt, spin, width, height, stars=None, backdrop=None, frame=0, petals=None):
    """Draw one frame of any list of points and return it as a string."""
    chars = [[" "] * width for _ in range(height)]
    colors = [[0] * width for _ in range(height)]
    depth = [[0.0] * width for _ in range(height)]     # stores 1/distance; bigger = closer

    # Work out the rotation numbers once per frame instead of once per point.
    cs, sn = math.cos(spin), math.sin(spin)
    ct, st = math.cos(tilt), math.sin(tilt)

    for (px, py, pz), (qx, qy, qz), color in points:
        # Spin around the vertical axis, then tilt toward the camera.
        # The normal goes first: if it faces away from the camera we skip the point.
        qx, qz = qx * cs + qz * sn, -qx * sn + qz * cs
        nx, ny, nz = qx, qy * ct - qz * st, qy * st + qz * ct
        if nz > 0:
            continue                                   # faces away from the camera
        px, pz = px * cs + pz * sn, -px * sn + pz * cs
        x, y, z = px, py * ct - pz * st, py * st + pz * ct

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

        facing_light = nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2]
        brightness = AMBIENT + (1 - AMBIENT) * max(facing_light, 0)
        index = max(1, min(len(SHADES) - 1, int(brightness * (len(SHADES) - 1))))
        chars[sy][sx] = SHADES[index]
        colors[sy][sx] = color

    if stars:
        draw_stars(chars, colors, stars, frame)
    if petals:
        draw_petals(chars, colors, petals, width, height)
    return to_string(chars, colors, backdrop)


def to_string(chars, colors, backdrop=None):
    """Turn the character and color grids into one printable string.
    backdrop is an optional list with one background color per row."""
    lines = []
    for y, (char_row, color_row) in enumerate(zip(chars, colors)):
        parts = []
        if backdrop:
            parts.append(f"\033[48;5;{backdrop[y]}m")   # paint this whole row's background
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
    tilt, lift = VIEWS[FLOWER]
    points = FLOWERS[FLOWER](center=(0.0, lift, 0.0))  # built once, reused every frame
    spin = 0.0
    frame = 0
    stars = make_stars(width, height, STAR_COUNT) if BACKGROUND else None
    backdrop = background_colors(height) if BACKGROUND else None
    petals = make_petals(width, height, PETAL_COUNT) if BACKGROUND else None

    sys.stdout.write("\033[2J\033[?25l")               # clear screen, hide cursor
    try:
        while True:
            start = time.time()
            nod = tilt + SWAY * math.sin(frame * SWAY_SPEED)     # the gentle back-and-forth nod
            if petals:
                move_petals(petals, width, height, frame)
            sys.stdout.write("\033[H" + render_frame(points, nod, spin, width, height,
                                                                  stars, backdrop, frame, petals))
            sys.stdout.flush()
            spin += SPIN_SPEED
            frame += 1
            time.sleep(max(0, 1 / FPS - (time.time() - start)))
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write("\033[?25h\033[0m\033[2J\033[H")   # show cursor, reset color, clean up


if __name__ == "__main__":
    main()