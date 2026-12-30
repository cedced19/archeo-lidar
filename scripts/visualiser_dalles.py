"""Produit une planche PNG par dalle MNT LiDAR HD de l'IGN.

    uv run python scripts/visualiser_dalles.py [--source export.zip] [--sortie visualisations]

La source est soit l'archive téléchargée sur cartes.gouv.fr (lue sans
décompression), soit un dossier contenant les .tif.
"""

import argparse
import csv
import json
import re
import tomllib
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import rasterio
from matplotlib.cm import ScalarMappable
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import Rectangle
from scipy.ndimage import gaussian_filter, uniform_filter

RACINE = Path(__file__).resolve().parent.parent
MOTIF = re.compile(r"LHD_FXX_(\d{4})_(\d{4})_MNT_O_0M50_LAMB93_IGN69\.tif$")

COTE = 1000            # côté d'une dalle (m)
SIGMA_M = 6            # lissage du relief de référence (m)
MICRO_MAX = 1.0        # bornes du micro-relief affiché (m)
AZIMUTS = {315: 0.4, 270: 0.2, 0: 0.2, 45: 0.2}  # azimut du soleil -> poids
HAUTEUR_SOLEIL = 40    # degrés

ENCRE, ENCRE_2 = "#191919", "#666666"
# Altitude : une seule teinte, clair -> foncé. Micro-relief : deux teintes, gris neutre à zéro.
ALTITUDE = LinearSegmentedColormap.from_list("altitude", ["#fff8ec", "#f3d3a4", "#d99a5b", "#a8622f"])
MICRO = LinearSegmentedColormap.from_list(
    "micro", ["#0e3d7e", "#257de0", "#efefef", "#dc3c3d", "#7e1516"])
HALO = [pe.withStroke(linewidth=3, foreground="white")]


# --- Lecture -----------------------------------------------------------------

def lister_dalles(source):
    """Renvoie [(identifiant, chemin lisible par GDAL, métadonnées JSON)]."""
    dalles = []
    if source.is_dir():
        for tif in source.rglob("*.tif"):
            if m := MOTIF.search(tif.name):
                meta = tif.with_suffix(".json")
                texte = meta.read_text(encoding="utf-8") if meta.exists() else "{}"
                dalles.append((f"{m[1]}_{m[2]}", str(tif), json.loads(texte)))
    else:
        with zipfile.ZipFile(source) as z:
            noms = set(z.namelist())
            for nom in noms:
                if m := MOTIF.search(nom):
                    meta = nom[:-4] + ".json"
                    texte = z.read(meta) if meta in noms else "{}"
                    chemin = f"/vsizip/{source.resolve().as_posix()}/{nom}"
                    dalles.append((f"{m[1]}_{m[2]}", chemin, json.loads(texte)))
    return sorted(dalles, key=lambda d: d[0])


def lire(chemin):
    """Altitudes (m, NaN si absence de donnée) et pas de la grille (m)."""
    with rasterio.open(chemin) as src:
        z = src.read(1).astype("float64")
        if src.nodata is not None:
            z[z == src.nodata] = np.nan
        return z, src.res[0]


# --- Calculs -----------------------------------------------------------------

def gradient(z, pas):
    """Pentes (dz/dx vers l'est, dz/dy vers le nord)."""
    d_ligne, d_col = np.gradient(z, pas)
    return d_col, -d_ligne


def ombrage(z, pas):
    """Ombrage de Lambert combinant plusieurs directions de lumière, dans [0, 1]."""
    gx, gy = gradient(z, pas)
    norme = np.sqrt(1 + gx**2 + gy**2)
    h = np.radians(HAUTEUR_SOLEIL)
    total = np.zeros_like(z)
    for azimut, poids in AZIMUTS.items():
        a = np.radians(azimut)
        lumiere = (np.sin(h) - np.cos(h) * (gx * np.sin(a) + gy * np.cos(a))) / norme
        total += poids * np.clip(lumiere, 0, 1)
    return total


def micro_relief(z, pas):
    """Écart entre le terrain et le même terrain lissé (filtre gaussien).

    La dalle est prolongée par symétrie centrale : la pente se poursuit au-delà du
    bord, ce qui évite une fausse bosse ou un faux creux le long du cadre.
    """
    sigma = SIGMA_M / pas
    marge = int(4 * sigma)
    valide = np.isfinite(z)
    plein = np.where(valide, z, np.nanmean(z))
    etendu = np.pad(plein, marge, mode="reflect", reflect_type="odd")
    poids = np.pad(valide.astype("float64"), marge, mode="reflect")
    lisse = gaussian_filter(etendu * poids, sigma) / np.maximum(gaussian_filter(poids, sigma), 1e-9)
    return np.where(valide, z - lisse[marge:-marge, marge:-marge], np.nan)


