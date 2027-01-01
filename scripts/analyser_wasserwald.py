"""Compare les plans archéologiques publiés du Wasserwald et du Bannwald au relief LiDAR HD.

    uv run python scripts/analyser_wasserwald.py

Entrées : bannwald-wasserwald.zip (dalles MNT), analyse/config.toml (réglages) et le PDF de
Meyer & Nüsslein 2014 (plans vectoriels). Sorties : figures et tableaux dans analyse/.
"""
import csv
import os
import tomllib
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from functools import partial

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pymupdf
from matplotlib.lines import Line2D
from scipy.ndimage import gaussian_filter, map_coordinates

from visualiser_dalles import HALO, RACINE, lire, lister_dalles, micro_relief, ombrage

DOSSIER = RACINE / "datasets" / "bannwald-wasserwald"
SORTIE = DOSSIER / "analyse"
TIRAGES = 300                      # placements au hasard par mur
SEUILS = (0.05, 0.20)              # p : détecté / incertain / non détecté
STYLE = {                          # couleur, trait
    "détecté": ("#1f6fd6", "-"), "incertain": ("#f2b705", (0, (5, 2))),
    "non détecté": ("#d6249f", (0, (1.2, 1.6))), "sous la route": ("#111111", (0, (1.2, 1.6))),
}
AUTRE = {"falaise": "#7a5cc0", "chemin creux": "#17a398", "pierrier": "#2f9e44",
         "terrasse": "#e8702a", "tombes": "#b3261e", "bâti ou éboulis": "#8c5a2b"}


# --- Relief --------------------------------------------------------------------

class Terrain:
    """Mosaïque des dalles, adressée en mètres (E, N) depuis l'origine locale."""

    def __init__(self, source, origine):
        sources = source if isinstance(source, (list, tuple)) else [source]       # une ou plusieurs archives
        dalles = [(ident, *lire(chemin)) for s in sources for ident, chemin, _ in lister_dalles(s)]
        self.pas = dalles[0][2]
        xs = [int(i[:4]) for i, *_ in dalles]
        ys = [int(i[5:]) for i, *_ in dalles]
        n = round(1000 / self.pas)
        z = np.full(((max(ys) - min(ys) + 1) * n, (max(xs) - min(xs) + 1) * n), np.nan)
        for (ident, za, _), x, y in zip(dalles, xs, ys):
            l, c = (max(ys) - y) * n, (x - min(xs)) * n
            z[l:l + n, c:c + n] = za
        self.z = z
        self.e0 = min(xs) * 1000 - origine[0]
        self.n1 = max(ys) * 1000 - origine[1]
        plein = np.nan_to_num(z, nan=np.nanmean(z))
        # Crêtes étroites : détail d'environ 1 m moins relief d'environ 3 m, borné pour
        # qu'un talus de route ne pèse pas plus qu'un mur.
        s = 1 / self.pas
        with ThreadPoolExecutor() as ex:          # quatre calculs indépendants
            micro, ombre = ex.submit(micro_relief, z, self.pas), ex.submit(ombrage, z, self.pas)
            fin, large = (ex.submit(gaussian_filter, plein, k * s) for k in (.8, 3))
            self.micro, self.ombre = micro.result(), ombre.result()
            self.crete = np.clip(fin.result() - large.result(), -.10, .15)

    def lire(self, grille, pts, ordre=1):
        pts = np.asarray(pts, float)
        lig = (self.n1 - pts[..., 1]) / self.pas - .5
        col = (pts[..., 0] - self.e0) / self.pas - .5
        if ordre == 0:
            l = np.clip(np.rint(lig).astype(int), 0, grille.shape[0] - 1)
            c = np.clip(np.rint(col).astype(int), 0, grille.shape[1] - 1)
            return grille[l, c]
        return map_coordinates(grille, [lig, col], order=ordre, mode="nearest")

    def fond(self, ax, emprise, contraste=1.0):
        e0, n0, e1, n1 = emprise
        l0, l1 = round((self.n1 - n1) / self.pas), round((self.n1 - n0) / self.pas)
        c0, c1 = round((e0 - self.e0) / self.pas), round((e1 - self.e0) / self.pas)
        o, m = self.ombre[l0:l1, c0:c1], self.micro[l0:l1, c0:c1]
        img = (o - np.median(o)) / (np.percentile(o, 98) - np.percentile(o, 2)) + .9 * np.clip(m, -.5, .5)
        ax.imshow(img, cmap="gray", vmin=-.75 / contraste, vmax=.65 / contraste,
                  extent=(e0, e1, n0, n1), interpolation="bicubic")
        ax.set(xlim=(e0, e1), ylim=(n0, n1), xticks=[], yticks=[])


