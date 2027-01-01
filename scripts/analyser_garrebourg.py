"""Analyse le relief LiDAR HD autour de Garrebourg, hors zones urbanisées.

    uv run python scripts/analyser_garrebourg.py

Entrées : garrebourg_MNT.zip et garrebourg_MNS.zip (IGN), analyse/osm_garrebourg.json (extrait
OpenStreetMap), analyse/config.toml (réglages), PDF de Meyer & Nüsslein 2014.
Sorties : figures et tableaux dans datasets/garrebourg/analyse/.
"""
import json
import re
import tomllib
from concurrent.futures import ProcessPoolExecutor

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pymupdf
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from rasterio.features import rasterize
from rasterio.transform import from_origin
from rasterio.warp import transform
from scipy.ndimage import (distance_transform_edt, gaussian_filter, gaussian_filter1d, maximum_filter,
                           uniform_filter)
from scipy.spatial import cKDTree

import visualiser_dalles as vd
from analyser_wasserwald import (AUTRE, Terrain, caler, densifier, echelle, ecrire, etiquettes,
                                 lire_plan, profil, sous_traces, tracer_profil)
from visualiser_dalles import HALO, RACINE

DOSSIER = RACINE / "datasets" / "garrebourg"
SORTIE = DOSSIER / "analyse"
PROCESSUS = 4
BLEU, ORANGE, ROUGE, JAUNE = "#1f6fd6", "#e8702a", "#c92a2a", "#f2b705"


# --- Données ---------------------------------------------------------------------