def rugosite(z, pas, cote=5):
    """Écart-type (cm) des altitudes autour d'un plan ajusté sur des carrés de `cote` mètres.

    Renvoie la médiane des carrés quasi plats (< 5°) et celle des versants (20 à 35°).
    Le résultat cumule bruit de mesure et irrégularités réelles du sol.
    """
    k = int(cote / pas)
    nl, nc = z.shape[0] // k, z.shape[1] // k
    blocs = z[:nl * k, :nc * k].reshape(nl, k, nc, k).swapaxes(1, 2).reshape(-1, k * k)
    blocs = blocs[np.isfinite(blocs).all(axis=1)]
    y, x = np.mgrid[:k, :k] * pas
    a = np.c_[x.ravel(), y.ravel(), np.ones(k * k)]
    plans, *_ = np.linalg.lstsq(a, blocs.T, rcond=None)
    ecart = 100 * np.sqrt(((blocs - (a @ plans).T) ** 2).sum(axis=1) / (k * k - 3))
    pente = np.degrees(np.arctan(np.hypot(plans[0], plans[1])))
    return [round(float(np.median(ecart[c])), 1) if c.any() else ""
            for c in (pente < 5, (pente > 20) & (pente < 35))]


def statistiques(ident, z, pas, meta):
    gx, gy = gradient(z, pas)
    pente = np.degrees(np.arctan(np.hypot(gx, gy)))
    pente = pente[np.isfinite(pente)]
    m = meta.get("metadata", {})
    plat, versant = rugosite(z, pas)
    return {
        "dalle": ident,
        "altitude_min_m": round(float(np.nanmin(z)), 1),
        "altitude_moy_m": round(float(np.nanmean(z)), 1),
        "altitude_max_m": round(float(np.nanmax(z)), 1),
        "denivele_m": round(float(np.nanmax(z) - np.nanmin(z)), 1),
        "pente_mediane_deg": round(float(np.median(pente)), 1),
        "part_pente_inf_5deg_pct": round(100 * float(np.mean(pente < 5)), 1),
        "part_pente_sup_30deg_pct": round(100 * float(np.mean(pente > 30)), 1),
        "rugosite_plat_cm": plat,
        "rugosite_versant_cm": versant,
        "pixels_sans_donnee": int(np.isnan(z).sum()),
        "points_lidar": m.get("nombre_points", ""),
        "acquisition": m.get("date_fin_acquisition", ""),
    }


def altitude_en(z, pas, point, rayon=0.5):
    """Médiane des altitudes dans un carré de demi-côté `rayon` autour de [E, N]."""
    e, n = point
    c, l = int(e / pas), int((COTE - n) / pas)
    r = int(rayon / pas)
    return float(np.nanmedian(z[max(0, l - r):l + r + 1, max(0, c - r):c + r + 1]))


def zoom_auto(micro, pas, cote=300):
    """Sans annotation : fenêtre où le micro-relief varie le plus."""
    n = int(cote / pas)
    energie = uniform_filter(np.nan_to_num(np.clip(micro, -2, 2)) ** 2, n)
    m = n // 2
    l, c = np.unravel_index(np.argmax(energie[m:-m, m:-m]), energie[m:-m, m:-m].shape)
    return {"centre": [(c + m) * pas, COTE - (l + m) * pas], "cote": cote,
            "titre": "Zone au micro-relief le plus marqué"}


# --- Dessin ------------------------------------------------------------------

def fr(x):
    return f"{x:g}".replace(".", ",")


def date_fr(iso):
    return "/".join(reversed(iso.split("-")))



def teinter(z, ombre, bornes):
    """Couleur d'altitude multipliée par l'ombrage."""
    rvb = ALTITUDE(Normalize(*bornes)(z))[..., :3]
    # 0.92 sur terrain plat ; plafonné à 1 pour ne pas déformer la teinte.
    lumiere = np.clip(0.1 + 0.82 * ombre / np.sin(np.radians(HAUTEUR_SOLEIL)), 0, 1)
    rvb = rvb * lumiere[..., None]
    rvb[~np.isfinite(z)] = 1
    return rvb