# --- Plans publiés (tracés vectoriels du PDF) ----------------------------------

def sous_traces(dessin):
    """Découpe un tracé PDF en lignes brisées."""
    traces, cours = [], []
    for it in dessin["items"]:
        if it[0] == "l":
            p = [(it[1].x, it[1].y), (it[2].x, it[2].y)]
        elif it[0] == "c":
            q = np.array([(a.x, a.y) for a in it[1:5]])
            t = np.linspace(0, 1, 9)[:, None]
            p = ((1-t)**3*q[0] + 3*(1-t)**2*t*q[1] + 3*(1-t)*t*t*q[2] + t**3*q[3]).tolist()
        elif it[0] == "re":
            r = it[1]
            p = [(r.x0, r.y0), (r.x1, r.y0), (r.x1, r.y1), (r.x0, r.y1), (r.x0, r.y0)]
        else:
            q = it[1]
            p = [(a.x, a.y) for a in (q.ul, q.ur, q.lr, q.ll, q.ul)]
        if cours and abs(cours[-1][0]-p[0][0]) + abs(cours[-1][1]-p[0][1]) < 1e-3:
            cours += p[1:]
        else:
            if cours:
                traces.append(cours)
            cours = list(p)
    return traces + ([cours] if cours else [])


def nature(page, d, pts):
    """Type d'objet d'après la charte graphique de chaque figure (None = ignoré)."""
    trait = tuple(round(v, 1) for v in d["color"]) if d["color"] else None
    fond = tuple(round(v, 1) for v in d["fill"]) if d["fill"] else None
    ep = round(d["width"] or 0, 2)
    if page == 5:
        ferme = len(pts) > 12 and np.hypot(*(pts[0] - pts[-1])) < .5 and np.ptp(pts, axis=0).max() < 5
        if ep == .2 and ferme:
            return "pierrier"
        return {1.0: "mur", 2.0: "falaise", .5: "bâti ou éboulis", .4: "chemin creux"}.get(ep)
    if page == 28:
        if trait == (.6, .3, .1):
            return "mur"
        if trait == (0, 0, 0) and ep == 3:
            return "falaise"
        if fond in ((1, .5, .2), (1, .8, .4)):
            return "terrasse"
        if fond in ((.9, .2, .2), (.9, .3, .2)):
            return "tombes" if len(pts) < 8 else "pierrier"
        return None
    noir = fond is not None and max(fond) < .2
    return "mur" if noir and np.ptp(pts, axis=0).max() > 5 else None


def lire_plan(doc, page, cadre):
    p = doc[page - 1]
    objets, i = [], -1
    for d in p.get_drawings():
        for t in sous_traces(d):
            i += 1
            pts = np.array([tuple(pymupdf.Point(*a) * p.rotation_matrix) for a in t])
            k = nature(page, d, pts)
            x, y = pts.T
            if k and len(pts) > 1 and x.max() >= cadre[0] and x.min() <= cadre[2] \
                    and y.min() >= cadre[1] and y.max() <= cadre[3]:
                objets.append({"num": i, "nature": k, "pts": pts})
    return objets


# --- Calage --------------------------------------------------------------------

