"""Analyse LiDAR du champ de tir de la garnison de Phalsbourg (forêt de Vilsberg, près de Pfalzweyer).

    uv run python scripts/analyser_champ_de_tir.py

Entrées : champ-de-tir.zip et champ-de-tir-nord.zip (MNT IGN), analyse/config.toml, extrait OpenStreetMap,
cartes et photos anciennes de l'IGN (analyse/sources).
Sorties : figures et tableaux dans datasets/phalsbourg-champ-de-tir/analyse/.
"""
import tomllib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks

from analyser_garrebourg import SORTIE as GARREBOURG, chercher_tertres, lire_osm
from analyser_wasserwald import Terrain, echelle, ecrire
from visualiser_dalles import HALO, RACINE

DOSSIER = RACINE / "datasets" / "phalsbourg-champ-de-tir"
SORTIE = DOSSIER / "analyse"
SOURCES = SORTIE / "sources"
BLEU, ORANGE, ROSE, VERT = "#1f6fd6", "#e8702a", "#d6249f", "#1c9a5b"
PAS = .5                # pas de lecture le long des axes (m)


def charger(cfg):
    manque = [a for a in cfg["archives"] if not (DOSSIER / a).exists()]
    if manque:
        raise SystemExit(f"Archive manquante : {', '.join(manque)} (voir « Refaire l'analyse » dans RAPPORT.md).")
    return Terrain([DOSSIER / a for a in cfg["archives"]], cfg["origine"])


# --- Mesures le long des pas de tir ----------------------------------------------

def repere(axe):
    """Origine, direction de tir, perpendiculaire (vers l'est) et longueur d'un axe."""
    a, b = np.array(axe[:2], float), np.array(axe[2:], float)
    lg = np.hypot(*(b - a))
    d = (b - a) / lg
    return a, d, np.array([d[1], -d[0]]), lg


def bande(terrain, axe, demi):
    """Altitudes en bande : une ligne par position le long de l'axe, une colonne par écart à l'axe."""
    a, d, p, lg = repere(axe)
    s, u = np.arange(0, lg, PAS), np.arange(-demi, demi + .1, .25)
    return s, u, terrain.lire(terrain.z, a + s[:, None, None] * d + u[None, :, None] * p)


def mesurer_pas(terrain, nom, cfg):
    """Dimensions d'un couloir et bosses transversales de son fond."""
    a, d, _, _ = repere(cfg["axe"])
    s, u, h = bande(terrain, cfg["axe"], cfg["demi"])
    fond = np.median(h[:, abs(u) < 1.5], 1)
    m = len(u) // 2
    g, r = gaussian_filter1d(h[:, :m].max(1) - fond, 4), gaussian_filter1d(h[:, m:].max(1) - fond, 4)
    haut = np.minimum(g, r)
    # Crête de la butte : point le plus haut du dernier tiers. Pied : on redescend vers le tireur tant que ça monte.
    loin = s > s[-1] * 2 / 3
    butte = s[loin][(fond - np.polyval(np.polyfit(s, fond, 1), s))[loin].argmax()]
    montee = np.gradient(gaussian_filter1d(fond, 2), PAS)
    j = int(butte / PAS)
    k = j - 24 + montee[j - 24:j].argmax()
    while k > 0 and montee[k] > .15:
        k -= 1
    if cfg.get("sans_butte"):                          # le couloir s'arrête là où ses bords disparaissent
        k = int(np.nonzero(haut > cfg["seuil"])[0][-1])
    pied = s[k]
    ok = (haut > cfg["seuil"]) & (s < pied)
    # Début : première position à partir de laquelle 90 % du couloir dépasse le seuil.
    debut = next(s[i] for i in range(len(s)) if ok[i] and ok[i:k].mean() > .9)
    dans = (s >= debut) & (s <= pied)
    crete_g, crete_d = u[:m][h[dans][:, :m].argmax(1)], u[m:][h[dans][:, m:].argmax(1)]
    pente = np.polyfit(s[dans], fond[dans], 1)[0]
    plat = abs(h[dans] - fond[dans][:, None]) < .4     # largeur du fond, de proche en proche depuis l'axe
    largeur = np.median([(m - np.argmin(l[:m][::-1]) if not l[:m].all() else 0, m + np.argmin(l[m:]) if not l[m:].all() else len(u))
                         for l in plat] @ np.array([-1, 1])) * .25
    fin = fond - gaussian_filter1d(fond, 12 / PAS)
    i, _ = find_peaks(gaussian_filter1d(fin, 1), height=.08, distance=12 / PAS, prominence=.10)
    i = i[(s[i] > debut + 3) & (s[i] < pied - 12)]
    return {"nom": nom, "s": s, "fond": fond, "haut": haut, "debut": debut, "pied": pied, "crete": butte,
            "bosses": [(float(s[j]), float(fin[j])) for j in i], "a": a, "d": d, "butte": not cfg.get("sans_butte"),
            "ligne": {"pas": nom, "cap_deg": np.degrees(np.arctan2(*d)), "longueur_m": pied - debut,
                      "largeur_fond_m": largeur, "ecart_cretes_m": np.median(crete_d - crete_g), "talus_median_m": np.median(haut[dans]),
                      "talus_max_m": np.percentile(haut[dans], 98), "pente_fond_pct": 100 * pente,
                      "butte_sur_fond_m": 0 if cfg.get("sans_butte") else fond[int(butte / PAS)] - np.median(fond[max(0, k - 20):k]),
                      "E_debut_L93": 0, "N_debut_L93": 0}}