def echelle(ax, x, y, longueur):
    ax.plot([x, x + longueur], [y, y], color=ENCRE, lw=3, solid_capstyle="butt",
            path_effects=[pe.withStroke(linewidth=6, foreground="white")])
    ax.text(x + longueur / 2, y + longueur * 0.06, f"{longueur} m",
            ha="center", va="bottom", fontsize=9, color=ENCRE, path_effects=HALO)


def poser_reperes(ax, reperes, xlim, ylim, taille):
    """Point + nom, placé à droite, à gauche près du bord droit, ou en dessous ("bas")."""
    for e, n, texte, source, *cote in reperes:
        if not (xlim[0] <= e <= xlim[1] and ylim[0] <= n <= ylim[1]):
            continue
        dessous = "bas" in cote
        a_gauche = (e - xlim[0]) / (xlim[1] - xlim[0]) > 0.72
        ax.plot(e, n, "o", ms=6, mfc="white" if source == "relief" else ENCRE, mec=ENCRE, mew=1.3,
                path_effects=[pe.withStroke(linewidth=3.5, foreground="white")])
        ax.annotate(texte, (e, n), textcoords="offset points",
                    xytext=(0, -8) if dessous else (-8 if a_gauche else 8, 0),
                    ha="center" if dessous else "right" if a_gauche else "left",
                    va="top" if dessous else "center", fontsize=taille,
                    style="italic" if source == "relief" else "normal",
                    color=ENCRE, path_effects=HALO, annotation_clip=True)


