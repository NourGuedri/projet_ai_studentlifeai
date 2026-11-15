"""Extraction de caractéristiques (feature extraction) : photo -> vecteur de nombres.

Les algorithmes du cours (SVC, KNN, arbres, Random Forest, XGBoost) travaillent sur un tableau de
nombres, pas sur une image. Chaque photo est donc transformée en un vecteur de 554 valeurs :

    1. Prétraitement : transparence -> fond blanc, réduction, isolement du vêtement (écart au fond si le
       fond est uni, sinon k-means centré sur le vêtement), recadrage, redimensionnement 64 x 80
       (la taille des images du dataset).
    2. HOG (432)     : contours et orientations, pour reconnaître la forme (pantalon, robe, chemise...).
    3. Couleur (27)  : histogramme de teinte, proportions noir/blanc/gris, moyennes en HSV et Lab,
                       calculés UNIQUEMENT sur les pixels du vêtement (pas sur le fond).
    4. Forme (83)    : silhouette en grille 8 x 10, rapport largeur/hauteur, taux de remplissage.
    5. Texture (12)  : histogramme LBP (motifs locaux) et force des gradients.

Les mêmes fonctions servent à l'entraînement et à la prédiction : c'est indispensable.
"""
import numpy as np
from PIL import Image
from scipy import ndimage
from skimage.color import rgb2gray, rgb2hsv, rgb2lab
from sklearn.cluster import KMeans
from skimage.feature import hog, local_binary_pattern

FEATURE_VERSION = "v2"

CANON_W, CANON_H = 64, 80            # taille canonique (portrait, comme le dataset)
MAX_SIDE = 160                       # les grandes photos sont réduites d'abord
BG_DISTANCE = 40                     # écart de couleur (0-255) au fond pour être « vêtement »

HOG_ORIENTATIONS, HOG_CELL, HOG_BLOCK = 9, (16, 16), (2, 2)
HUE_BINS = 12
GRID_W, GRID_H = 8, 10
LBP_POINTS, LBP_RADIUS = 8, 1

HOG_DIM, COLOR_DIM, SHAPE_DIM, TEXTURE_DIM = 432, 27, 83, 12
FEATURE_GROUPS = {
    "hog": slice(0, HOG_DIM),
    "color": slice(HOG_DIM, HOG_DIM + COLOR_DIM),
    "shape": slice(HOG_DIM + COLOR_DIM, HOG_DIM + COLOR_DIM + SHAPE_DIM),
    "texture": slice(HOG_DIM + COLOR_DIM + SHAPE_DIM, HOG_DIM + COLOR_DIM + SHAPE_DIM + TEXTURE_DIM),
}
N_FEATURES = HOG_DIM + COLOR_DIM + SHAPE_DIM + TEXTURE_DIM


# ------------------------------------------------------------------ 1. prétraitement
def load_rgb(file) -> np.ndarray:
    """Ouvre une image (chemin ou fichier) -> tableau uint8 (H, W, 3). La transparence devient du blanc."""
    img = Image.open(file)
    if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
        rgba = img.convert("RGBA")
        background = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
        img = Image.alpha_composite(background, rgba)
    img = img.convert("RGB")
    if max(img.size) > MAX_SIDE:
        img.thumbnail((MAX_SIDE, MAX_SIDE), Image.Resampling.LANCZOS)
    return np.asarray(img, dtype=np.uint8)


def _border_distance(rgb):
    """Écart de chaque pixel à la couleur du fond, estimée sur le cadre de l'image."""
    border = np.concatenate([rgb[:2].reshape(-1, 3), rgb[-2:].reshape(-1, 3),
                             rgb[:, :2].reshape(-1, 3), rgb[:, -2:].reshape(-1, 3)])
    background = np.median(border, axis=0)
    own = np.sqrt(((border.astype(np.float32) - background) ** 2).sum(axis=1))
    full = np.sqrt(((rgb.astype(np.float32) - background) ** 2).sum(axis=2))
    return full, float((own < BG_DISTANCE).mean())


def _clean(mask):
    return ndimage.binary_fill_holes(ndimage.binary_opening(mask, iterations=1))


def _center_cluster_mask(rgb):
    """Fond chargé (jardin, décor, personne) : on regroupe les pixels par couleur (k-means dans l'espace Lab)
    et on garde la couleur dominante au CENTRE de l'image, là où se trouve le vêtement."""
    h, w = rgb.shape[:2]
    scale = 64 / max(h, w)
    sh, sw = max(8, round(h * scale)), max(8, round(w * scale))
    small = np.asarray(Image.fromarray(rgb).resize((sw, sh), Image.Resampling.BILINEAR))
    lab = rgb2lab(small / 255.0).reshape(-1, 3)
    kmeans = KMeans(n_clusters=5, n_init=3, random_state=0).fit(lab)
    labels = kmeans.labels_.reshape(sh, sw)
    centers = kmeans.cluster_centers_

    box = labels[int(sh * .3):int(sh * .7), int(sw * .3):int(sw * .7)]
    counts = np.bincount(box.ravel(), minlength=5) / box.size
    main = int(counts.argmax())
    keep = [k for k in range(5)
            if k == main or counts[k] >= 0.25 or np.linalg.norm(centers[k] - centers[main]) < 18]
    small_mask = _clean(np.isin(labels, keep))

    # on garde la zone connectée qui recouvre le plus le centre de l'image
    zones, n = ndimage.label(small_mask)
    if n:
        centre_zone = zones[int(sh * .3):int(sh * .7), int(sw * .3):int(sw * .7)]
        sizes = np.bincount(centre_zone.ravel(), minlength=n + 1)
        sizes[0] = 0
        small_mask = zones == sizes.argmax()
    big = Image.fromarray((small_mask * 255).astype(np.uint8)).resize((w, h), Image.Resampling.BILINEAR)
    return np.asarray(big) > 127