def test_regularite(distances, maille=50, tirages=20000, graine=1):
    """Les bosses tombent-elles sur une grille de `maille` mètres ? Renvoie l'écart moyen, la phase et p.

    La phase de la grille est ajustée sur les données ; les tirages au hasard subissent le même ajustement.
    """
    def ecart(x):
        t = np.exp(2j * np.pi * x / maille).mean(-1)
        ph = np.angle(t) / (2 * np.pi) * maille
        r = (x - ph[..., None] + maille / 2) % maille - maille / 2
        return abs(r).mean(-1), ph
    x = np.array(distances)
    e, ph = ecart(x)
    au_hasard, _ = ecart(np.random.default_rng(graine).uniform(0, maille, (tirages, len(x))))
    return float(e), float(ph), float((au_hasard <= e).mean())


def mesurer_butte(terrain, cap, cfg):
    """Volumes au-dessus et au-dessous du terrain naturel, estimé par un plan calé sur le pourtour."""
    c, (dl, dt) = np.array(cfg["centre"], float), cfg["demi"]
    d = np.array([np.sin(np.radians(cap)), np.cos(np.radians(cap))])
    p = np.array([d[1], -d[0]])
    s, u = np.arange(-dt - 6, dt + 6.1, .5), np.arange(-dl - 6, dl + 6.1, .5)
    z = terrain.lire(terrain.z, c + s[:, None, None] * d + u[None, :, None] * p)
    ss, uu = np.meshgrid(s, u, indexing="ij")
    tour = ((abs(uu) > dl) | (ss > dt))                # le côté sud est le fond du pas de tir, pas le terrain naturel
    m = np.c_[ss[tour], uu[tour], np.ones(tour.sum())]
    k = np.linalg.lstsq(m, z[tour], rcond=None)[0]
    e = z - (ss * k[0] + uu * k[1] + k[2])
    dans = (abs(uu) <= dl) & (abs(ss) <= dt)
    plein = e.max(0) > 1                               # longueur de la butte : colonnes dépassant 1 m
    return {"hauteur_m": np.percentile(e[dans], 99.8), "longueur_m": plein.sum() * .5,
            "volume_butte_m3": e[dans & (e > .2)].sum() * .25, "volume_creux_m3": -e[dans & (e < -.2)].sum() * .25,
            "creux_max_m": -np.percentile(e[dans], .5), "residu_pourtour_m": (z[tour] - m @ k).std()}


# --- Figures ----------------------------------------------------------------------

def sauver(fig, nom, dpi=110):
    fig.savefig(SORTIE / nom, dpi=dpi, bbox_inches="tight")
    plt.close(fig)


def cadrer(ax, e, barre=50):
    ax.set(xlim=e[::2], ylim=e[1::2], xticks=[], yticks=[])
    echelle(ax, barre)


def noter(ax, liste, taille=11, **k):
    for texte, x, y in liste:
        ax.text(x, y, texte, fontsize=taille, ha="center", va="center", path_effects=HALO, **k)


def point(m, s, t=0):
    return m["a"] + s * m["d"] + t * np.array([m["d"][1], -m["d"][0]])