def lire_mns(terrain):
    """Hauteur au-dessus du sol (MNS - MNT) au pas de 1 m."""
    motif, vd.MOTIF = vd.MOTIF, re.compile(vd.MOTIF.pattern.replace("_MNT_", "_MNS_"))
    try:
        dalles = vd.lister_dalles(DOSSIER / "garrebourg_MNS.zip")
    finally:
        vd.MOTIF = motif
    s = np.full((terrain.z.shape[0] // 2, terrain.z.shape[1] // 2), np.nan, "f4")
    x0, y1 = min(int(d[0][:4]) for d in dalles), max(int(d[0][5:]) for d in dalles)
    for ident, chemin, _ in dalles:
        z, _ = vd.lire(chemin)
        l, c = (y1 - int(ident[5:])) * 1000, (int(ident[:4]) - x0) * 1000
        s[l:l + 1000, c:c + 1000] = z[::2, ::2]
    return s - terrain.z[::2, ::2]


def lire_osm(cfg, forme, fichier=SORTIE / "osm_garrebourg.json"):
    """Masque urbanisé et distance (m) à la voie ou au cours d'eau le plus proche, au pas de 1 m."""
    osm = json.loads(fichier.read_text(encoding="utf-8"))
    u, (e0, n0) = cfg["urbanise"], cfg["origine"]
    groupes = {"bati": [], "surface": [], "route": [], "rail": [], "voie": []}
    for o in osm["objets"]:
        t = o["tags"]
        for ligne in o["lignes"]:
            if len(ligne) < 2:
                continue
            x, y = transform("EPSG:4326", "EPSG:2154", *zip(*ligne))
            pts = [(a - e0, b - n0) for a, b in zip(x, y)]
            ferme = len(pts) > 3 and pts[0] == pts[-1]
            if "building" in t and ferme:
                groupes["bati"].append({"type": "Polygon", "coordinates": [pts]})
            elif ferme and any(t.get(k) in u[k] for k in ("landuse", "leisure", "amenity", "tourism")):
                groupes["surface"].append({"type": "Polygon", "coordinates": [pts]})
            g = {"type": "LineString", "coordinates": pts}
            if t.get("highway") in u["routes"]:
                groupes["route"].append(g)
            if t.get("railway") in ("rail", "funicular"):
                groupes["rail"].append(g)
            if {"highway", "railway", "waterway"} & set(t):
                groupes["voie"].append(g)
    tr = from_origin(0, forme[0], 1, 1)

    def grille(nom, marge=0):
        m = rasterize(groupes[nom], forme, transform=tr, all_touched=True, dtype="u1") > 0
        return distance_transform_edt(~m) <= marge if marge else m

    urbain = (grille("bati", u["batiments_m"]) | grille("surface") | grille("route", u["routes_m"])
              | grille("rail", u["rails_m"]))
    voies = distance_transform_edt(~grille("voie"))
    return urbain, voies, {k: len(v) for k, v in groupes.items()}, osm["date"]


# --- Tertres ---------------------------------------------------------------------

def bosses(args):
    """Bosses arrondies de quelques mètres dans une bande : ligne, colonne, saillie, pente, rondeur."""
    z, debut, fin, pas = args
    s = 2 / pas
    lisse = gaussian_filter(z, 1 / pas)
    xx, yy, xy = (gaussian_filter(z, s, order=o) * s * s for o in ((0, 2), (2, 0), (1, 1)))
    ecart = np.sqrt(((xx - yy) / 2) ** 2 + xy ** 2)
    faible, forte = (xx + yy) / 2 + ecart, (xx + yy) / 2 - ecart
    gy, gx = np.gradient(gaussian_filter(z, 6 / pas), pas)
    l, c = np.nonzero((maximum_filter(-faible, 11) == -faible) & (faible < -.05))
    k = (l >= debut) & (l < fin) & (l > 20) & (l < z.shape[0] - 20) & (c > 20) & (c < z.shape[1] - 20)
    l, c = l[k], c[k]
    a, r = np.arange(24) * np.pi / 12, 5.5 / pas
    anneau = np.stack([lisse[(l + np.round(r * np.sin(t))).astype(int), (c + np.round(r * np.cos(t))).astype(int)]
                       for t in a])
    saillie = (lisse[l, c] - (anneau + np.roll(anneau, 12, 0)) / 2).min(0)   # la pente s'annule par paires
    pente = np.degrees(np.arctan(np.hypot(gx, gy)))[l, c]
    return np.stack([l, c, saillie, pente, faible[l, c] / forte[l, c]])


def chercher_tertres(terrain, cfg, urbain, voies):
    p, pas, marge = cfg["tertres"], terrain.pas, 60
    z = terrain.z.astype("f4")
    bandes, debuts = [], range(0, z.shape[0], 1000)
    for d in debuts:
        a = max(d - marge, 0)
        bandes.append((z[a:d + 1000 + marge], d - a, d - a + 1000, pas))
    with ProcessPoolExecutor(PROCESSUS) as ex:
        lots = list(ex.map(bosses, bandes))
    for d, lot in zip(debuts, lots):
        lot[0] += max(d - marge, 0)
    l, c, saillie, pente, rondeur = np.concatenate(lots, 1)
    e, n = (c + .5) * pas + terrain.e0, terrain.n1 - (l + .5) * pas
    i, j = (l * pas).astype(int), (c * pas).astype(int)
    gy, gx = np.gradient(gaussian_filter(z[::2, ::2], 1))
    abrupt = maximum_filter(np.degrees(np.arctan(np.hypot(gx, gy))), 13)
    k = ((saillie >= p["saillie_m"]) & (pente < p["pente_max"]) & (rondeur > p["rondeur_min"])
         & (abrupt[i, j] < p["abrupt_max"]) & (voies[i, j] > p["voies_m"]) & ~urbain[i, j])
    t = np.stack([e, n, saillie, pente], 1)[k]
    rayon, mini = p["groupe"]
    voisins = np.array([len(v) - 1 for v in cKDTree(t[:, :2]).query_ball_point(t[:, :2], rayon)])
    return np.c_[t, voisins >= mini]


# --- Plans publiés -----------------------------------------------------------------

def traces_fig10(doc, vers):
    """Tracés de la figure 10 : (nature, points terrain)."""
    page, sortie = doc[8], []
    for d in page.get_drawings():
        trait = tuple(round(v, 1) for v in d["color"]) if d["color"] else None
        fond = tuple(round(v, 1) for v in d["fill"]) if d["fill"] else None
        if trait != (0, 0, 0):
            continue
        genre = "pierrier" if fond == (.8, .6, .4) else "trait"
        for t in sous_traces(d):
            sortie.append((genre, vers([tuple(pymupdf.Point(*a) * page.rotation_matrix) for a in t])))
    return sortie


def decalage(terrain, traces, cadre, maxi=12):
    """Décalage (E, N) qui superpose le mieux les murs du plan aux crêtes du relief."""
    pts = np.concatenate([densifier(q)[0] for _, q in traces if len(q) > 1])
    e0, n0, e1, n1 = cadre
    pts = pts[(pts[:, 0] > e0) & (pts[:, 0] < e1) & (pts[:, 1] > n0) & (pts[:, 1] < n1)]
    pas = np.arange(-maxi, maxi + .1, .5)
    note = np.array([[terrain.lire(terrain.crete, pts + (a, b)).mean() for a in pas] for b in pas])
    b, a = np.unravel_index(note.argmax(), note.shape)
    return pas[a], pas[b], note.max(), note[len(pas) // 2, len(pas) // 2], (note - note.mean()).std()


def controle_pierriers(traces, tertres, voies, maxi=6):
    """Part des pierriers relevés sur la figure 10, à l'écart des voies, retrouvés à moins de `maxi` m."""
    c = np.array([q.mean(0) for g, q in traces if g == "pierrier" and 2 < np.ptp(q, axis=0).max() < 20])
    i, j = (voies.shape[0] - c[:, 1]).astype(int), c[:, 0].astype(int)
    dedans = (i >= 0) & (i < voies.shape[0]) & (j >= 0) & (j < voies.shape[1])
    c = c[dedans]
    c = c[voies[i[dedans], j[dedans]] > maxi + 4]
    d, _ = cKDTree(tertres[:, :2]).query(c)
    return int((d <= maxi).sum()), len(c)


def tracer(ax, pts, couleur, lw=1.4):
    ax.plot(*np.asarray(pts).T, color="white", lw=lw + 1.4, alpha=.55)
    ax.plot(*np.asarray(pts).T, color=couleur, lw=lw)


def coupe_sur(ax, c, nom=None):
    ax.plot(c[::2], c[1::2], color="#d6249f", lw=2, ls=(0, (4, 2)))
    if nom:
        ax.text(c[0], c[1], nom, fontsize=11, ha="right", color="#d6249f", path_effects=HALO)


def sauver(fig, nom, dpi=140):
    fig.savefig(SORTIE / nom, dpi=dpi, bbox_inches="tight")
    plt.close(fig)


# --- Figures -------------------------------------------------------------------------

def fig_carte(terrain, cfg, urbain, tertres):
    h, l = urbain.shape
    fig, ax = plt.subplots(figsize=(11.5, 15), layout="constrained")
    o, m = (g.reshape(h, 2, l, 2).mean((1, 3)) for g in (terrain.ombre, terrain.micro))
    ax.imshow((o - np.median(o)) / np.ptp(np.percentile(o, (2, 98))) + .9 * np.clip(m, -.5, .5), cmap="gray",
              vmin=-.95, vmax=.8, extent=(0, l, 0, h), interpolation="antialiased")
    ax.imshow(np.where(urbain, 1.0, np.nan), extent=(0, l, 0, h), cmap="gray_r", vmin=0, vmax=1.6, alpha=.75,
              interpolation="nearest")
    g = tertres[:, 4] > 0
    ax.plot(*tertres[~g, :2].T, ".", ms=2.2, color=JAUNE)
    ax.plot(*tertres[g, :2].T, ".", ms=3.6, color=ROUGE)
    for nom, (e0, n0, e1, n1) in cfg["secteurs"].items():
        ax.add_patch(plt.Rectangle((e0, n0), e1 - e0, n1 - n0, fill=False, ec=BLEU, lw=1.8))
        ax.text(e0 + 12, n1 - 14, nom, va="top", fontsize=12, path_effects=HALO)
    ax.text(1310, 2020, "Garrebourg", ha="center", fontsize=14, path_effects=HALO)
    fig.legend(handles=[Line2D([], [], ls="", marker="o", color=ROUGE, label="Tertre groupé"),
                        Line2D([], [], ls="", marker="o", color=JAUNE, label="Tertre isolé (moins sûr)"),
                        Patch(color="#555555", label="Zone urbanisée exclue (OpenStreetMap)"),
                        Patch(fill=False, ec=BLEU, label="Secteur étudié")],
               loc="outside lower center", ncol=4, frameon=False, fontsize=10)
    ax.set(xlim=(0, l), ylim=(0, h), xticks=[], yticks=[])
    ax.plot([1000, 1500], [60, 60], color="white", lw=6, solid_capstyle="butt")
    ax.plot([1000, 1500], [60, 60], color="black", lw=3, solid_capstyle="butt")
    ax.text(1250, 80, "500 m", ha="center", fontsize=10, path_effects=HALO)
    sauver(fig, "01_carte_ensemble.png", 130)


def fig_tiergarten(terrain, cfg, traces):
    fig, axes = plt.subplots(2, 1, figsize=(12, 19.5), layout="constrained")
    for ax in axes:
        terrain.fond(ax, cfg["tiergarten"]["emprise"], 1.1)
        echelle(ax, 50)
    axes[0].set_title("Tiergarten : relief LiDAR seul", loc="left", fontsize=13)
    axes[1].set_title("Plan de 2012 (fig. 10) posé d'après ses croix Lambert-93, sans retouche", loc="left", fontsize=13)
    for genre, q in traces:
        axes[1].plot(*q.T, color=AUTRE["pierrier"] if genre == "pierrier" else BLEU, lw=1.2)
    etiquettes(axes[0], [["Voie à double mur", 2890, 884], ["Sanctuaire", 2796, 918], ["Zone funéraire", 2715, 770],
                         ["Terrasse", 2880, 757], ["Pierriers", 2690, 965], ["Enclos", 2572, 672]])
    e0, n0, e1, n1 = cfg["tiergarten"]["emprise"]
    axes[1].set(xlim=(e0, e1), ylim=(n0, n1))
    sauver(fig, "02_tiergarten.png", 120)


def fig_schladen(terrain, cfg, doc, bilans, coupes):
    fig, axes = plt.subplots(2, 2, figsize=(12.5, 12.4), layout="constrained", height_ratios=[3.2, 1])
    emprise = (2060, 1700, 2220, 1920)
    for ax in axes[0]:
        terrain.fond(ax, emprise, 1.25)
        echelle(ax, 20)
    axes[0, 0].set_title("Schladen : relief LiDAR seul", loc="left", fontsize=13)
    axes[0, 1].set_title("Plans publiés (fig. 34) superposés", loc="left", fontsize=13)
    for ax, (nom, s) in zip(axes[1], cfg["enclos"].items()):
        vers, bilan = caler(s["reperes"], "similitude")
        bilans.append({"plan": f"{nom} (fig. 34)", **bilan})
        for o in lire_plan(doc, 30, s["cadre"]):
            tracer(axes[0, 1], np.r_[vers(o["pts"]), vers(o["pts"][:1])], BLEU)
        r = np.array(s["reperes"])
        axes[0, 1].text(*r[:, 2:].mean(0), nom.split()[-1], fontsize=15, ha="center", va="center", path_effects=HALO)
        coupe_sur(axes[0, 0], cfg["coupes"][nom])
        tracer_profil(ax, *coupes[nom])
        ax.set_title(f"Coupe de l'enclos {nom.split(' ', 1)[1]}, du nord-ouest au sud-est", loc="left", fontsize=11)
    axes[0, 0].text(2092, 1846, "Talus", fontsize=10, ha="right", path_effects=HALO)
    for ax in axes[0]:
        ax.set(xlim=emprise[::2], ylim=emprise[1::2])
    sauver(fig, "03_schladen.png")


def fig_wintersberg(terrain, cfg, doc, bilans):
    fig, axes = plt.subplots(2, 1, figsize=(13, 15.5), layout="constrained")
    emprise = (1000, 330, 2380, 1090)
    for ax in axes:
        terrain.fond(ax, emprise, 1.05)
        echelle(ax, 100)
    objets = [o for o in lire_plan(doc, 28, [60, 440, 360, 572]) if o["nature"] != "falaise"]
    for m in cfg["figure32"]:
        vers, bilan = caler(m["reperes"], m["modele"])
        bilans.append({"plan": f"{m['nom']} (fig. 32)", **bilan})
        for o in objets:
            x, y = o["pts"].mean(0)
            lieu = "Tiergarten" if x > 240 else "Wintersberg" if x < 168 or (y < 491 and x < 200) else "Kreuzkopf"
            if lieu == m["nom"] and lieu != "Tiergarten":
                q = vers(o["pts"])
                if o["nature"] == "mur":
                    tracer(axes[1], q, BLEU, 1.6)
                else:
                    axes[1].plot(*np.r_[q, q[:1]].T, color=AUTRE[o["nature"]], lw=1.4)
        r = np.array(m["reperes"])
        if m["nom"] != "Tiergarten":
            axes[1].plot(r[:, 2], r[:, 3], "o", ms=6, mfc=JAUNE, mec="black")
    axes[0].set_title("Wintersberg et Kreuzkopf : relief LiDAR seul", loc="left", fontsize=13)
    axes[1].set_title("Plan publié (fig. 32), Wintersberg et Kreuzkopf calés séparément", loc="left", fontsize=13)
    etiquettes(axes[0], [["Voie du Wintersberg", 1330, 800], ["Carrière récente", 1755, 960], ["Long talus", 1990, 720],
                         ["Pierriers", 2010, 395], ["Creux rectangulaire", 2215, 535], ["Terrasses", 1840, 395]])
    fig.legend(handles=[Line2D([], [], color=BLEU, lw=2, label="Mur"),
                        *(Line2D([], [], color=AUTRE[k], lw=2, label=k.capitalize()) for k in ("terrasse", "pierrier", "tombes")),
                        Line2D([], [], ls="", marker="o", mfc=JAUNE, mec="black", label="Repère de calage")],
               loc="outside lower center", ncol=5, frameon=False, fontsize=11)
    for ax in axes:
        ax.set(xlim=emprise[::2], ylim=emprise[1::2])
    sauver(fig, "04_wintersberg_kreuzkopf.png", 125)


def poser_tertres(ax, tertres):
    ax.scatter(*tertres[:, :2].T, s=90, facecolors="none", linewidths=1.3,
               edgecolors=np.where(tertres[:, 4] > 0, ROUGE, JAUNE))


def fig_langenbust(terrain, cfg, tertres, coupes):
    fig = plt.figure(figsize=(12.5, 21), layout="constrained")
    grille = fig.add_gridspec(3, 2, height_ratios=[4, 4, 1.4])
    emprise = cfg["secteurs"]["Langenbust"]
    haut = [fig.add_subplot(grille[i, :]) for i in (0, 1)]
    for ax in haut:
        terrain.fond(ax, emprise, 1.1)
        echelle(ax, 50)
    haut[0].set_title("Langenbust : relief LiDAR seul", loc="left", fontsize=13)
    haut[1].set_title("Tertres repérés automatiquement (rouge : groupés ; jaune : isolés)", loc="left", fontsize=13)
    poser_tertres(haut[1], tertres)
    for i, nom in enumerate(("Trois pierriers du Langenbust", "Anneau du Langenbust")):
        coupe_sur(haut[0], cfg["coupes"][nom], "AB"[i])
        ax = fig.add_subplot(grille[2, i])
        tracer_profil(ax, *coupes[nom])
        ax.set_title(f"Coupe {'AB'[i]} : {nom.lower().replace('langenbust', 'Langenbust')}", loc="left", fontsize=11)
    for ax in haut:
        ax.set(xlim=emprise[::2], ylim=emprise[1::2])
    sauver(fig, "05_langenbust.png", 120)


def fig_autres(terrain, cfg, tertres, coupes):
    fig = plt.figure(figsize=(13, 15), layout="constrained")
    grille = fig.add_gridspec(3, 1, height_ratios=[4, 4, 1.5])
    cartes = [ax for i in (0, 1) for ax in grille[i].subgridspec(1, 2).subplots()]
    bas = grille[2].subgridspec(1, 3).subplots()
    vues = [("Kinchelberg", (2440, 2400, 2840, 2740), "Grand tertre du Kinchelberg"), ("Le Kels", (0, 20, 400, 360), None),
            ("Plateau nord-ouest", (60, 3480, 530, 3880), "Talus du plateau nord-ouest"),
            ("Creux du Kreuzkopf", (2150, 420, 2290, 539), "Creux du Kreuzkopf")]
    suite = iter(bas)
    for ax, (nom, emprise, coupe) in zip(cartes, vues):
        terrain.fond(ax, emprise, 1.1)
        ax.set_title(nom, loc="left", fontsize=13)
        if coupe is None or nom == "Kinchelberg":
            poser_tertres(ax, tertres)
        ax.set(xlim=emprise[::2], ylim=emprise[1::2])
        echelle(ax, 20 if "Creux" in nom else 50)
        if coupe:
            s, z = coupes[coupe]
            if "Talus" in coupe:                       # la forme générale du plateau masquerait les talus
                z = z - gaussian_filter1d(z, 10 / (s[1] - s[0]))
            coupe_sur(ax, cfg["coupes"][coupe])
            b = next(suite)
            tracer_profil(b, s, z)
            b.set_title("Coupe : " + coupe[0].lower() + coupe[1:], loc="left", fontsize=11)
    sauver(fig, "06_autres_secteurs.png", 115)


# --- Programme -------------------------------------------------------------------------

def main():
    cfg = tomllib.loads((SORTIE / "config.toml").read_text(encoding="utf-8"))
    terrain = Terrain(DOSSIER / "garrebourg_MNT.zip", cfg["origine"])
    doc = pymupdf.open(SORTIE / cfg["pdf"])
    hauteur = lire_mns(terrain)
    urbain, voies, nombres, date = lire_osm(cfg, hauteur.shape)
    tertres = chercher_tertres(terrain, cfg, urbain, voies)
    foret = uniform_filter((hauteur > 3).astype("f4"), 31) > .3
    print(f"OSM du {date} : {nombres} ; exclu {urbain.mean():.1%} ; forêt {foret[~urbain].mean():.0%} du reste")
    print(f"{len(tertres)} tertres, dont {int(tertres[:, 4].sum())} groupés")

    i, j = (hauteur.shape[0] - tertres[:, 1]).astype(int), tertres[:, 0].astype(int)
    ordre = np.lexsort((tertres[:, 0], -tertres[:, 1]))
    ecrire(SORTIE / "tertres.csv", [
        {"E_L93": round(t[0] + cfg["origine"][0], 1), "N_L93": round(t[1] + cfg["origine"][1], 1),
         "hauteur_m": round(t[2], 2), "pente_deg": round(t[3], 1), "groupe": "oui" if t[4] else "non",
         "sous_foret": "oui" if f else "non"} for t, f in zip(tertres[ordre], foret[i, j][ordre])])
    lignes = []
    for nom, (e0, n0, e1, n1) in cfg["secteurs"].items():
        k = (tertres[:, 0] >= e0) & (tertres[:, 0] < e1) & (tertres[:, 1] >= n0) & (tertres[:, 1] < n1)
        zone = np.s_[hauteur.shape[0] - n1:hauteur.shape[0] - n0, e0:e1]
        ha = (~urbain[zone]).sum() / 1e4
        lignes.append({"secteur": nom, "surface_ha": ha, "tertres": int(k.sum()), "groupes": int(tertres[k, 4].sum()),
                       "tertres_par_ha": k.sum() / ha, "hauteur_mediane_m": np.median(tertres[k, 2]),
                       "part_foret": foret[zone].mean()})
    reste = (~urbain).sum() / 1e4
    lignes.append({"secteur": "Toute la zone", "surface_ha": reste, "tertres": len(tertres),
                   "groupes": int(tertres[:, 4].sum()), "tertres_par_ha": len(tertres) / reste,
                   "hauteur_mediane_m": np.median(tertres[:, 2]), "part_foret": foret.mean()})
    ecrire(SORTIE / "secteurs.csv", lignes)

    coupes = {nom: profil(terrain, c) for nom, c in cfg["coupes"].items()}
    ecrire(SORTIE / "profils.csv", [{"coupe": nom, "distance_m": s, "ecart_m": z}
                                    for nom, sz in coupes.items() for s, z in zip(*sz)])
    vers, b = caler(cfg["tiergarten"]["croix"], "similitude")
    traces = traces_fig10(doc, vers)
    de, dn, haut, zero, bruit = decalage(terrain, traces, cfg["tiergarten"]["controle"])
    bilans = [{"plan": "Tiergarten (fig. 10, croix L93)", **b, "decalage_E_m": de, "decalage_N_m": dn}]
    print(f"Fig. 10 : décalage optimal E {de:+.1f} m, N {dn:+.1f} m ; note {haut:.3f}, sans décalage {zero:.3f}, bruit {bruit:.3f}")

    vus, total = controle_pierriers(traces, tertres, voies)
    print(f"Pierriers de la figure 10 à l'écart des voies : {vus} retrouvés sur {total}")

    fig_carte(terrain, cfg, urbain, tertres)
    fig_tiergarten(terrain, cfg, traces)
    fig_schladen(terrain, cfg, doc, bilans, coupes)
    fig_wintersberg(terrain, cfg, doc, bilans)
    fig_langenbust(terrain, cfg, tertres, coupes)
    fig_autres(terrain, cfg, tertres, coupes)
    ecrire(SORTIE / "calages.csv", bilans)


if __name__ == "__main__":
    main()