def planche(ident, z, pas, meta, note, bornes, sortie):
    ombre, micro = ombrage(z, pas), micro_relief(z, pas)
    zoom = note.get("zoom") or zoom_auto(micro, pas)
    reperes = note.get("reperes", [])
    x0, y1 = (int(v) for v in ident.split("_"))
    y0 = y1 - 1
    cadre = (0, COTE, 0, COTE)

    fig = plt.figure(figsize=(16, 11.2), facecolor="white")
    ax = fig.add_axes([0.035, 0.085, 0.58, 0.8286])
    ax_micro = fig.add_axes([0.655, 0.5245, 0.272, 0.3886])
    ax_zoom = fig.add_axes([0.655, 0.085, 0.272, 0.3886])

    fig.text(0.035, 0.965, note.get("titre", f"Dalle {x0}-{y1}"), fontsize=20, weight="bold", color=ENCRE)
    m = meta.get("metadata", {})
    fig.text(0.035, 0.94, f"Dalle LiDAR HD {x0}-{y1}  ·  1 km × 1 km, pas de {fr(pas)} m  ·  "
             f"altitudes {np.nanmin(z):.0f} à {np.nanmax(z):.0f} m (IGN69)"
             + (f"  ·  vol du {date_fr(m['date_fin_acquisition'])}" if "date_fin_acquisition" in m else ""),
             fontsize=11, color=ENCRE_2)

    # Carte principale
    ax.imshow(teinter(z, ombre, bornes), extent=cadre, interpolation="antialiased")
    axe = (np.arange(z.shape[1]) + 0.5) * pas
    lisse = gaussian_filter(np.where(np.isfinite(z), z, np.nanmean(z)), 2 / pas)
    niveaux = np.arange(np.floor(np.nanmin(z) / 10) * 10, np.nanmax(z) + 10, 10)
    pas_c = 4  # une maille sur quatre suffit pour des courbes tous les 10 m
    for niv, lw, alpha in ((niveaux, 0.4, 0.45), (niveaux[niveaux % 50 == 0], 1.0, 0.75)):
        if len(niv):
            cs = ax.contour(axe[::pas_c], COTE - axe[::pas_c], lisse[::pas_c, ::pas_c],
                            levels=niv, colors="#4a2a12", linewidths=lw, alpha=alpha)
    if (niveaux % 50 == 0).any():
        ax.clabel(cs, fmt="%d m", fontsize=8)
    ax.set(xlim=(0, COTE), ylim=(0, COTE))
    ticks = np.arange(0, COTE + 1, 200)
    ax.set_xticks(ticks, [fr(x0 + t / 1000) for t in ticks])
    ax.set_yticks(ticks[1:-1], [fr(y0 + t / 1000) for t in ticks[1:-1]], rotation=90, va="center")
    ax.tick_params(labelsize=8, colors=ENCRE_2, length=3)
    ax.set_xlabel("X Lambert-93 (km)", fontsize=9, color=ENCRE_2, loc="left")
    ax.set_ylabel("Y Lambert-93 (km)", fontsize=9, color=ENCRE_2, loc="bottom")
    ce, cn = zoom["centre"]
    d = zoom["cote"] / 2
    ce, cn = (min(max(v, d), COTE - d) for v in (ce, cn))
    ax.add_patch(Rectangle((ce - d, cn - d), 2 * d, 2 * d, fill=False, ec="white", lw=3.2))
    ax.add_patch(Rectangle((ce - d, cn - d), 2 * d, 2 * d, fill=False, ec=ENCRE, lw=1.4))
    poser_reperes(ax, reperes, (0, COTE), (0, COTE), 10.5)
    echelle(ax, 770, 25, 200)
    ax.annotate("N", (965, 975), (965, 925), ha="center", va="center", fontsize=11, weight="bold",
                color=ENCRE, path_effects=HALO, arrowprops=dict(arrowstyle="-|>", color=ENCRE, lw=1.5))

    # Micro-relief
    ax_micro.imshow(micro, cmap=MICRO, vmin=-MICRO_MAX, vmax=MICRO_MAX, extent=cadre,
                    interpolation="antialiased")
    ax_micro.set_title("Micro-relief : creux (bleu) et bosses (rouge)", fontsize=11, loc="left", color=ENCRE)

    # Zoom : ombrage renforcé par le micro-relief
    l0, l1 = int((COTE - cn - d) / pas), int((COTE - cn + d) / pas)
    c0, c1 = int((ce - d) / pas), int((ce + d) / pas)
    gris = np.clip(0.75 * ombre + 0.4 * np.clip(micro / 1.5 + 0.5, 0, 1), 0, 1)
    ax_zoom.imshow(gris[l0:l1, c0:c1], cmap="gray", vmin=0.1, vmax=0.95,
                   extent=(ce - d, ce + d, cn - d, cn + d), interpolation="bicubic")
    ax_zoom.set(xlim=(ce - d, ce + d), ylim=(cn - d, cn + d))
    ax_zoom.set_title(f"Zoom : {zoom['titre']} ({2 * d:.0f} m de côté)", fontsize=11, loc="left", color=ENCRE)
    poser_reperes(ax_zoom, reperes, ax_zoom.get_xlim(), ax_zoom.get_ylim(), 9)
    echelle(ax_zoom, ce - d * 0.93, cn - d * 0.92, 50)

    for a in (ax_micro, ax_zoom):
        a.set_xticks([]), a.set_yticks([])
    for a in (ax, ax_micro, ax_zoom):
        for bord in a.spines.values():
            bord.set(color=ENCRE_2, linewidth=0.8)

    # Échelles de couleur, au même rang que leur carte
    barre = fig.colorbar(ScalarMappable(Normalize(-MICRO_MAX, MICRO_MAX), MICRO),
                         cax=fig.add_axes([0.935, 0.5245, 0.01, 0.3886]), extend="both",
                         ticks=[-1, -0.5, 0, 0.5, 1], format=lambda v, _: fr(v))
    barre.set_label("écart au terrain lissé (m)", fontsize=9, color=ENCRE_2)
    barre_alt = fig.colorbar(ScalarMappable(Normalize(*bornes), ALTITUDE),
                             orientation="horizontal",
                             cax=fig.add_axes([0.395, 0.056, 0.22, 0.011]))
    fig.text(0.388, 0.0615, "altitude (m)", fontsize=9, color=ENCRE_2, ha="right", va="center")
    for b in (barre, barre_alt):
        b.ax.tick_params(labelsize=8, colors=ENCRE_2, length=3)
        b.outline.set_visible(False)

    legende = "Courbes tous les 10 m."
    if reperes:
        legende += " Point plein : nom ou objet IGN ; point évidé, italique : forme lue dans le relief."
    fig.text(0.035, 0.012, f"{legende}  Données : IGN, MNT LiDAR HD, Licence Ouverte 2.0.",
             fontsize=9, color=ENCRE_2)
    fig.savefig(sortie / f"{ident}.png", dpi=150)
    plt.close(fig)