def fig_ensemble(terrain):
    e = (40, 60, 960, 1360)
    fig, ax = plt.subplots(figsize=(10.5, 14.4), layout="constrained")
    terrain.fond(ax, e, 1.05)
    ax.axhline(1000, color=ORANGE, lw=1.2, ls=(0, (6, 4)))
    noter(ax, [["Dalle ajoutée", 905, 1014], ["Dalle fournie", 905, 985]], 9, color=ORANGE)
    noter(ax, [["Grand pas", 372, 720], ["Grande butte\net fosse", 400, 1040], ["Buttes 1, 2 et 3", 612, 935],
               ["Pas 1 à 4", 690, 800], ["Butte en U", 541, 572], ["Monticules", 497, 455], ["Champs", 190, 1230],
               ["Ancienne\nclairière", 175, 350], ["Creux", 210, 120], ["Ravin", 850, 790], ["Vers Pfalzweyer", 150, 1335]], 12)
    cadrer(ax, e, 100)
    sauver(fig, "01_vue_ensemble.png", 100)


def fig_pas(terrain, mesures, bande_axe, monticules):
    e = (370, 380, 700, 1060)
    fig, axes = plt.subplots(1, 2, figsize=(14, 14.6), layout="constrained")
    for ax in axes:
        terrain.fond(ax, e, 1.05)
    axes[0].set_title("Relief LiDAR seul", loc="left", fontsize=13)
    axes[1].set_title("Lecture proposée", loc="left", fontsize=13)
    for m in mesures:
        axes[1].plot(*np.array([point(m, m["debut"]), point(m, m["pied"])]).T, color=BLEU, lw=2)
        if m["butte"]:
            axes[1].plot(*point(m, m["crete"]), "s", color=ORANGE, ms=9)
        for s, _ in m["bosses"] if m["nom"] in ("Pas 1", "Pas 2", "Pas 3") else []:
            axes[1].plot(*point(m, s), "o", mfc="white", mec=ROSE, mew=1.8, ms=6)
        q = point(m, m["debut"] - 9)
        axes[1].text(*q, m["nom"], ha="center", va="top", fontsize=11, path_effects=HALO)
    axes[1].plot(*np.array(bande_axe, float).reshape(2, 2).T, color=VERT, lw=1.6, ls=(0, (5, 3)))
    axes[1].plot(541, 627, "s", color=ORANGE, ms=9)
    for x, y in monticules.values():
        axes[1].plot(x, y, "^", mfc="white", mec=VERT, mew=1.8, ms=8)
    fig.legend(handles=[Line2D([], [], color=BLEU, lw=2, label="Axe d'un pas de tir"),
                        Line2D([], [], ls="", marker="s", color=ORANGE, label="Butte d'arrêt"),
                        Line2D([], [], ls="", marker="o", mfc="white", mec=ROSE, mew=1.8, label="Bosse en travers du fond"),
                        Line2D([], [], color=VERT, ls=(0, (5, 3)), label="Bande presque arasée"),
                        Line2D([], [], ls="", marker="^", mfc="white", mec=VERT, mew=1.8, label="Monticule")],
               loc="outside lower center", ncol=5, frameon=False, fontsize=11)
    for ax in axes:
        cadrer(ax, e, 50)
    sauver(fig, "02_pas_de_tir.png", 90)


def tracer_coupe(terrain, ax, coupe, titre):
    a, d, p, lg = repere(coupe)
    s = np.arange(0, lg, .25)
    z = np.mean([terrain.lire(terrain.z, a + s[:, None] * d + k * p) for k in np.arange(-3, 3.1, 1)], 0)
    ax.plot(s, z, color=ROSE, lw=1.8)
    ax.set(xlabel="Distance le long de la coupe (m)", ylabel="Altitude (m)", xlim=(0, lg))
    ax.set_title(titre, loc="left", fontsize=12)
    ax.spines[["top", "right"]].set_visible(False)
    return s, z