def caler(reperes, modele):
    """Transformation plan -> terrain par moindres carrés, avec erreur en validation croisée."""
    r = np.array(reperes, float)
    centre = r[:, :2].mean(0)
    u, v = r[:, 0] - centre[0], centre[1] - r[:, 1]

    def ajuster(k):
        if modele == "affine":
            g = np.c_[u, v, np.ones(len(u))]
            return np.linalg.lstsq(g[k], r[k, 2:], rcond=None)[0].T
        n = len(u)
        m = np.r_[np.c_[u, -v, np.ones(n), np.zeros(n)], np.c_[v, u, np.zeros(n), np.ones(n)]]
        a, b, e, f = np.linalg.lstsq(m[np.r_[k, k]], np.r_[r[k, 2], r[k, 3]], rcond=None)[0]
        return np.array([[a, -b, e], [b, a, f]])

    def appliquer(t, pts):
        pts = np.asarray(pts, float)
        return np.c_[pts[:, 0] - centre[0], centre[1] - pts[:, 1], np.ones(len(pts))] @ t.T

    tous = np.ones(len(r), bool)
    t = ajuster(tous)
    ecarts = np.hypot(*(appliquer(t, r[:, :2]) - r[:, 2:]).T)
    croises = []
    if len(r) > 3:
        for i in range(len(r)):
            k = tous.copy()
            k[i] = False
            croises.append(np.hypot(*(appliquer(ajuster(k), r[i:i+1, :2]) - r[i, 2:])[0]))
    w, s, vt = np.linalg.svd(t[:, :2])
    rot = w @ vt
    bilan = {"reperes": len(r), "echelle_m_par_pt": np.sqrt(s.prod()), "echelle_min": s[1], "echelle_max": s[0],
             "rotation_deg": np.degrees(np.arctan2(rot[1, 0], rot[0, 0])),
             "ecart_moyen_m": np.sqrt((ecarts**2).mean()), "ecart_max_m": ecarts.max(),
             "ecart_croise_m": np.sqrt(np.mean(np.square(croises))) if croises else np.nan}
    return (lambda pts: appliquer(t, pts)), bilan


# --- Correspondance mur par mur --------------------------------------------------

def densifier(pts, pas=1.0):
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(pts, axis=0).T))]
    s = np.linspace(0, d[-1], max(2, int(d[-1] / pas) + 1))
    return np.c_[np.interp(s, d, pts[:, 0]), np.interp(s, d, pts[:, 1])], d[-1]


def troncons(pts, maxi=90):
    p, longueur = densifier(pts)
    n = max(1, round(longueur / maxi))
    return [b for b in np.array_split(p, n) if len(b) > 1]


class Champ:
    """Crêtes autour d'un site, avec lecture rapide d'un tracé à tous les décalages permis."""

    def __init__(self, terrain, site, rayon):
        self.pas, self.site, self.rayon = terrain.pas, site, rayon
        marge = 150 + 2 * rayon                # un tracé posé au bord reste dans le champ
        self.e0, self.n1 = site[0] - marge, site[3] + marge
        e = np.arange(self.e0, site[2] + marge, self.pas) + self.pas / 2
        n = np.arange(self.n1, site[1] - marge, -self.pas) - self.pas / 2
        self.large = len(e)
        self.valeurs = terrain.lire(terrain.crete, np.stack(np.meshgrid(e, n), -1), 0).astype("float32").ravel()
        g = np.arange(-round(rayon / self.pas), round(rayon / self.pas) + 1, 3)      # tous les 1,5 m
        dl, dc = (a.ravel() for a in np.meshgrid(g, g))
        k = np.hypot(dl, dc) * self.pas <= rayon
        self.dl, self.dc = dl[k], dc[k]

    def meilleur(self, pts):
        """Meilleure note du tracé en le déplaçant de `rayon` au plus et en le tournant de ±6°."""
        c, mieux = pts.mean(0), (-9, None, 0)
        for a in np.radians((-6, -3, 0, 3, 6)):
            q = tourner(pts, a, c)
            lig = np.floor((self.n1 - q[:, 1]) / self.pas).astype(int)
            col = np.floor((q[:, 0] - self.e0) / self.pas).astype(int)
            notes = self.valeurs[(lig * self.large + col)[None] + (self.dl * self.large + self.dc)[:, None]].mean(1)
            i = notes.argmax()
            if notes[i] > mieux[0]:
                d = np.array([self.dc[i], -self.dl[i]]) * self.pas
                mieux = (float(notes[i]), q + d, float(np.hypot(*d)))
        return mieux