def segment(rgb: np.ndarray):
    """Retourne (masque du vêtement, infos de qualité).
    Fond uni (cas du dataset) : écart à la couleur du fond. Fond chargé : k-means centré sur le vêtement."""
    distance, uniform_share = _border_distance(rgb)
    uniform = uniform_share >= 0.9
    mask = _clean(distance > BG_DISTANCE) if uniform else _center_cluster_mask(rgb)
    fraction = mask.mean()
    fallback = fraction < 0.03 or fraction > 0.92          # vêtement blanc sur fond blanc, photo sans fond...
    if fallback:
        h, w = mask.shape
        mask = np.zeros_like(mask)
        mask[int(h * .15):int(h * .85), int(w * .15):int(w * .85)] = True
    return mask, {"background": "uniform" if uniform else "cluttered", "fallback": bool(fallback),
                  "foreground_share": float(fraction)}


def foreground_mask(rgb: np.ndarray) -> np.ndarray:
    return segment(rgb)[0]


def _crop_and_resize(rgb, mask):
    ys, xs = np.where(mask)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    crop, crop_mask = rgb[y0:y1, x0:x1], mask[y0:y1, x0:x1]
    canon = np.asarray(Image.fromarray(crop).resize((CANON_W, CANON_H), Image.Resampling.BILINEAR))
    canon_mask = np.asarray(Image.fromarray((crop_mask * 255).astype(np.uint8))
                            .resize((CANON_W, CANON_H), Image.Resampling.BILINEAR)) > 127
    bbox_w, bbox_h = x1 - x0, y1 - y0
    return canon, canon_mask, bbox_w / bbox_h, crop_mask.mean(), mask.mean()


# ------------------------------------------------------------------ 2-5. caractéristiques
def hog_features(gray: np.ndarray) -> np.ndarray:
    return hog(gray, orientations=HOG_ORIENTATIONS, pixels_per_cell=HOG_CELL,
               cells_per_block=HOG_BLOCK, block_norm="L2-Hys", feature_vector=True)


def color_features(canon: np.ndarray, mask: np.ndarray) -> np.ndarray:
    pixels = canon[mask] if mask.sum() >= 20 else canon.reshape(-1, 3)
    rgb = (pixels / 255.0).reshape(-1, 1, 3)
    hsv = rgb2hsv(rgb).reshape(-1, 3)
    lab = rgb2lab(rgb).reshape(-1, 3)
    h, s, v = hsv[:, 0], hsv[:, 1], hsv[:, 2]
    n = len(hsv)

    chromatic = (s > 0.2) & (v > 0.2)
    hue_hist = np.histogram(h[chromatic], bins=HUE_BINS, range=(0, 1))[0] / n        # 12
    shares = [chromatic.mean(),                                                      # 4
              (v < 0.2).mean(),
              ((s < 0.15) & (v > 0.85)).mean(),
              ((s < 0.2) & (v >= 0.2) & (v <= 0.85)).mean()]
    lab_mean = lab.mean(axis=0) / np.array([100, 128, 128])                          # 3
    lab_std = lab.std(axis=0) / np.array([100, 128, 128])                            # 3
    rgb_median = np.median(pixels, axis=0) / 255.0                                   # 3
    sv_mean = [s.mean(), v.mean()]                                                   # 2
    return np.concatenate([hue_hist, shares, lab_mean, lab_std, rgb_median, sv_mean])


def shape_features(mask, aspect, fill, foreground_share) -> np.ndarray:
    cell_h, cell_w = CANON_H // GRID_H, CANON_W // GRID_W
    grid = mask.reshape(GRID_H, cell_h, GRID_W, cell_w).mean(axis=(1, 3)).ravel()    # 80
    return np.concatenate([grid, [aspect, fill, foreground_share]])                  # 83


def texture_features(gray: np.ndarray, mask: np.ndarray) -> np.ndarray:
    lbp = local_binary_pattern((gray * 255).astype(np.uint8), LBP_POINTS, LBP_RADIUS, method="uniform")
    region = mask if mask.sum() >= 20 else np.ones_like(mask)
    hist = np.histogram(lbp[region], bins=LBP_POINTS + 2, range=(0, LBP_POINTS + 2))[0]
    hist = hist / max(hist.sum(), 1)                                                 # 10
    gy, gx = np.gradient(gray)
    magnitude = np.sqrt(gx ** 2 + gy ** 2)[region]
    return np.concatenate([hist, [magnitude.mean(), magnitude.std()]])               # 12


def extract_with_quality(file):
    """Photo -> (vecteur de N_FEATURES valeurs, infos sur la qualité de la photo)."""
    rgb = load_rgb(file)
    mask, info = segment(rgb)
    canon, mask, aspect, fill, share = _crop_and_resize(rgb, mask)
    gray = rgb2gray(canon / 255.0)
    vector = np.concatenate([hog_features(gray), color_features(canon, mask),
                             shape_features(mask, aspect, fill, share), texture_features(gray, mask)])
    return vector.astype(np.float32), info


def extract_features(file) -> np.ndarray:
    """Photo -> vecteur de N_FEATURES (554) valeurs (float32)."""
    return extract_with_quality(file)[0]


def extract_many(paths, n_jobs=-1) -> np.ndarray:
    """Extraction en parallèle pour tout le dataset."""
    from joblib import Parallel, delayed
    rows = Parallel(n_jobs=n_jobs, batch_size=64)(delayed(extract_features)(p) for p in paths)
    return np.vstack(rows)
