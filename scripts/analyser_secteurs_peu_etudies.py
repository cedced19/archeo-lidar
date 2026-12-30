"""Analyse LiDAR des secteurs peu étudiés de Garrebourg : Schlossgarten, Schlossberg, Langenbust, Holtzacker.

    uv run python scripts/analyser_secteurs_peu_etudies.py

Entrées : garrebourg_MNT.zip (IGN), extrait OpenStreetMap et cadastre déjà enregistrés, photos aériennes
anciennes de l'IGN (sources/photos_aeriennes_ign), analyse_lidar/config.toml.
Sorties : figures et tableaux dans datasets/garrebourg/analyse_non_zones_recherchees/analyse_lidar/.
"""
import json
import tomllib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from rasterio.features import rasterize
from rasterio.transform import from_origin
from rasterio.warp import transform
from scipy.ndimage import gaussian_filter, gaussian_filter1d, maximum_filter1d

from analyser_garrebourg import DOSSIER, BLEU, JAUNE, ORANGE, ROUGE, SORTIE as GENERAL, chercher_tertres, lire_osm
from analyser_wasserwald import Terrain, echelle, ecrire, profil, tracer_profil
from visualiser_dalles import HALO

BASE = DOSSIER / "analyse_non_zones_recherchees"
SORTIE = BASE / "analyse_lidar"
PHOTOS = BASE / "sources" / "photos_aeriennes_ign"
ROSE = "#d6249f"
VUES = {"holtzacker": (440, 1330, 1080, 1860), "langenbust": (1420, 2830, 2080, 3630),
        "langenboest": (1530, 2260, 2060, 2900), "schlossberg": (300, 2000, 820, 2660),
        "schlossgarten": (1330, 1390, 1650, 1690)}


# --- Secteurs --------------------------------------------------------------------

def lire_cadastre(origine):
    """Lieux-dits du cadastre : (nom, contour en mètres locaux)."""
    f = DOSSIER / "schlossberg_sources" / "cadastre_lieux_dits_garrebourg.geojson"
    sortie = []
    for o in json.loads(f.read_text(encoding="utf-8"))["features"]:
        g = o["geometry"]
        for p in g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]:
            x, y = transform("EPSG:4326", "EPSG:2154", *zip(*[q[:2] for q in p[0]]))
            sortie.append((o["properties"].get("nom"), np.c_[x, y] - origine))
    return sortie


def masques(cfg, cadastre, forme):
    """Un masque au pas de 1 m par secteur et par témoin."""
    tr = from_origin(0, forme[0], 1, 1)
    sortie = {}
    for nom, s in (cfg["secteurs"] | cfg["temoins"]).items():
        if "cadre" in s:
            e0, n0, e1, n1 = s["cadre"]
            anneaux = [[(e0, n0), (e1, n0), (e1, n1), (e0, n1), (e0, n0)]]
        else:
            anneaux = [c.tolist() for n, c in cadastre if n == s["cadastre"]]
        sortie[nom] = rasterize([{"type": "Polygon", "coordinates": [a]} for a in anneaux], forme, transform=tr) > 0
    return sortie


# --- Rempart ou gradin ? -----------------------------------------------------------

def crete_continue(terrain, centre, r0, r1, seuil=.15, pas_m=2.0, tol_m=1.5):
    """Plus longue crête continue (m) tournant autour d'un point, et longueur du tour.

    Une crête est un sommet local qui dépasse d'au moins `seuil` le terrain situé vers l'intérieur, à moins
    de 6 m. Elle est continue si elle se décale de `tol_m` au plus d'une direction à la suivante.
    """
    n, r = int(np.pi * (r0 + r1) / pas_m), np.arange(r0, r1, .25)
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    t = np.stack([np.sin(a), np.cos(a)], -1)
    h = gaussian_filter1d(terrain.lire(terrain.z, np.array(centre) + r[None, :, None] * t[:, None]), 2, axis=1)
    i = np.arange(len(r))
    montee = np.max([h - h[:, np.maximum(i - k, 0)] for k in range(1, 24)], 0)
    pic = np.zeros_like(h, bool)
    pic[:, 1:-1] = (h[:, 1:-1] > h[:, :-2]) & (h[:, 1:-1] >= h[:, 2:])
    pic &= montee >= seuil
    chaine, mieux = np.zeros(len(r), int), 0
    for k in list(range(n)) * 2:                       # deux tours, pour les crêtes qui passent par le nord
        chaine = np.where(pic[k], maximum_filter1d(chaine, 2 * int(tol_m / .25) + 1) + 1, 0)
        mieux = max(mieux, chaine.max())
    return min(mieux, n) * pas_m, n * pas_m