def tourner(pts, a, c):
    return (pts - c) @ np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]) + c


def tester(champ, pts, graine):
    """Compare la note du mur à celle du même tracé posé au hasard dans le site."""
    alea, site = np.random.default_rng(graine), champ.site
    note, cale, decalage = champ.meilleur(pts)
    c, hasard = pts.mean(0), []
    while len(hasard) < TIRAGES:
        cible = np.array([alea.uniform(site[0], site[2]), alea.uniform(site[1], site[3])])
        if np.hypot(*(cible - c)) >= 2.5 * champ.rayon:
            q = tourner(pts, np.radians(alea.uniform(-30, 30)), c) + cible - c
            hasard.append(champ.meilleur(q)[0])
    return note, cale, decalage, (1 + np.sum(np.array(hasard) >= note)) / (TIRAGES + 1)


def tester_ensemble(champ, traces):
    """Note du plan entier (décalage résiduel <= rayon / 2) contre le plan déplacé de 40 à 140 m."""
    pts = np.vstack(traces)
    k = np.hypot(champ.dl, champ.dc) * champ.pas <= champ.rayon / 2

    def note(d):
        lig = np.floor((champ.n1 - pts[:, 1] - d[1]) / champ.pas).astype(int)
        col = np.floor((pts[:, 0] + d[0] - champ.e0) / champ.pas).astype(int)
        i = (lig * champ.large + col)[None] + (champ.dl[k] * champ.large + champ.dc[k])[:, None]
        return champ.valeurs[i].mean(1).max()

    alea = np.random.default_rng(0)
    r, a = alea.uniform(40, 140, TIRAGES), alea.uniform(0, 2 * np.pi, TIRAGES)
    hasard = np.array([note(d) for d in np.c_[r * np.cos(a), r * np.sin(a)]])
    reel = note((0, 0))
    return {"note_plan_m": reel, "note_hasard_moy_m": hasard.mean(), "note_hasard_max_m": hasard.max(),
            "p_ensemble": (1 + np.sum(hasard >= reel)) / (TIRAGES + 1)}


# --- Figures ---------------------------------------------------------------------

def echelle(ax, longueur):
    (e0, e1), (n0, n1) = ax.get_xlim(), ax.get_ylim()
    x, y = e0 + .04 * (e1 - e0), n0 + .04 * (n1 - n0)
    ax.plot([x, x + longueur], [y, y], color="white", lw=6, solid_capstyle="butt")
    ax.plot([x, x + longueur], [y, y], color="black", lw=3, solid_capstyle="butt")
    ax.text(x + longueur / 2, y + .012 * (n1 - n0), f"{longueur} m", ha="center", va="bottom",
            fontsize=9, path_effects=HALO)


def etiquettes(ax, liste):
    for texte, e, n in liste:
        ax.text(e, n, texte, fontsize=8.5, ha="center", va="center", path_effects=HALO)


def legende(fig, noms):
    traits = [Line2D([], [], color=STYLE[n][0], ls=STYLE[n][1], lw=2.4, label=f"Mur {n}") if n in STYLE
              else Line2D([], [], color=AUTRE[n], lw=1.4, label=n.capitalize()) for n in noms]
    fig.legend(handles=traits, loc="outside lower center", ncol=4, fontsize=10, frameon=False)


