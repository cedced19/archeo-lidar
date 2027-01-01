"""Analyse le relief LiDAR HD autour des Trois-Maisons (Phalsbourg) : Bürgerwald, Gewinnwald, Finstingerkopf.

    uv run python scripts/analyser_phalsbourg.py

Entrées : phalsbourg_MNT.zip (IGN), analyse/osm_phalsbourg.json (extrait OpenStreetMap), analyse/config.toml
(réglages) et analyse/sources/ (cartes et photos de l'IGN, limites de parcelles du cadastre).
Sorties : figures et tableaux dans datasets/phalsbourg-trois-maisons/analyse/.
"""
import json
import tomllib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from rasterio.features import rasterize
from rasterio.transform import from_origin
from rasterio.warp import transform
from scipy.ndimage import distance_transform_edt, gaussian_filter1d
from scipy.signal import find_peaks

from analyser_garrebourg import BLEU, JAUNE, ORANGE, ROUGE, chercher_tertres, coupe_sur, lire_osm
from analyser_wasserwald import Terrain, densifier, echelle, ecrire, profil, tracer_profil
from visualiser_dalles import HALO, RACINE

DOSSIER = RACINE / "datasets" / "phalsbourg-trois-maisons"
SORTIE = DOSSIER / "analyse"
SOURCES = SORTIE / "sources"
ROSE = "#d6249f"
PRES = 6                # m : un talus est « sur » une limite actuelle s'il en est à moins de 6 m


# --- Données ---------------------------------------------------------------------

def lire_foret(origine, forme):
    """Masque des forêts d'OpenStreetMap au pas de 1 m, clairières retirées."""
    def local(ligne):
        return (np.c_[transform("EPSG:4326", "EPSG:2154", *zip(*ligne))] - origine).tolist()

    masque, tr = np.zeros(forme, bool), from_origin(0, forme[0], 1, 1)
    for o in json.loads((SORTIE / "osm_phalsbourg.json").read_text(encoding="utf-8"))["objets"]:
        if o["tags"].get("landuse") != "forest" and o["tags"].get("natural") != "wood":
            continue
        trous = [local(t) for t in o.get("trous", []) if len(t) > 3]
        for l in o["lignes"]:
            if len(l) > 3 and l[0] == l[-1]:
                masque |= rasterize([{"type": "Polygon", "coordinates": [local(l), *trous]}], forme, transform=tr) > 0
    return masque


def distance_parcelles(forme):
    """Distance (m) à la limite de parcelle actuelle la plus proche, au pas de 1 m."""
    s = json.loads((SOURCES / "cadastre_parcelles.json").read_text(encoding="utf-8"))["segments"]
    m = rasterize([{"type": "LineString", "coordinates": [q[:2], q[2:]]} for q in s], forme,
                  transform=from_origin(0, forme[0], 1, 1), all_touched=True, dtype="u1")
    return distance_transform_edt(m == 0)


# --- Mesures ---------------------------------------------------------------------

def mesurer_talus(terrain, pts, parcelles, voies):
    """Longueur, direction, hauteur et voisinage d'un tracé (médianes de coupes tous les 2 m).

    La saillie est la hauteur de la crête au-dessus de la droite qui joint le sol 12 m de part et d'autre :
    la pente générale du versant ne compte donc pas.
    """
    pts = np.array(pts, float)
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(pts, axis=0).T))]
    s = np.arange(0, d[-1], 2.0)
    q = np.c_[np.interp(s, d, pts[:, 0]), np.interp(s, d, pts[:, 1])]
    t = np.gradient(gaussian_filter1d(q, 4, axis=0), axis=0)
    t /= np.hypot(*t.T)[:, None]
    n, k = np.c_[-t[:, 1], t[:, 0]], np.arange(-12, 12.1, .5)
    z = gaussian_filter1d(terrain.lire(terrain.z, q[:, None] + k[None, :, None] * n[:, None]), 2, axis=0)
    a, b = z[:, :4].mean(1)[:, None], z[:, -4:].mean(1)[:, None]
    ecart = z - a - (b - a) * (k + 11.25) / 22.5
    saillie = ecart[:, np.abs(k) <= 3].max(1)
    i, j = (voies.shape[0] - q[:, 1]).astype(int), q[:, 0].astype(int)
    return {"longueur_m": d[-1], "rectitude": np.hypot(*(pts[-1] - pts[0])) / d[-1],
            "direction_deg": np.degrees(np.arctan2(*(pts[-1] - pts[0]))) % 180,
            "saillie_m": np.median(saillie),
            "part_sur_parcelle": np.mean(parcelles[i, j] <= PRES), "part_sur_voie": np.mean(voies[i, j] <= PRES)}


