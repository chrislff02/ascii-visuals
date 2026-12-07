import math
import shutil
import sys
import time

FPS = 30
SHADES = " .oO0@"          # dark -> bright
CAM_DIST = 10.0            # how far the camera sits from the shape
FOV = 2.5                  # bigger = shape fills more of the screen
LIGHT = (0.0, 0.7, -0.7)   # direction toward the light (up and toward the camera)

RING_RADIUS = 2.0          # distance from center to the middle of the tube
TUBE_RADIUS = 1.0          # thickness of the tube


def rgb(r, g, b):
    """Make a 256-color code from red/green/blue levels, each 0 to 5."""
    return 10 + 36 * r + 6 * g + b


def rotate(point, ax, ay):
    """Rotate a 3D point around the X axis by ax, then the Y axis by ay."""
    x, y, z = point
    y, z = y * math.cos(ax) - z * math.sin(ax), y * math.sin(ax) + z * math.cos(ax)
    x, z = x * math.cos(ay) + z * math.sin(ay), -x * math.sin(ay) + z * math.cos(ay)
    return x, y, z


def torus_points(step_theta=0.07, step_phi=0.025):
    """Build the donut once and return it as a list of (position, normal, color)."""
    points = []
    theta = 0.0
    while theta < 2 * math.pi:
        ct, st = math.cos(theta), math.sin(theta)
        phi = 0.0
        while phi < 2 * math.pi:
            cp, sp = math.cos(phi), math.sin(phi)
            ring = RING_RADIUS + TUBE_RADIUS * ct
            position = (ring * cp, TUBE_RADIUS * st, ring * sp)
            normal = (ct * cp, st, ct * sp)

            # Color shifts from pink to orange and back as we go around the ring.
            t = abs(2 * phi / (2 * math.pi) - 1)       # 0 to 1 and back to 0
            color = rgb(5, 1 + int(3 * t), int(3 * (1 - t)))

            points.append((position, normal, color))
            phi += step_phi
        theta += step_theta
    return points


def render_frame(points, ax, ay, width, height):
    """Draw one frame of any list of points and return it as a string."""
    chars = [[" "] * width for _ in range(height)]
    colors = [[0] * width for _ in range(height)]
    depth = [[0.0] * width for _ in range(height)]     # stores 1/distance; bigger = closer

    for position, normal, color in points:
        x, y, z = rotate(position, ax, ay)
        nx, ny, nz = rotate(normal, ax, ay)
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
    points = torus_points()                            # built once, reused every frame
    ax = ay = 0.0

    sys.stdout.write("\033[2J\033[?25l")               # clear screen, hide cursor
    try:
        while True:
            start = time.time()
            sys.stdout.write("\033[H" + render_frame(points, ax, ay, width, height))
            sys.stdout.flush()
            ax += 0.04
            ay += 0.07
            time.sleep(max(0, 1 / FPS - (time.time() - start)))
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write("\033[?25h\033[0m\033[2J\033[H")   # show cursor, reset color, clean up


if __name__ == "__main__":
    main()