def fig_plan(terrain, plan, objets, murs, emprise, fichier, noms=()):
    e0, n0, e1, n1 = emprise
    large = (e1 - e0) > (n1 - n0)
    h = 12 * (n1 - n0) / (e1 - e0)
    fig, axes = plt.subplots(*((2, 1) if large else (1, 2)), layout="constrained",
                             figsize=(12, 2 * h + 1.2) if large else (15, 7.5 * (n1 - n0) / (e1 - e0) + 1))
    for ax in axes:
        terrain.fond(ax, emprise)
    axes[0].set_title("Relief LiDAR seul", loc="left", fontsize=12)
    axes[1].set_title(f"{plan['titre']}, calé sur le relief", loc="left", fontsize=12)
    vus = []
    for o in objets:
        if o["nature"] != "mur":
            axes[1].plot(*o["terrain"].T, color=AUTRE[o["nature"]], lw=1.1)
            vus.append(o["nature"])
    for m in murs:
        coul, trait = STYLE[m["classe"]]
        axes[1].plot(*m["trace"].T, color="white", lw=3, alpha=.55, solid_capstyle="butt")
        axes[1].plot(*m["trace"].T, color=coul, ls=trait, lw=1.9)
    etiquettes(axes[1], noms)
    legende(fig, [c for c in STYLE if any(m["classe"] == c for m in murs)] + [c for c in AUTRE if c in vus])
    for ax in axes:
        ax.set(xlim=(e0, e1), ylim=(n0, n1))
        echelle(ax, 100)
    fig.savefig(SORTIE / fichier, dpi=150, bbox_inches="tight")
    plt.close(fig)


