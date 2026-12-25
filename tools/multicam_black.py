"""MultiCam Black: a drawn, seamless print, and the steps to lay it on a texture.

Colours, coverage and brightness come from the game's First Spear Strandhogg plate carrier (MultiCam Black). The items are
10% darker than that. All colours here are texture values from 0 to 255.
"""
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

SIZE = 2048  # of the print, which repeats
PIXELS_PER_METRE = 2792  # of the print
BASE, MID, LIGHT, DARK = np.array([[36.2, 36.4, 36.6], [44, 45, 45.2], [62, 61, 53], [30.5, 30.5, 30.7]])
CLOTH = 35.0  # median brightness of the Strandhogg's cloth
DARKER = 0.9
DIFFUSE = 0.8  # share of the texture that the Strandhogg's material shows (_DefVals)


def _noise(seed, size, aspect, sharp, tilt):
    fy, fx = np.fft.fftfreq(SIZE)[:, None] * SIZE, np.fft.fftfreq(SIZE)[None] * SIZE
    k = np.sqrt((fx * aspect + fy * tilt) ** 2 + fy**2) * size / SIZE
    band = np.exp(-np.log(np.maximum(k, 1e-6)) ** 2 / (2 * (sharp / 2) ** 2))
    band[0, 0] = 0
    out = np.fft.ifft2(np.fft.fft2(np.random.default_rng(seed).standard_normal((SIZE, SIZE))) * band).real
    return out / out.std()


def _shapes(seed, size, aspect, cover, cluster):
    n = _noise(seed, size, aspect, 1.0, 0.25) + 0.55 * _noise(seed + 1, size * 0.38, aspect * 0.8, 0.8, 0.25)
    n += cluster * _noise(seed + 2, size * 3.2, 1.4, 0.7, -0.3)
    return np.clip((n - np.quantile(n, 1 - cover)) / 0.05 + 0.5, 0, 1)[..., None]


def make_print():
    out = np.ones((SIZE, SIZE, 1)) * BASE * (1 + 0.05 * _noise(90, 700, 1.3, 1.3, 0)[..., None].clip(-2, 2))
    for colour, shapes in ((DARK, _shapes(10, 150, 1.9, 0.14, 0.7)), (MID, _shapes(20, 135, 1.8, 0.22, 0.8)), (LIGHT, _shapes(30, 120, 2.0, 0.175, 0.9))):
        out = out * (1 - shapes) + colour * shapes
    return out


def sample(pattern, x, y):
    return np.dstack([nd.map_coordinates(pattern[..., c], [y % SIZE, x % SIZE], order=1, mode="grid-wrap") for c in range(3)])


def uv_islands(vertices, uv, triangles, size=1024):
    """Island number of each triangle, and a map with island number + 1 per pixel (0 = unused)"""
    _, welded = np.unique(np.round(uv * 4096).astype(int), axis=0, return_inverse=True)
    welded = welded.ravel()
    edges = np.r_[triangles[:, [0, 1]], triangles[:, [1, 2]]]
    graph = coo_matrix((np.ones(len(edges)), (welded[edges[:, 0]], welded[edges[:, 1]])), shape=(welded.max() + 1,) * 2)
    _, part = connected_components(graph, directed=False)
    _, island = np.unique(part[welded[triangles[:, 0]]], return_inverse=True)
    image = Image.new("I", (size, size), 0)
    draw = ImageDraw.Draw(image)
    pixels = np.c_[uv[:, 0] * size, size - uv[:, 1] * size]
    for t, i in zip(triangles, island):
        draw.polygon([tuple(pixels[v]) for v in t], fill=int(i) + 1, outline=int(i) + 1)
    return pixels, island, np.array(image)


def lay_on_islands(vertices, uv, triangles, seed, size=1024):
    """Print coordinates per pixel: real size and upright on every island, whatever its scale and rotation in the texture.

    vertices: z is up.
    """
    pixels, island, ids = uv_islands(vertices, uv, triangles, size)
    nearest = nd.distance_transform_edt(ids == 0, return_distances=False, return_indices=True)
    ids = ids[nearest[0], nearest[1]]
    yy, xx = np.mgrid[:size, :size].astype(float)
    u, v = np.zeros_like(xx), np.zeros_like(xx)
    rng = np.random.default_rng(seed)
    for k in range(island.max() + 1):
        t = triangles[island == k]
        a, b, c = (vertices[t[:, j]] for j in range(3))
        p, q, r = (pixels[t[:, j]] for j in range(3))
        flat, solid = np.dstack([q - p, r - p]), np.dstack([b - a, c - a])
        area = np.linalg.det(flat)
        ok = abs(area) > 1e-6
        jacobian = np.zeros((3, 2))
        for f, s, w in zip(flat[ok], solid[ok], abs(area[ok])):
            jacobian += s @ np.linalg.inv(f) * w
        jacobian /= abs(area[ok]).sum() + 1e-9
        density = np.sqrt(abs(area).sum() / (np.linalg.norm(np.cross(b - a, c - a), axis=1).sum() + 1e-12))
        down = -jacobian[2]
        angle = np.arctan2(down[0], down[1]) if np.hypot(*down) * density > 0.3 else 0
        angle = np.round(angle / (np.pi / 2)) * np.pi / 2
        scale = PIXELS_PER_METRE / np.clip(density, 500, 2500)
        m = ids == k + 1
        centre = pixels[np.unique(t)].mean(0)
        dx, dy, offset = xx[m] - centre[0], yy[m] - centre[1], rng.uniform(0, SIZE, 2)
        u[m] = (dx * np.cos(angle) - dy * np.sin(angle)) * scale + offset[0]
        v[m] = (dx * np.sin(angle) + dy * np.cos(angle)) * scale + offset[1]
    return u, v, rng