def fig_coupes(terrain, cfg, mesures):
    fig, axes = plt.subplots(4, 1, figsize=(13, 15), layout="constrained")
    for ax, nom, noms in ((axes[0], "En travers, près des buttes", [["Grand pas", 36], ["Pas 1", 141], ["Pas 2", 174], ["Pas 3", 205], ["Pas 4", 237]]),
                          (axes[1], "En travers, à mi-longueur", [["Grand pas", 31], ["Pas 1", 129], ["Pas 2", 163], ["Pas 3", 194], ["Pas 4", 226]])):
        s, z = tracer_coupe(terrain, ax, cfg["coupes"][nom], nom + ", d'ouest en est (hauteurs très agrandies)")
        for t, x in noms:
            ax.text(x, z[abs(s - x) < 12].max() + .35, t, ha="center", fontsize=10)
        ax.margins(y=.14)
    for ax, nom in ((axes[2], "Grand pas"), (axes[3], "Pas 3")):
        m = next(m for m in mesures if m["nom"] == nom)
        x = m["pied"] - m["s"]
        ax.plot(x, m["fond"], color=ROSE, lw=1.8)
        for s, _ in m["bosses"] if nom == "Pas 3" else []:
            z = m["fond"][int(s / PAS)]
            ax.annotate(f"{m['pied'] - s:.0f} m", (m["pied"] - s, z), xytext=(0, 16), textcoords="offset points", ha="center",
                        fontsize=10, arrowprops={"arrowstyle": "-", "color": "#777777", "lw": .8})
        ax.set(xlim=(m["pied"] - m["debut"] + 25, -32), xlabel="Distance au pied de la butte (m)", ylabel="Altitude (m)")
        ax.set_title(f"{nom} : profil du fond, du tireur (à gauche) vers la butte (à droite)", loc="left", fontsize=12)
        ax.spines[["top", "right"]].set_visible(False)
    sauver(fig, "03_coupes.png", 105)


def fig_buttes(terrain):
    vues = [("Grande butte et fosse, au bout du grand pas", (445, 960, 545, 1060), 20, [["Fosse", 497, 1030], ["Butte", 494, 1013], ["Fond du pas", 487, 980]]),
            ("Buttes 1 à 3, au bout des pas courts", (535, 830, 665, 960), 20, [["Butte 1", 561, 917], ["Butte 2", 593, 913], ["Butte 3", 628, 908], ["Traverses", 607, 834]]),
            ("Butte en U et sa plateforme", (485, 540, 605, 660), 20, [["Butte en U", 541, 643], ["Plateforme", 536, 590]]),
            ("Monticules au sud", (450, 470, 550, 570), 20, [["Monticule", 478, 509], ["Monticule", 508, 481], ["Bande", 489, 530]])]
    fig, axes = plt.subplots(2, 2, figsize=(13, 13.6), layout="constrained")
    for ax, (titre, e, barre, noms) in zip(axes.flat, vues):
        terrain.fond(ax, e, 1.0)
        ax.set_title(titre, loc="left", fontsize=12.5)
        cadrer(ax, e, barre)
        noter(ax, noms, 10.5)
    sauver(fig, "04_buttes.png", 100)


def fig_sources(cfg):
    e0, n0, e1, n1 = cfg["cadre_sources"]
    vues = [("carte_etat_major", "Carte d'état-major, XIXe siècle, avant le champ de tir"), ("carte_ign_1950", "Carte IGN vers 1950 : « Ancien champ de tir »"),
            ("photo_1950-1965", "Photo de 1950-1965"), ("photo_1965-1980", "Photo de 1965-1980")]
    fig, axes = plt.subplots(2, 2, figsize=(13, 15.6), layout="constrained")
    for ax, (f, titre) in zip(axes.flat, vues):
        img = plt.imread(SOURCES / f"{f}.jpg")
        ax.imshow(img, extent=(e0, e1, n0, n1), cmap="gray")
        ax.set_title(titre, loc="left", fontsize=12.5)
        cadrer(ax, (220, 340, 820, 1100), 100)
    sauver(fig, "05_cartes_et_photos.png", 95)


def fig_autres(terrain, cfg):
    fig = plt.figure(figsize=(13, 9.6), layout="constrained")
    g = fig.add_gridspec(3, 2, width_ratios=[1.25, 1])
    ax = fig.add_subplot(g[:, 0])
    e = (60, 90, 320, 440)
    terrain.fond(ax, e, 1.1)
    for nom in ("Creux ouest", "Creux est", "Creux de la clairière"):
        c = cfg["coupes"][nom]
        ax.plot(c[::2], c[1::2], color=ROSE, lw=2, ls=(0, (4, 2)))
    noter(ax, [["Ancienne clairière", 175, 385], ["Chemins", 262, 262], ["Creux ouest", 168, 184], ["Creux est", 262, 178],
               ["Creux de la clairière", 140, 300]], 10.5)
    cadrer(ax, e, 50)
    for i, nom in enumerate(("Creux ouest", "Creux est", "Creux de la clairière")):
        tracer_coupe(terrain, fig.add_subplot(g[i, 1]), cfg["coupes"][nom], nom + ", d'ouest en est")
    sauver(fig, "06_autres_formes.png", 100)