def replats(terrain, centre, r0, r1, azimuts):
    """Distance et altitude du replat le plus net dans chaque direction."""
    r, sortie = np.arange(r0, r1, .25), []
    for a in np.radians(azimuts):
        t = np.array([np.sin(a), np.cos(a)])
        h = np.mean([terrain.lire(terrain.z, np.array(centre) + r[:, None] * t + d * np.array([-t[1], t[0]]))
                     for d in np.linspace(-1.5, 1.5, 5)], 0)
        h = gaussian_filter1d(h, 12)
        j = np.gradient(h, .25)[80:-80].argmax() + 80
        sortie.append((np.degrees(a), r[j], h[j]))
    return np.array(sortie)


def ligne_de_crete(terrain, n0=2150, n1=2790, e0=600, e1=690):
    """Profil de la crête du Schlossberg : point le plus haut de chaque rangée, du sud au nord."""
    n = np.arange(n0, n1, .5)
    e = np.arange(e0, e1, .5)
    g = gaussian_filter(terrain.lire(terrain.z, np.stack(np.meshgrid(e, n), -1)), 1.5)
    return n - n0, e[g.argmax(1)], g.max(1)


# --- Figures -----------------------------------------------------------------------

def sauver(fig, nom, dpi=120):
    fig.savefig(SORTIE / nom, dpi=dpi, bbox_inches="tight")
    plt.close(fig)


def cadrer(ax, e, barre=50):
    ax.set(xlim=e[::2], ylim=e[1::2], xticks=[], yticks=[])
    echelle(ax, barre)


def poser_cadastre(ax, cadastre, noms, e):
    for nom, c in cadastre:
        if nom in noms:
            ax.plot(*c.T, color="white", lw=3, alpha=.6)
            ax.plot(*c.T, color=BLEU, lw=1.6)


def poser_tertres(ax, t, taille=70):
    ax.scatter(*t[:, :2].T, s=taille, facecolors="none", linewidths=1.2, edgecolors=np.where(t[:, 4] > 0, ROUGE, JAUNE))


def photo(ax, nom, epoque, e):
    ax.imshow(plt.imread(PHOTOS / f"{nom}_{epoque}.png")[..., :3], extent=(e[0], e[2], e[1], e[3]))


def noter(ax, liste, taille=11):
    for texte, x, y in liste:
        ax.text(x, y, texte, fontsize=taille, ha="center", va="center", path_effects=HALO)


def fig_carte(terrain, cfg, cadastre, tertres):
    e = (300, 1300, 2150, 3650)
    fig, ax = plt.subplots(figsize=(11, 14), layout="constrained")
    terrain.fond(ax, e, .95)
    k = (tertres[:, 0] > e[0]) & (tertres[:, 0] < e[2]) & (tertres[:, 1] > e[1]) & (tertres[:, 1] < e[3])
    g = tertres[k, 4] > 0
    ax.plot(*tertres[k][~g, :2].T, ".", ms=2.5, color=JAUNE)
    ax.plot(*tertres[k][g, :2].T, ".", ms=4, color=ROUGE)
    for nom, s in cfg["secteurs"].items():
        if "cadre" in s:
            e0, n0, e1, n1 = s["cadre"]
            ax.add_patch(plt.Rectangle((e0, n0), e1 - e0, n1 - n0, fill=False, ec=ORANGE, lw=2))
            ax.text(e0 + 8, n1 - 10, nom, va="top", fontsize=11, path_effects=HALO)
        else:
            poser_cadastre(ax, cadastre, [s["cadastre"]], e)
            c = np.concatenate([c for n, c in cadastre if n == s["cadastre"]])
            ax.text(*(c.min(0) + c.max(0)) / 2, nom, ha="center", fontsize=11, path_effects=HALO)
    fig.legend(handles=[Line2D([], [], color=BLEU, lw=2, label="Lieu-dit du cadastre"),
                        Line2D([], [], color=ORANGE, lw=2, label="Rectangle ajouté"),
                        Line2D([], [], ls="", marker="o", color=ROUGE, label="Tertre groupé"),
                        Line2D([], [], ls="", marker="o", color=JAUNE, label="Tertre isolé (peu sûr)")],
               loc="outside lower center", ncol=4, frameon=False, fontsize=11)
    cadrer(ax, e, 200)
    sauver(fig, "01_carte_secteurs.png", 110)