def profil(terrain, coupe, demi=1.0):
    """Altitude relative le long d'une coupe, moyennée sur 2 m de large, pente générale retirée."""
    a, b = np.array(coupe[:2], float), np.array(coupe[2:], float)
    lg = np.hypot(*(b - a))
    s = np.arange(0, lg + .01, .25)
    t = (b - a) / lg
    nrm = np.array([-t[1], t[0]])
    z = np.mean([terrain.lire(terrain.z, a + s[:, None] * t + d * nrm) for d in np.linspace(-demi, demi, 5)], 0)
    bout = max(4, len(s) // 10)
    k = np.r_[:bout, len(s) - bout:len(s)]
    return s, z - np.polyval(np.polyfit(s[k], z[k], 1), s)


def fig_sanctuaires(terrain, cfg, doc, bilans):
    fig, axes = plt.subplots(2, 2, figsize=(12, 12.6), layout="constrained")
    for ligne, (nom, s) in zip(axes, cfg["sanctuaires"].items()):
        plan = lire_plan(doc, 30, s["cadre"])
        vers, bilan = caler(s["reperes"], "similitude")
        bilans.append({"plan": f"sanctuaire {nom} (fig. 34)", **bilan})
        for ax in ligne:
            terrain.fond(ax, s["emprise"])
            echelle(ax, 20)
        ligne[0].set_title(s["titre"] + " : relief", loc="left", fontsize=12)
        ligne[1].set_title("Plan publié (fig. 34) superposé", loc="left", fontsize=12)
        for o in plan:
            q = vers(o["pts"])
            ligne[1].plot(*np.r_[q, q[:1]].T, color="white", lw=2.6, alpha=.6)
            ligne[1].plot(*np.r_[q, q[:1]].T, color=STYLE["détecté"][0], lw=1.3)
        pts = np.array(s["reperes"])
        ligne[1].plot(pts[:, 2], pts[:, 3], "o", ms=7, mfc="#f2b705", mec="black")
    fig.savefig(SORTIE / "03_sanctuaires.png", dpi=150)
    plt.close(fig)


def fig_nouveautes(terrain, cfg, mesures):
    fig, axes = plt.subplots(4, 4, figsize=(16, 12.6), height_ratios=(3, 1, 3, 1), layout="constrained")
    for i, f in enumerate(cfg["nouveau"]):
        haut, bas = axes[i // 4 * 2, i % 4], axes[i // 4 * 2 + 1, i % 4]
        terrain.fond(haut, f["emprise"], .9)
        e0, n0, e1, n1 = f["emprise"]
        c = f["coupe"]
        haut.plot(c[::2], c[1::2], color="#d6249f", lw=2)
        for t in f["trait"]:
            for x, y in t:
                haut.plot(x, y, marker="+", color="#f2b705", ms=9, mew=2)
        haut.set_title(f"{f['id']}. {f['titre']}", loc="left", fontsize=11)
        haut.set(xlim=(e0, e1), ylim=(n0, n1))
        echelle(haut, 20)
        tracer_profil(bas, *profil(terrain, c))
    fig.savefig(SORTIE / "05_formes_non_cartographiees.png", dpi=150)
    plt.close(fig)
    fig, axes = plt.subplots(1, len(cfg["temoin"]), figsize=(12, 3), layout="constrained")
    for ax, t in zip(axes, cfg["temoin"]):
        tracer_profil(ax, *profil(terrain, t["coupe"]))
        ax.set_title(t["titre"], loc="left", fontsize=11)
    fig.savefig(SORTIE / "06_profils_voies.png", dpi=150)
    plt.close(fig)
    for f in cfg["nouveau"] + cfg["temoin"]:
        s, z = profil(terrain, f["coupe"])
        mesures.append({"forme": f.get("id", "témoin"), "titre": f["titre"], "longueur_coupe_m": s[-1],
                        "bosse_max_m": z.max(), "creux_max_m": z.min()})


def tracer_profil(ax, s, z):
    ax.plot(s, z * 100, color="#d6249f", lw=2)
    ax.axhline(0, color="#999999", lw=.8)
    ax.set(xlabel="Distance le long de la coupe (m)", ylabel="Écart (cm)", xlim=(0, s[-1]))
    ax.spines[["top", "right"]].set_visible(False)


def fig_secteur(terrain, sec, mesures):
    e0, n0, e1, n1 = sec["emprise"]
    fig, axes = plt.subplots(2, 1, figsize=(12, 15), layout="constrained")
    for ax in axes:
        terrain.fond(ax, sec["emprise"], 1.15)
    for genre, coul, trait in (("murs", *STYLE["détecté"]), ("talus", AUTRE["terrasse"], "-")):
        for nom, pts in sec[genre]:
            pts = np.array(pts, float)
            axes[1].plot(*pts.T, color="white", lw=3.4, alpha=.6)
            axes[1].plot(*pts.T, color=coul, ls=trait, lw=2)
            axes[1].annotate(nom, pts.mean(0), xytext=(9, 7), textcoords="offset points", fontsize=12, path_effects=HALO)
            _, lg = densifier(pts)
            mesures.append({"forme": nom, "titre": f"{sec['titre']} ({genre})", "longueur_trace_m": lg})
    axes[0].set_title(f"{sec['titre']} : relief LiDAR seul", loc="left", fontsize=12)
    axes[1].set_title("Murs probables (bleu) et talus (orange) lus sur le relief", loc="left", fontsize=12)
    for ax in axes:
        ax.set(xlim=(e0, e1), ylim=(n0, n1))
        echelle(ax, 100)
    fig.savefig(SORTIE / "07_secteur_non_releve.png", dpi=140, bbox_inches="tight")
    plt.close(fig)


def fig_ensemble(terrain, cfg):
    fig, ax = plt.subplots(figsize=(11, 11), layout="constrained")
    terrain.fond(ax, (0, 150, 2050, 2100))
    for nom, (e0, n0, e1, n1) in (("Bannwald", cfg["plans"]["bannwald"]["site"]),
                                  ("Wasserwald", cfg["plans"]["wasserwald"]["site"])):
        ax.add_patch(plt.Rectangle((e0, n0), e1 - e0, n1 - n0, fill=False, ec="#1f6fd6", lw=2))
        ax.text(e0 + 12, n1 - 18, nom, va="top", fontsize=15, path_effects=HALO)
    for f in cfg["nouveau"]:
        e, n = np.mean(f["coupe"][::2]), np.mean(f["coupe"][1::2])
        ax.text(e, n, f["id"], ha="center", va="center", fontsize=11,
                bbox=dict(boxstyle="circle,pad=.25", fc="#f2b705", ec="black"))
    echelle(ax, 200)
    fig.savefig(SORTIE / "01_vue_ensemble.png", dpi=130)
    plt.close(fig)


# --- Programme -------------------------------------------------------------------

def ecrire(chemin, lignes):
    with open(chemin, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for l in lignes for k in l)))
        w.writeheader()
        w.writerows({k: round(float(v), 3) if isinstance(v, (float, np.floating)) else v for k, v in l.items()}
                    for l in lignes)


