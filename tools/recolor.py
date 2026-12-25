"""Turn MultiCam cloth black. Weave, stitches, folds and shading stay; the camo print and its outlines go."""
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt, gaussian_filter, median_filter
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from UnityPy.helpers.MeshHelper import MeshHandler

LUMA = np.array([0.2126, 0.7152, 0.0722])
# Colours measured on the black Slick's texture (0-255), then made 10% darker twice
DARKEN = 0.9 * 0.9
CLOTH = np.array([46.0, 44.5, 45.0]) / 255 * DARKEN
STRAPS = np.array([60.0, 55.0, 52.0]) / 255 * DARKEN
VELCRO = np.array([57.0, 52.0, 48.5]) / 255 * DARKEN

# Pieces of the attachments texture that are not cloth or webbing and keep their colours (numbers from uv_islands)
KEEP = {
    "magazines": [21, 15, 64, 109, 157, 238, 207, 37, 262],
    "clips": [208, 130, 243, 213, 267, 245, 200, 215, 147, 112, 97, 53, 61, 57, 41, 272, 79],
    "carabiners": [44, 132],
    "cord": [83, 232],
    "tourniquet": [149, 151, 154, 170],
    "tape": [133, 134, 3, 183],
    "chemlights": [162, 7, 182, 269, 143],
    "black parts": [50, 126, 169, 46, 81, 104, 105, 74, 264, 230, 216, 191, 195, 56, 75, 10, 204, 219, 160, 188, 68, 73,
                    203, 209, 100, 123, 275, 254],
}


# Straps and velcro on the body texture, as polygons in pixels
BODY_STRAPS = [
    # Side panel, three rows and three columns
    [(37, 148), (90, 153), (409, 160), (409, 188), (180, 184), (42, 179)],
    [(36, 204), (130, 209), (409, 213), (408, 242), (130, 238), (34, 232)],
    [(31, 258), (130, 263), (409, 268), (408, 294), (130, 291), (29, 287)],
    [(60, 359), (90, 359), (91, 596), (60, 596)],
    [(121, 361), (151, 361), (153, 593), (121, 593)],
    [(182, 363), (212, 363), (212, 590), (182, 590)],
    # Back flap
    [(378, 428), (712, 428), (712, 459), (378, 459)],
    [(377, 488), (712, 488), (712, 518), (377, 518)],
    [(377, 545), (713, 545), (713, 574), (377, 574)],
    # Back
    [(394, 712), (741, 712), (741, 740), (394, 740)],
    [(396, 769), (739, 769), (739, 797), (396, 797)],
    # Cummerbund
    [(478, 832), (647, 832), (647, 861), (478, 861)],
    [(478, 888), (647, 888), (647, 918), (478, 918)],
    [(478, 943), (647, 943), (647, 972), (478, 972)],
    [(528, 24), (584, 24), (584, 52), (528, 52)],
    [(532, 80), (584, 80), (584, 109), (532, 109)],
    [(535, 136), (585, 136), (585, 166), (535, 166)],
    [(527, 314), (557, 314), (557, 367), (527, 367)],
    [(584, 313), (614, 313), (614, 367), (584, 367)],
    [(640, 313), (673, 313), (673, 367), (640, 367)],
    # Drag handle, chest, lower corners
    [(663, 134), (709, 134), (709, 160), (875, 160), (875, 134), (926, 134), (923, 177), (881, 211), (709, 211), (667, 172)],
    [(103, 819), (286, 819), (286, 879), (103, 879)],
    [(61, 969), (123, 970), (103, 1015), (51, 1003)],
    [(271, 970), (326, 966), (340, 998), (291, 1015)],
    # Loose straps
    [(428, 0), (503, 0), (503, 60), (428, 60)],
    [(473, 100), (524, 100), (524, 146), (473, 146)],
    [(6, 314), (57, 314), (57, 363), (6, 363)],
    [(63, 66), (96, 66), (96, 98), (63, 98)],
    [(832, 17), (879, 17), (879, 81), (832, 81)],
    [(849, 67), (903, 67), (903, 98), (849, 98)],
    [(906, 183), (938, 183), (938, 217), (906, 217)],
    [(969, 169), (1005, 169), (1005, 221), (969, 221)],
    [(966, 229), (996, 229), (996, 270), (966, 270)],
    [(858, 219), (935, 219), (935, 254), (858, 254)],
    [(838, 257), (865, 257), (865, 317), (838, 317)],
    [(883, 281), (932, 281), (932, 331), (883, 331)],
    [(512, 371), (609, 371), (609, 400), (512, 400)],
    [(376, 836), (463, 836), (463, 871), (376, 871)],
    [(394, 935), (436, 935), (436, 968), (394, 968)],
    [(361, 615), (391, 615), (391, 660), (361, 660)],
    [(655, 835), (703, 835), (703, 903), (655, 903)],
    [(662, 921), (686, 921), (686, 998), (662, 998)],
    [(901, 938), (938, 938), (938, 1015), (901, 1015)],
]
BODY_VELCRO = [
    # Chest
    [(63, 881), (327, 881), (327, 968), (63, 968)],
    [(20, 606), (37, 606), (37, 737), (57, 737), (57, 766), (331, 766), (331, 737), (354, 737), (354, 606), (369, 606),
     (369, 794), (21, 794)],
    [(294, 589), (310, 589), (310, 756), (294, 756)],
    # Back
    [(429, 622), (443, 622), (480, 660), (480, 676), (672, 676), (672, 625), (700, 625), (700, 709), (434, 709)],
    [(706, 818), (749, 818), (749, 893), (706, 893)],
]
# Straps, elastic cords and velcro among the attachments, as piece numbers
ATTACHMENT_STRAPS = [62, 59, 95, 180, 224, 231, 145, 142, 246, 228, 252, 205, 226, 222, 19, 47, 82, 186, 13, 51, 43, 179,
                     247, 248, 249, 241, 244, 196, 185, 128, 148, 40, 255, 253, 94, 102, 175, 250, 189, 270, 125, 101, 192]