# --- Programme --------------------------------------------------------------------

def main():
    cfg = tomllib.loads((SORTIE / "config.toml").read_text(encoding="utf-8"))
    terrain, o = charger(cfg), cfg["origine"]
    mesures = [mesurer_pas(terrain, n, p) for n, p in cfg["pas"].items()]
    bosses = []
    for m in mesures:
        e, n = point(m, m["debut"])
        m["ligne"] |= {"E_debut_L93": round(e + o[0]), "N_debut_L93": round(n + o[1])}
        print(m["nom"], {k: round(float(v), 2) for k, v in m["ligne"].items() if k != "pas"})
        for s, h in m["bosses"]:
            bosses.append({"pas": m["nom"], "distance_au_pied_de_butte_m": m["pied"] - s, "hauteur_m": h})
        print("   bosses à", [round(m["pied"] - s) for s, _ in m["bosses"]], "m du pied de la butte")
    ecrire(SORTIE / "pas_de_tir.csv", [m["ligne"] for m in mesures])
    ecrire(SORTIE / "bosses.csv", bosses)

    courts = [m["pied"] - s for m in mesures if m["nom"] in ("Pas 1", "Pas 2", "Pas 3") for s, _ in m["bosses"]]
    grand = [m["pied"] - s for m in mesures if m["nom"] == "Grand pas" for s, _ in m["bosses"]]
    tests = []
    for nom, x in (("Pas 1, 2 et 3 ensemble", courts), ("Grand pas", grand)):
        e, ph, p = test_regularite(x)
        tests.append({"pas": nom, "bosses": len(x), "ecart_moyen_a_la_grille_de_50_m": e, "phase_m": ph, "p": p})
        print("Grille de 50 m :", tests[-1])
    ecrire(SORTIE / "regularite_50_m.csv", tests)

    # Monticules : position par rapport à l'axe du pas 1 et de la bande, prolongés vers le sud.
    a, d, _, lg = repere(cfg["bande"]["axe"])
    axes = {"Pas 1": (point(mesures[1], mesures[1]["pied"]), mesures[1]["d"]), "Bande": (a + lg * d, d)}
    lignes = []
    for nom, q in cfg["monticules"].items():
        for axe, (fin, d) in axes.items():
            v = fin - np.array(q)
            lignes.append({"monticule": nom, "axe": axe, "distance_au_bout_nord_m": v @ d, "ecart_a_l_axe_m": -(v @ [d[1], -d[0]])})
            print(nom, "/", axe, round(v @ d), "m, écart", round(lignes[-1]["ecart_a_l_axe_m"], 1))
    ecrire(SORTIE / "monticules.csv", lignes)

    cap = np.mean([m["ligne"]["cap_deg"] for m in mesures])
    lignes = [{"ouvrage": n, **mesurer_butte(terrain, cap, b)} for n, b in cfg["buttes"].items()]
    for l in lignes:
        print(l["ouvrage"], {k: round(float(v), 2) for k, v in l.items() if k != "ouvrage"})
    ecrire(SORTIE / "buttes.csv", lignes)

    general = tomllib.loads((GARREBOURG / "config.toml").read_text(encoding="utf-8")) | {"origine": o}
    forme = (terrain.z.shape[0] // 2, terrain.z.shape[1] // 2)
    urbain, voies, _, date = lire_osm(general, forme, SORTIE / "osm_champ_de_tir.json")
    t = chercher_tertres(terrain, general, urbain, voies)
    print(f"OSM du {date} ; {len(t)} tertres, dont {int(t[:, 4].sum())} groupés, soit {len(t) / ((~urbain).sum() / 1e4):.2f} par ha")

    fig_ensemble(terrain)
    fig_pas(terrain, mesures, cfg["bande"]["axe"], cfg["monticules"])
    fig_coupes(terrain, cfg, mesures)
    fig_buttes(terrain)
    fig_sources(cfg)
    fig_autres(terrain, cfg)


if __name__ == "__main__":
    main()