def fig_holtzacker(terrain, cfg, cadastre, coupes):
    e, z = VUES["holtzacker"], (550, 1370, 830, 1580)
    fig = plt.figure(figsize=(15, 21), layout="constrained")
    g = fig.add_gridspec(4, 2, height_ratios=[4.2, 3, 3, 1.2])
    ax = fig.add_subplot(g[0, :])
    terrain.fond(ax, e, 1.1)
    poser_cadastre(ax, cadastre, ["HOLZACKER"], e)
    ax.add_patch(plt.Rectangle(z[:2], z[2] - z[0], z[3] - z[1], fill=False, ec=ORANGE, lw=2))
    noter(ax, [["Holtzacker (cadastre)", 760, 1690], ["Terrasses", 620, 1720], ["Maisons récentes", 880, 1775],
               ["Zone agrandie", 700, 1590]])
    ax.set_title("Holtzacker : des terrasses de culture en éventail", loc="left", fontsize=14)
    cadrer(ax, e)
    vues = [fig.add_subplot(g[i, j]) for i in (1, 2) for j in (0, 1)]
    titres = ["Relief seul", "Levées relevées à l'œil", "Même endroit, photo de 1950-1965", "Même endroit, photo de 1965-1980"]
    for i, (a, t) in enumerate(zip(vues, titres)):
        if i < 2:
            terrain.fond(a, z, 1.1)
        else:
            photo(a, "holtzacker", ("1950-1965", "1965-1980")[i - 2], e)
        if i:
            for nom, q in cfg["levees"].items():
                q = np.array(q, float)
                a.plot(*q.T, color="white", lw=3, alpha=.5)
                a.plot(*q.T, color=ROSE, lw=1.6)
                if i == 1:
                    a.text(*(q[len(q) // 2] + 5), nom, fontsize=13, color=ROSE, path_effects=HALO)
        a.set_title(t, loc="left", fontsize=13)
        cadrer(a, z, 20)
    bas = g[3, :].subgridspec(1, 4).subplots()
    for a, nom in zip(bas, ["Levée A", "Levée B", "Levée C", "Levée F"]):
        tracer_profil(a, *coupes[nom])
        a.set_title("Coupe : " + nom[0].lower() + nom[1:], loc="left", fontsize=11)
    sauver(fig, "02_holtzacker.png", 95)


def fig_schlossberg(terrain, crete):
    e, (s, est, z) = VUES["schlossberg"], crete
    fig = plt.figure(figsize=(14, 12.2), layout="constrained")
    g = fig.add_gridspec(2, 2, height_ratios=[4, 1.1])
    axes = [fig.add_subplot(g[0, i]) for i in (0, 1)]
    terrain.fond(axes[0], e, 1.1)
    photo(axes[1], "schlossberg", "1950-1965", e)
    axes[0].plot(est, s + 2150, color=ROSE, lw=1.3, ls=(0, (4, 2)))
    noter(axes[0], [["Barre rocheuse", 725, 2450], ["Crête", 690, 2310], ["Chemins et\nchemins creux", 500, 2350],
                    ["Talus", 460, 2275], ["Chemin", 405, 2205], ["Terrasses", 720, 2040], ["Route", 570, 2115]])
    axes[0].set_title("Schlossberg : relief LiDAR", loc="left", fontsize=13)
    axes[1].set_title("Photo de 1950-1965", loc="left", fontsize=13)
    for a in axes:
        cadrer(a, e)
    a = fig.add_subplot(g[1, :])
    a.plot(s, z, color=ROSE, lw=1.6)
    for texte, x, y in (("Fente entre deux rochers", 266, 280), ("Fin de la barre rocheuse", 385, 293), ("Second rocher", 520, 286)):
        a.text(x, y, texte, ha="center", fontsize=10)
    a.set(xlabel="Distance le long de la crête, du sud au nord (m)", ylabel="Altitude (m)", xlim=(0, s[-1]))
    a.set_title("Profil de la crête (pointillé rose sur le relief)", loc="left", fontsize=12)
    a.spines[["top", "right"]].set_visible(False)
    sauver(fig, "03_schlossberg.png", 95)


def fig_langenbust(terrain, cfg, tertres, coupes, ouest):
    e = VUES["langenbust"]
    fig = plt.figure(figsize=(16, 13.3), layout="constrained")
    g = fig.add_gridspec(2, 1, height_ratios=[4.2, 1])
    axes = g[0].subgridspec(1, 2).subplots()
    for a in axes:
        terrain.fond(a, e, 1.1)
    poser_tertres(axes[1], tertres, 45)
    c, t = cfg["anneau"]["centre"], np.radians(ouest[:, 0])
    axes[1].plot(c[0] + ouest[:, 1] * np.sin(t), c[1] + ouest[:, 1] * np.cos(t), ".", ms=6, color=BLEU)
    noter(axes[0], [["Gradin ouest", 1500, 3240], ["Gradin nord-est", 1880, 3380], ["Double tas", 1675, 3235],
                    ["Plantation récente", 1660, 3115], ["Terrain de football", 1700, 2920], ["Terrasses", 1585, 3000],
                    ["Talus", 1985, 3095]])
    axes[0].set_title("Langenbust : relief LiDAR seul", loc="left", fontsize=13)
    axes[1].set_title("Tertres (rouge : groupés, jaune : isolés) ; replat du gradin ouest (bleu)", loc="left", fontsize=13)
    for a in axes:
        cadrer(a, e)
    b = g[1].subgridspec(1, 3).subplots()
    for a, nom in zip(b, ["Gradin ouest du Langenbust", "Gradin nord-est du Langenbust", "Double tas du Langenbust"]):
        if "Gradin" in nom:                            # altitude réelle : la pente fait partie de la forme
            q = np.array(cfg["coupes"][nom], float)
            s = np.arange(0, np.hypot(*(q[2:] - q[:2])), .25)
            z = terrain.lire(terrain.z, q[:2] + s[:, None] * (q[2:] - q[:2]) / np.hypot(*(q[2:] - q[:2])))
            a.plot(s, gaussian_filter1d(z, 2), color=ROSE, lw=2)
            a.set(xlabel="Distance le long de la coupe, d'ouest en est (m)", ylabel="Altitude (m)", xlim=(0, s[-1]))
            a.spines[["top", "right"]].set_visible(False)
        else:
            tracer_profil(a, *coupes[nom])
        a.set_title("Coupe : " + nom[0].lower() + nom[1:], loc="left", fontsize=11)
    sauver(fig, "04_langenbust.png", 90)


def fig_village(terrain, cadastre):
    fig, axes = plt.subplots(2, 2, figsize=(15, 16.5), layout="constrained", height_ratios=[.94, 1.21])
    for ligne, (nom, lieu, barre) in zip(axes, [("schlossgarten", "SCHLOSSGARTEN", 20), ("langenboest", "LANGENBOEST", 50)]):
        e = VUES[nom]
        terrain.fond(ligne[0], e, 1.1)
        if nom == "schlossgarten":
            photo(ligne[1], nom, "1950-1965", e)
        else:
            ligne[1].imshow(plt.imread(PHOTOS / "langenboest_1950-1965.png")[..., :3], extent=(1530, 2060, 2260, 2900))
        for a in ligne:
            poser_cadastre(a, cadastre, [lieu], e)
            cadrer(a, e, barre)
        ligne[0].set_title(f"{lieu.capitalize()} : relief LiDAR", loc="left", fontsize=13)
        ligne[1].set_title("Photo de 1950-1965", loc="left", fontsize=13)
    noter(axes[0, 0], [["Remblai", 1440, 1492], ["Terrasses", 1510, 1492], ["Maisons", 1490, 1590]])
    noter(axes[1, 0], [["Carrière", 1725, 2345], ["Terrasses", 1800, 2520], ["Village", 1610, 2500]])
    sauver(fig, "05_schlossgarten_langenboest.png", 95)


# --- Programme ------------------------------------------------------------------------

def main(terrain=None):
    cfg = tomllib.loads((SORTIE / "config.toml").read_text(encoding="utf-8"))
    general = tomllib.loads((GENERAL / "config.toml").read_text(encoding="utf-8"))
    terrain = terrain or Terrain(DOSSIER / "garrebourg_MNT.zip", cfg["origine"])
    forme = (terrain.z.shape[0] // 2, terrain.z.shape[1] // 2)
    exclu, voies, _, date = lire_osm(cfg, forme)
    cadastre = lire_cadastre(cfg["origine"])
    zones = masques(cfg, cadastre, forme)
    tertres = chercher_tertres(terrain, general, exclu, voies)
    print(f"OSM du {date} ; {len(tertres)} tertres dans toute la zone")

    lignes = []
    i, j = (forme[0] - tertres[:, 1]).astype(int), tertres[:, 0].astype(int)
    for nom, m in zones.items():
        k = m[i, j]
        ha = (m & ~exclu).sum() / 1e4
        lignes.append({"secteur": nom, "type": "témoin" if nom in cfg["temoins"] else "étudié", "surface_ha": ha,
                       "tertres": int(k.sum()), "groupes": int(tertres[k, 4].sum()), "tertres_par_ha": k.sum() / ha})
        print(f"{nom} : {k.sum()} tertres, {k.sum() / ha:.1f} par ha")
    ecrire(SORTIE / "secteurs.csv", lignes)
    etudies = np.any([zones[n] for n in cfg["secteurs"]], 0)[i, j]
    q = tertres[etudies][np.lexsort((tertres[etudies, 0], -tertres[etudies, 1]))]
    ecrire(SORTIE / "tertres.csv", [
        {"E_L93": round(a[0] + cfg["origine"][0], 1), "N_L93": round(a[1] + cfg["origine"][1], 1),
         "hauteur_m": round(a[2], 2), "groupe": "oui" if a[4] else "non"} for a in q])

    a, bilan = cfg["anneau"], []
    for nom, v in ({"Langenbust": [*a["centre"], *a["rayons"]]} | a["temoins"]).items():
        longueur, tour = crete_continue(terrain, v[:2], *v[2:])
        bilan.append({"lieu": nom, "plus_longue_crete_m": longueur, "tour_m": tour})
        print(f"{nom} : crête continue de {longueur:.0f} m au plus, sur un tour de {tour:.0f} m")
    ecrire(SORTIE / "cretes_continues.csv", bilan)
    d0, d1, r0, r1 = a["gradin_ouest"]
    ouest = replats(terrain, a["centre"], r0, r1, np.arange(d0, d1, 2))
    p10, p50, p90 = np.percentile(ouest[:, 2], (10, 50, 90))
    print(f"Gradin ouest : altitude médiane {p50:.1f} m, 80 % des directions entre {p10:.1f} et {p90:.1f} m")
    ecrire(SORTIE / "gradin_ouest.csv", [{"direction_deg": d, "distance_m": r, "altitude_m": h} for d, r, h in ouest])

    crete = ligne_de_crete(terrain)
    coupes = {n: profil(terrain, c) for n, c in cfg["coupes"].items()}
    ecrire(SORTIE / "coupes.csv", [{"coupe": n, "longueur_m": s[-1], "bosse_max_m": z.max(), "creux_max_m": z.min()}
                                   for n, (s, z) in coupes.items()])
    for n, (s, z) in coupes.items():
        print(n, "bosse", round(z.max(), 2), "creux", round(z.min(), 2))

    fig_carte(terrain, cfg, cadastre, tertres)
    fig_holtzacker(terrain, cfg, cadastre, coupes)
    fig_schlossberg(terrain, crete)
    fig_langenbust(terrain, cfg, tertres, coupes, ouest)
    fig_village(terrain, cadastre)


if __name__ == "__main__":
    main()