def saillies_au_hasard(terrain, cadre, parcelles, voies, nombre=150, longueur=150, decalage=9):
    """Saillie de lignes droites posées au hasard, à l'écart des voies, puis décalées jusqu'à la meilleure crête.

    Les tracés de config.toml ont été recalés de la même façon, à 9 m près : c'est donc une comparaison juste.
    """
    hasard, sortie, (e0, n0, e1, n1) = np.random.default_rng(1), [], cadre
    while len(sortie) < nombre:
        c, a = hasard.uniform((e0, n0), (e1, n1)), hasard.uniform(0, np.pi)
        t = np.array([np.sin(a), np.cos(a)])
        q = c + np.linspace(-longueur / 2, longueur / 2, 16)[:, None] * t
        if (q < (e0, n0)).any() or (q > (e1, n1)).any():
            continue
        m = [mesurer_talus(terrain, q + d * np.array([-t[1], t[0]]), parcelles, voies)
             for d in range(-decalage, decalage + 1, 3)]
        if max(x["part_sur_voie"] for x in m) < .1:
            sortie.append(max(x["saillie_m"] for x in m))
    return np.array(sortie)


def espacement(terrain, rectangle):
    """Marches de terrasse le long de coupes nord-sud, une tous les 4 m."""
    e0, n0, e1, n1 = rectangle
    l = slice(round((terrain.n1 - n1) / terrain.pas), round((terrain.n1 - n0) / terrain.pas))
    w = terrain.z[l, round(e0 / terrain.pas):round(e1 / terrain.pas)]
    w = w[:, :w.shape[1] // 8 * 8].reshape(w.shape[0], -1, 8).mean(2)
    ecarts, nombres = [], []
    for p in w.T:
        fine, large = (np.abs(np.gradient(gaussian_filter1d(p, s), terrain.pas)) for s in (3, 30))
        k, _ = find_peaks(fine - large, height=.07, distance=8, prominence=.07)
        nombres.append(len(k) / (len(p) * terrain.pas) * 100)
        ecarts += list(np.diff(k) * terrain.pas)
    return {"coupes": w.shape[1], "marches_pour_100_m": np.mean(nombres), "ecart_median_m": np.median(ecarts),
            "ecart_quart_bas_m": np.percentile(ecarts, 25), "ecart_quart_haut_m": np.percentile(ecarts, 75)}


# --- Figures -----------------------------------------------------------------------

def sauver(fig, nom, dpi=110):
    fig.savefig(SORTIE / nom, dpi=dpi, bbox_inches="tight")
    plt.close(fig)


def cadrer(ax, e, barre):
    ax.set(xlim=e[::2], ylim=e[1::2], xticks=[], yticks=[])
    echelle(ax, barre)


def noter(ax, liste, taille=10.5):
    for texte, x, y in liste:
        ax.text(x, y, texte, fontsize=taille, ha="center", va="center", path_effects=HALO)


def poser_talus(ax, talus, lieu, noms=True):
    for nom, q in talus.get(lieu, {}).items():
        q = np.array(q, float)
        ax.plot(*q.T, color="white", lw=3.4, alpha=.55)
        ax.plot(*q.T, color=ROSE, lw=1.8)
        if noms:
            ax.text(*(q[len(q) // 2] + (0, 13)), nom, fontsize=11, ha="center", color=ROSE, path_effects=HALO)


def poser_tertres(ax, t, e, taille=34):
    k = (t[:, 0] > e[0]) & (t[:, 0] < e[2]) & (t[:, 1] > e[1]) & (t[:, 1] < e[3])
    ax.scatter(*t[k, :2].T, s=taille, facecolors="none", linewidths=1.1,
               edgecolors=np.where(t[k, 4] > 0, ROUGE, JAUNE))


def tracer_coupe(ax, coupes, nom):
    tracer_profil(ax, *coupes[nom])
    ax.set_title("Coupe : " + nom[0].lower() + nom[1:], loc="left", fontsize=11)


def document(ax, fichier, e):
    """Extrait d'une carte ou photo de 3 000 × 3 000 pixels couvrant toute la zone (1 pixel = 1 m)."""
    img = plt.imread(SOURCES / fichier)
    ax.imshow(img[3000 - e[3]:3000 - e[1], e[0]:e[2]], extent=(e[0], e[2], e[1], e[3]),
              cmap="gray" if img.ndim == 2 else None)


def fig_carte(terrain, cfg, urbain, foret, tertres):
    h, l = urbain.shape
    fig, ax = plt.subplots(figsize=(14, 15), layout="constrained")
    terrain.fond(ax, (0, 0, l, h), .95)
    ax.imshow(np.where(urbain, 1.0, np.nan), extent=(0, l, 0, h), cmap="gray_r", vmin=0, vmax=1.6, alpha=.7,
              interpolation="nearest")
    g = tertres[:, 4] > 0
    ax.plot(*tertres[~g, :2].T, ".", ms=2.6, color=JAUNE)
    ax.plot(*tertres[g, :2].T, ".", ms=4.4, color=ROUGE)
    for lieu in cfg["talus"]:
        poser_talus(ax, cfg["talus"], lieu, False)
    for nom, (e0, n0, e1, n1) in cfg["secteurs"].items():
        ax.add_patch(plt.Rectangle((e0, n0), e1 - e0, n1 - n0, fill=False, ec=BLEU, lw=1.8))
        ax.text(e0 + 10, n1 - 12, nom, va="top", fontsize=12, path_effects=HALO)
    noter(ax, [["Les Trois-Maisons", 1056, 2230], ["Château de\nLutzelbourg", 690, 360], ["Lutzelbourg", 330, 640],
               ["Galgenfeld", 2279, 700], ["Champs en terrasses", 1500, 2420], ["Brunnenthal", 2330, 1830]], 12)
    fig.legend(handles=[Line2D([], [], ls="", marker="o", color=ROUGE, label="Tertre groupé"),
                        Line2D([], [], ls="", marker="o", color=JAUNE, label="Tertre isolé (peu sûr)"),
                        Line2D([], [], color=ROSE, lw=2, label="Talus ou levée mesuré"),
                        Patch(color="#555555", label="Zone urbanisée exclue (OpenStreetMap)"),
                        Patch(fill=False, ec=BLEU, label="Secteur étudié")],
               loc="outside lower center", ncol=5, frameon=False, fontsize=11)
    cadrer(ax, (0, 0, l, h), 500)
    sauver(fig, "01_carte_ensemble.png", 110)


def deux_vues(terrain, cfg, tertres, coupes, lieu, e, titre, notes, noms, fichier, hauteurs):
    """Relief seul, relief annoté, puis trois ou quatre coupes."""
    fig = plt.figure(figsize=(15, sum(hauteurs)), layout="constrained")
    g = fig.add_gridspec(3, 1, height_ratios=hauteurs)
    axes = [fig.add_subplot(g[i]) for i in (0, 1)]
    for ax in axes:
        terrain.fond(ax, e, 1.1)
    poser_tertres(axes[1], tertres, e)
    poser_talus(axes[1], cfg["talus"], lieu)
    noter(axes[0], notes)
    for nom in noms:
        coupe_sur(axes[0], cfg["coupes"][nom])
    axes[0].set_title(f"{titre} : relief LiDAR seul (pointillés roses : coupes)", loc="left", fontsize=13)
    axes[1].set_title("Talus et levées mesurés (rose), tertres groupés (rouge) et isolés (jaune)", loc="left", fontsize=13)
    for ax in axes:
        cadrer(ax, e, 100)
    for ax, nom in zip(g[2].subgridspec(1, len(noms)).subplots(), noms):
        tracer_coupe(ax, coupes, nom)
    sauver(fig, fichier, 105)


def fig_chateau(terrain, cfg, coupes):
    e, nom = (560, 260, 900, 600), "Fossé du château de Lutzelbourg"
    fig = plt.figure(figsize=(14, 10.4), layout="constrained")
    g = fig.add_gridspec(2, 2, height_ratios=[4, 1.3])
    axes = [fig.add_subplot(g[0, i]) for i in (0, 1)]
    terrain.fond(axes[0], e, 1.1)
    document(axes[1], "photo_1950-1965.jpg", e)
    coupe_sur(axes[0], cfg["coupes"][nom])
    noter(axes[0], [["Château", 690, 490], ["Fossé", 768, 500], ["Plateforme\nà dater", 792, 350]])
    axes[0].set_title("Château de Lutzelbourg : relief LiDAR", loc="left", fontsize=13)
    axes[1].set_title("Photo de 1950-1965", loc="left", fontsize=13)
    for ax in axes:
        cadrer(ax, e, 50)
    tracer_coupe(fig.add_subplot(g[1, :]), coupes, nom)
    sauver(fig, "04_chateau_lutzelbourg.png", 100)


def fig_autres(terrain, cfg, tertres, coupes):
    fig = plt.figure(figsize=(14, 15.9), layout="constrained")
    g = fig.add_gridspec(3, 1, height_ratios=[6.4, 6.4, 2.3])
    cartes = [ax for i in (0, 1) for ax in g[i].subgridspec(1, 2).subplots()]
    vues = [("Finstingerkopf", (2700, 2260, 2990, 2520), ["Talus F1", "Talus F2"], 50),
            ("Markwald : sommet en gradins", (2340, 0, 2640, 269), [], 50),
            ("Sommet du Buergerkopf : deux tas", (1590, 1650, 1850, 1883),
             ["Tas ouest du Buergerkopf", "Tas est du Buergerkopf"], 50),
            ("Champs en terrasses des Trois-Maisons", (1300, 2190, 1710, 2557), [], 100)]
    for ax, (titre, e, noms, barre) in zip(cartes, vues):
        terrain.fond(ax, e, 1.1)
        for nom in noms:
            coupe_sur(ax, cfg["coupes"][nom])
        ax.set_title(titre, loc="left", fontsize=13)
        cadrer(ax, e, barre)
    poser_talus(cartes[1], cfg["talus"], "Markwald")
    noms = ["Talus F1", "Talus F2"]                     # les coupes des deux tas sont sur la figure 2
    for ax, nom in zip(g[2].subgridspec(1, len(noms)).subplots(), noms):
        tracer_coupe(ax, coupes, nom)
    sauver(fig, "05_autres_secteurs.png", 100)


def fig_cartes(terrain, cfg):
    e = (900, 1350, 2300, 2400)
    fig, axes = plt.subplots(2, 2, figsize=(15, 12.2), layout="constrained")
    vues = [("Carte de Cassini (XVIIIe siècle), position approximative", "carte_cassini.jpg"),
            ("Carte d'état-major (XIXe siècle)", "carte_etat_major.jpg"),
            ("Photo de 1950-1965", "photo_1950-1965.jpg"), ("Relief LiDAR de 2022 et talus mesurés", None)]
    for ax, (titre, fichier) in zip(axes.flat, vues):
        if fichier:
            document(ax, fichier, e)
        else:
            terrain.fond(ax, e, 1.1)
            poser_talus(ax, cfg["talus"], "Bürgerwald", False)
        ax.set_title(titre, loc="left", fontsize=13)
        cadrer(ax, e, 200)
    sauver(fig, "06_cartes_anciennes.png", 95)


# --- Programme ------------------------------------------------------------------------

def main():
    cfg = tomllib.loads((SORTIE / "config.toml").read_text(encoding="utf-8"))
    origine = cfg["origine"]
    terrain = Terrain(DOSSIER / "phalsbourg_MNT.zip", origine)
    forme = (terrain.z.shape[0] // 2, terrain.z.shape[1] // 2)
    urbain, voies, nombres, date = lire_osm(cfg, forme, SORTIE / "osm_phalsbourg.json")
    foret, parcelles = lire_foret(origine, forme), distance_parcelles(forme)
    tertres = chercher_tertres(terrain, cfg, urbain, voies)
    i, j = (forme[0] - tertres[:, 1]).astype(int), tertres[:, 0].astype(int)
    bois = foret[i, j]
    print(f"OSM du {date} : {nombres} ; exclu {urbain.mean():.1%} ; forêt {foret.mean():.1%}")
    print(f"{len(tertres)} tertres dont {int(tertres[:, 4].sum())} groupés ; "
          f"sous forêt {bois.sum()} dont {int(tertres[bois, 4].sum())} groupés")

    ordre = np.lexsort((tertres[:, 0], -tertres[:, 1]))
    ecrire(SORTIE / "tertres.csv", [
        {"E_L93": round(t[0] + origine[0], 1), "N_L93": round(t[1] + origine[1], 1), "hauteur_m": round(t[2], 2),
         "pente_deg": round(t[3], 1), "groupe": "oui" if t[4] else "non", "sous_foret": "oui" if f else "non"}
        for t, f in zip(tertres[ordre], bois[ordre])])
    lignes = []
    for nom, (e0, n0, e1, n1) in (cfg["secteurs"] | {"Toute la zone": [0, 0, forme[1], forme[0]]}).items():
        k = (tertres[:, 0] >= e0) & (tertres[:, 0] < e1) & (tertres[:, 1] >= n0) & (tertres[:, 1] < n1)
        zone = np.s_[forme[0] - n1:forme[0] - n0, e0:e1]
        ha = (~urbain[zone]).sum() / 1e4
        lignes.append({"secteur": nom, "surface_ha": ha, "tertres": int(k.sum()), "groupes": int(tertres[k, 4].sum()),
                       "tertres_par_ha": k.sum() / ha, "hauteur_mediane_m": np.median(tertres[k, 2]),
                       "part_foret": foret[zone].mean()})
        print(f"  {nom} : {k.sum()} tertres, {k.sum() / ha:.1f} par ha")
    ecrire(SORTIE / "secteurs.csv", lignes)

    lignes = [{"lieu": lieu, "talus": nom, **mesurer_talus(terrain, q, parcelles, voies)}
              for lieu, t in cfg["talus"].items() for nom, q in t.items()]
    ecrire(SORTIE / "talus.csv", lignes)
    for m in lignes:
        print("  {lieu} {talus} : {longueur_m:.0f} m, direction {direction_deg:.0f}°, saillie {saillie_m:.2f} m, "
              "sur parcelle {part_sur_parcelle:.0%}, sur voie {part_sur_voie:.0%}".format(**m))
    bande = [1080, 1480, 2260, 2110]                   # les deux secteurs du Bürgerwald
    zone = np.s_[forme[0] - bande[3]:forme[0] - bande[1], bande[0]:bande[2]]
    h = saillies_au_hasard(terrain, bande, parcelles, voies)
    print(f"  au hasard dans le Bürgerwald : saillie médiane {np.median(h):.2f} m, 95 % sous {np.percentile(h, 95):.2f} m ; "
          f"{np.mean(parcelles[zone] <= PRES):.0%} du terrain est sur une limite de parcelle")
    lignes = [{"zone": nom, **espacement(terrain, r)} for nom, r in cfg["espacement"].items()]
    ecrire(SORTIE / "espacement_terrasses.csv", lignes)
    for m in lignes:
        print("  {zone} : écart médian {ecart_median_m:.0f} m, {marches_pour_100_m:.1f} marches pour 100 m".format(**m))
    coupes = {nom: profil(terrain, c) for nom, c in cfg["coupes"].items()}
    ecrire(SORTIE / "coupes.csv", [{"coupe": n, "longueur_m": s[-1], "bosse_max_m": z.max(), "creux_max_m": z.min()}
                                   for n, (s, z) in coupes.items()])

    fig_carte(terrain, cfg, urbain, foret, tertres)
    deux_vues(terrain, cfg, tertres, coupes, "Bürgerwald", (1080, 1480, 2260, 2110), "Bürgerwald",
              [["Champs actuels", 1160, 1905], ["Terrasses", 1480, 1640], ["Tas ouest", 1665, 1800], ["Tas est", 1765, 1745],
               ["Buergerkopf", 1960, 1790], ["Passages d'engins\nforestiers", 2110, 1960], ["Creux", 1234, 1645]],
              ["Levée B1", "Talus B2", "Tas ouest du Buergerkopf", "Tas est du Buergerkopf"],
              "02_burgerwald.png", (8.3, 8.3, 2.8))
    deux_vues(terrain, cfg, tertres, coupes, "Gewinnwald", (1000, 0, 1960, 700), "Gewinnwald",
              [["Carrière", 1107, 110], ["Chemins creux", 1660, 130], ["Tertres", 1740, 600], ["Versant de la Zorn", 1120, 560],
               ["Carrière", 1725, 440]],
              ["Levée G1", "Talus G4"], "03_gewinnwald.png", (11, 11, 2.8))
    fig_chateau(terrain, cfg, coupes)
    fig_autres(terrain, cfg, tertres, coupes)
    fig_cartes(terrain, cfg)


if __name__ == "__main__":
    main()