def main():
    cfg = tomllib.loads((SORTIE / "config.toml").read_text(encoding="utf-8"))
    terrain = Terrain(DOSSIER / "bannwald-wasserwald.zip", cfg["origine"])
    doc = pymupdf.open(SORTIE / cfg["pdf"])
    bilans, mesures = [], []
    for numero, (nom, plan) in zip(("02", "04"), cfg["plans"].items()):
        objets = lire_plan(doc, plan["page"], plan["cadre"])
        vers, bilan = caler(plan["reperes"], plan["modele"])
        bilans.append({"plan": nom, **bilan})
        noms_murs = {i: n for n, l in plan.get("noms", {}).items() for i in l}
        murs, champ = [], Champ(terrain, plan["site"], plan["recherche"])
        for o in objets:
            o["terrain"] = vers(o["pts"])
            if o["nature"] != "mur":
                continue
            for j, t in enumerate(troncons(o["terrain"])):
                if len(t) < 12 or not (plan["site"][0] <= t[:, 0].mean() <= plan["site"][2]
                                       and plan["site"][1] <= t[:, 1].mean() <= plan["site"][3]):
                    continue
                murs.append({"num": o["num"], "troncon": j + 1, "element": noms_murs.get(o["num"], ""),
                             "E": t[:, 0].mean(), "N": t[:, 1].mean(), "longueur_m": len(t) - 1, "trace": t})
        with ProcessPoolExecutor(min(6, os.cpu_count())) as ex:
            tests = list(ex.map(partial(tester, champ), [m["trace"] for m in murs], range(len(murs)), chunksize=4))
        for m, (note, cale, dec, p) in zip(murs, tests):
            classe = ("détecté", "incertain", "non détecté")[np.searchsorted(SEUILS, p, side="left")]
            m.update(note_m=note, decalage_m=dec, p=p,
                     classe="sous la route" if m["num"] in plan.get("route", []) else classe)
        bilans[-1].update(tester_ensemble(champ, [m["trace"] for m in murs if m["classe"] != "sous la route"]))
        ecrire(SORTIE / f"murs_{nom}.csv", [{k: v for k, v in m.items() if k != "trace"} for m in murs])
        testes = [m for m in murs if m["classe"] != "sous la route"]
        for c in STYLE:
            l = [m["longueur_m"] for m in murs if m["classe"] == c]
            print(f"{nom:11} {c:14} {len(l):3} tronçons {sum(l):5} m")
        for n in plan.get("noms", {}):
            l = [m for m in murs if m["element"] == n]
            print(f"   {n:30} {sum(m['longueur_m'] for m in l):4} m  " + "  ".join(
                f"{c} {sum(m['longueur_m'] for m in l if m['classe'] == c)}" for c in STYLE))
        print(f"{nom:11} attendus « détectés » par hasard : {SEUILS[0] * len(testes):.1f} / {len(testes)}")
        fig_plan(terrain, plan, objets, murs, plan["vue"], f"{numero}_{nom}_plan_et_relief.png",
                 plan.get("etiquettes", []))
    fig_sanctuaires(terrain, cfg, doc, bilans)
    fig_nouveautes(terrain, cfg, mesures)
    fig_secteur(terrain, cfg["secteur"], mesures)
    fig_ensemble(terrain, cfg)
    ecrire(SORTIE / "calages.csv", bilans)
    ecrire(SORTIE / "profils.csv", mesures)
    for b in bilans:
        print({k: round(v, 2) if isinstance(v, float) else v for k, v in b.items()})
    for m in mesures:
        print({k: round(float(v), 2) if not isinstance(v, str) else v for k, v in m.items()})


if __name__ == "__main__":
    main()