ATTACHMENT_VELCRO = [184, 115, 131]


def flatten(rgb, cloth, straps, velcro):
    log = np.log(np.clip(rgb @ LUMA, 0.004, 1))

    def blur(a, r):
        return gaussian_filter(a * cloth, r) / np.maximum(gaussian_filter(cloth, r), 1e-3)

    # A median keeps the hard edges of the print in the base layer, so only thin things (weave, stitches) are left in fine
    y, x = np.mgrid[-3:4, -3:4]
    base = median_filter(log, footprint=x * x + y * y <= 10)
    fine = log - base
    wide = blur(base, 40)
    local = base - wide
    creases = gaussian_filter(np.minimum(local + 1.15, 0), 1.2)  # Far darker than any colour of the print
    folds = gaussian_filter(np.clip(local, -1.0, 0.6), 6) * 0.13
    broad = 0.2 * np.clip(wide - np.median(wide[cloth > 0.5]), -1.2, 0.6)
    shade = np.exp(0.8 * np.clip(fine, -1.2, 0.45) + 0.7 * creases + folds + broad)
    straps, velcro = (gaussian_filter(m.astype(float), 0.6)[..., None] for m in (straps, velcro))
    colour = CLOTH + (STRAPS - CLOTH) * straps + (VELCRO - CLOTH) * velcro
    return np.clip(shade[..., None] * colour, 0, 1)


def fill(polygons, shape):
    image = Image.new("1", (shape[1], shape[0]))
    for polygon in polygons:
        ImageDraw.Draw(image).polygon(polygon, fill=1)
    return np.asarray(image)


def body(rgba):
    cloth = (rgba[..., :3].max(-1) > 0.02).astype(float)
    return np.dstack([flatten(rgba[..., :3], cloth, fill(BODY_STRAPS, cloth.shape), fill(BODY_VELCRO, cloth.shape)), rgba[..., 3]])


def attachments(rgba, islands):
    # The space between pieces belongs to the nearest one, so nothing bleeds in at a distance
    nearest = distance_transform_edt(islands == 0, return_distances=False, return_indices=True)
    islands = islands[tuple(nearest)]
    cloth = 1.0 - np.isin(islands, sum(KEEP.values(), []))
    rgb = rgba[..., :3]
    black = flatten(rgb, cloth, np.isin(islands, ATTACHMENT_STRAPS), np.isin(islands, ATTACHMENT_VELCRO))
    return np.dstack([np.where(cloth[..., None] > 0.5, black, rgb), rgba[..., 3]])


def uv_islands(mesh, submesh=1, size=1024):
    """Number every separate piece of a submesh on its texture. 0 = empty."""
    handler = MeshHandler(mesh)
    handler.process()
    uv = np.array(handler.m_UV0)[:, :2]
    vertices = np.array(handler.m_Vertices)[:, :3]
    triangles = np.array(handler.get_triangles()[submesh])
    _, weld = np.unique(np.round(np.hstack([uv, vertices]), 5), axis=0, return_inverse=True)
    t = weld.ravel()[triangles]
    n = t.max() + 1
    edges = coo_matrix((np.ones(len(t) * 2), (np.r_[t[:, 0], t[:, 1]], np.r_[t[:, 1], t[:, 2]])), (n, n))
    _, group = connected_components(edges, False)
    _, number = np.unique(group[t[:, 0]], return_inverse=True)
    px = np.stack([(uv[:, 0] % 1) * size * 2, (1 - uv[:, 1] % 1) * size * 2], 1)
    image = Image.new("I", (size * 2, size * 2), 0)
    draw = ImageDraw.Draw(image)
    for triangle, i in zip(triangles, number):
        draw.polygon([tuple(px[v]) for v in triangle], fill=int(i) + 1, outline=int(i) + 1)
    return np.asarray(image)[1::2, 1::2].copy()