def assemblage(vignettes, bornes, sortie):
    """Carte de situation des dalles, à leur vraie position."""
    coins = [tuple(int(v) for v in ident.split("_")) for ident, _ in vignettes]
    xs, ys = [c[0] for c in coins], [c[1] for c in coins]
    larg, haut = max(xs) + 1 - min(xs), max(ys) + 1 - min(ys)
    ech = 12 / max(larg, haut)
    fig, ax = plt.subplots(figsize=(larg * ech + 1.6, haut * ech + 1.2), layout="constrained")
    for (x, y), (ident, image) in zip(coins, vignettes):
        ax.imshow(image, extent=(x, x + 1, y - 1, y), interpolation="antialiased")
        ax.add_patch(Rectangle((x, y - 1), 1, 1, fill=False, ec=ENCRE, lw=0.8))
        ax.text(x + 0.04, y - 0.05, f"{x}-{y}", va="top", fontsize=11, weight="bold",
                color=ENCRE, path_effects=HALO)
    ax.set(xlim=(min(xs) - 0.1, max(xs) + 1.1), ylim=(min(ys) - 1.1, max(ys) + 0.1), aspect="equal")
    ax.set_xticks(range(min(xs), max(xs) + 2)), ax.set_yticks(range(min(ys) - 1, max(ys) + 1))
    ax.grid(color="#dddddd", lw=0.6), ax.set_axisbelow(True)
    ax.tick_params(labelsize=9, colors=ENCRE_2, length=0)
    ax.set_xlabel("X Lambert-93 (km)", color=ENCRE_2), ax.set_ylabel("Y Lambert-93 (km)", color=ENCRE_2)
    for bord in ax.spines.values():
        bord.set_visible(False)
    b = fig.colorbar(ScalarMappable(Normalize(*bornes), ALTITUDE), ax=ax, shrink=0.6, pad=0.01)
    b.set_label("altitude (m)", color=ENCRE_2), b.outline.set_visible(False)
    b.ax.tick_params(labelsize=9, colors=ENCRE_2)
    ax.set_title("Position des dalles", loc="left", fontsize=16, weight="bold", color=ENCRE)
    fig.savefig(sortie / "assemblage.png", dpi=120)
    plt.close(fig)


# --- Enchaînement ------------------------------------------------------------

def resumer(dalle):
    ident, chemin, meta = dalle
    z, pas = lire(chemin)
    return statistiques(ident, z, pas, meta)


def traiter(args):
    (ident, chemin, meta), note, bornes, sortie = args
    z, pas = lire(chemin)
    planche(ident, z, pas, meta, note, bornes, sortie)
    mesures = []
    for m in note.get("mesures", []):
        haut, bas = (float(np.median([altitude_en(z, pas, p) for p in m[c]])) for c in ("haut", "bas"))
        distance = float(np.hypot(*(np.mean(m["haut"], axis=0) - np.mean(m["bas"], axis=0))))
        mesures.append({"dalle": ident, "mesure": m["nom"], "haut_m": round(haut, 1),
                        "bas_m": round(bas, 1), "difference_m": round(haut - bas, 1),
                        "distance_m": round(distance, 1), "pente_pct": round(100 * (haut - bas) / distance)})
    return mesures, (ident, teinter(z, ombrage(z, pas), bornes)[::5, ::5])


def ecrire_csv(chemin, lignes):
    if lignes:
        with chemin.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, lignes[0].keys(), lineterminator="\n")
            w.writeheader()
            w.writerows(lignes)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--source", type=Path, default=RACINE / "export.zip", help="archive .zip ou dossier de .tif")
    p.add_argument("--sortie", type=Path, default=RACINE / "visualisations")
    p.add_argument("--annotations", type=Path, default=RACINE / "annotations.toml")
    p.add_argument("--processus", type=int, default=4, help="dalles traitées en parallèle")
    a = p.parse_args()

    if not a.source.exists():
        p.error(f"source introuvable : {a.source}")
    dalles = lister_dalles(a.source)
    if not dalles:
        p.error(f"aucune dalle MNT LiDAR HD à 50 cm dans {a.source}")
    annotations = {}
    if a.annotations.exists():
        annotations = tomllib.loads(a.annotations.read_text(encoding="utf-8"))
    a.sortie.mkdir(parents=True, exist_ok=True)

    with ProcessPoolExecutor(a.processus) as pool:
        stats = list(pool.map(resumer, dalles))
        # Même échelle de couleur pour toutes les dalles, afin de pouvoir les comparer.
        bornes = (float(np.floor(min(s["altitude_min_m"] for s in stats) / 10) * 10),
                  float(np.ceil(max(s["altitude_max_m"] for s in stats) / 10) * 10))
        taches = [(d, annotations.get(d[0], {}), bornes, a.sortie) for d in dalles]
        mesures, vignettes = [], []
        for m, v in pool.map(traiter, taches):
            mesures += m
            vignettes.append(v)
            print(f"  {v[0]}.png")
    assemblage(vignettes, bornes, a.sortie)
    ecrire_csv(a.sortie / "statistiques.csv", stats)
    ecrire_csv(a.sortie / "mesures.csv", mesures)
    print(f"{len(dalles)} dalles -> {a.sortie}")


if __name__ == "__main__":
    main()
