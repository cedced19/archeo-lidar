"""Vue 3D interactive des secteurs peu étudiés de Garrebourg, dans une page HTML autonome.

    uv run python scripts/visualiser_3d_secteurs.py

À lancer après analyser_secteurs_peu_etudies.py, dont il reprend les réglages et les résultats.
La page analyse_lidar/vue_3d.html s'ouvre dans un navigateur, sans connexion ni serveur.
"""
import csv
import io
import tomllib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter1d

from analyser_secteurs_peu_etudies import DOSSIER, GENERAL, PHOTOS, ROSE, SORTIE, VUES, lire_cadastre
from analyser_wasserwald import Terrain, profil, tracer_profil
from visualiser_3d import calque, ecrire_page, image, relief

BLEU, NOIR, VERT, ROUGE, JAUNE = "#1f6fd6", "#111111", "#0b7a43", "#d62828", "#f2b705"
IGN = "Photo aérienne IGN, {}."


def lire_csv(nom):
    fichier = SORTIE / nom
    if not fichier.exists():
        raise SystemExit(f"{nom} manque : lancer d'abord scripts/analyser_secteurs_peu_etudies.py")
    with open(fichier, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def fermer(pts):
    return [list(map(float, p)) for p in [*pts, pts[0]]]


# --- Calques -------------------------------------------------------------------

def secteurs(cfg, cadastre):
    traits = []
    for s in cfg["secteurs"].values():
        if "cadre" in s:
            e0, n0, e1, n1 = s["cadre"]
            traits.append({"pts": fermer([(e0, n0), (e1, n0), (e1, n1), (e0, n1)]), "coul": NOIR, "larg": 2.5})
        else:
            traits += [{"pts": c.round(1).tolist(), "larg": 2.5} for n, c in cadastre if n == s["cadastre"]]
    return calque("secteurs", "Secteurs étudiés", BLEU, True, traits=traits,
                  legende=[("Lieu-dit du cadastre", BLEU, "solid"), ("Rectangle ajouté", NOIR, "solid")])


def formes(cfg, vue):
    """Levées de terre, replat du gradin ouest et formes entourées."""
    e, n = cfg["anneau"]["centre"]
    ronds = [{"centre": f[:2], "rayon": f[2]} for f in vue["entourer"]]
    for l in lire_csv("gradin_ouest.csv"):
        a, r = np.radians(float(l["direction_deg"])), float(l["distance_m"])
        ronds.append({"centre": [round(e + r * np.sin(a), 1), round(n + r * np.cos(a), 1)], "rayon": 1.5, "larg": 2.4})
    return calque("formes", "Formes lues sur le relief", ROSE, True, ronds=ronds,
                  traits=[{"pts": p, "larg": 1.8} for p in cfg["levees"].values()])


def tertres(origine):
    ronds = [{"centre": [round(float(l["E_L93"]) - origine[0], 1), round(float(l["N_L93"]) - origine[1], 1)], "rayon": 4,
              "larg": 1, "coul": ROUGE if l["groupe"] == "oui" else JAUNE} for l in lire_csv("tertres.csv")]
    return calque("tertres", "Tertres détectés dans les secteurs", ROUGE, ronds=ronds,
                  legende=[("Groupé", ROUGE, "solid"), ("Isolé, peu sûr", JAUNE, "solid")])


def photos(epoque):
    images = []
    for f in sorted(PHOTOS.glob(f"*_{epoque}.png")):
        e0, n0, e1, n1 = VUES[f.stem.split("_")[0]]
        images.append({"image": image(Image.open(f).convert("RGB"), quality=80), "coins": [[e0, n1], [e1, n1], [e0, n0]]})
    return calque(f"photo_{epoque[:4]}", f"Photos de {epoque}", "#777", images=images)


# --- Images des fiches -----------------------------------------------------------

def extrait_photo(nom, cadre):
    """Partie d'une photo ancienne ; cadre en mètres locaux [E min, N min, E max, N max]."""
    img = Image.open(PHOTOS / f"{nom}.png").convert("RGB")
    e0, n0, e1, n1 = VUES[nom.split("_")[0]]
    kx, ky = img.width / (e1 - e0), img.height / (n1 - n0)
    a, b, c, d = cadre
    if a < e0 or b < n0 or c > e1 or d > n1:
        raise SystemExit(f"Le cadre {cadre} dépasse la photo {nom}.")
    return image(img.crop([round(v) for v in ((a - e0) * kx, (n1 - d) * ky, (c - e0) * kx, (n1 - b) * ky)]), quality=84)


def figure_coupe(terrain, coupe, altitude):
    fig, ax = plt.subplots(figsize=(6, 3), layout="constrained")
    if altitude:                                       # la pente fait partie de la forme
        a, b = np.array(coupe[:2], float), np.array(coupe[2:], float)
        s = np.arange(0, np.hypot(*(b - a)), .25)
        z = terrain.lire(terrain.z, a + s[:, None] * (b - a) / np.hypot(*(b - a)))
        ax.plot(s, gaussian_filter1d(z, 2), color=ROSE, lw=2)
        ax.set(xlabel="Distance le long de la coupe (m)", ylabel="Altitude (m)", xlim=(0, s[-1]))
        ax.spines[["top", "right"]].set_visible(False)
    else:
        tracer_profil(ax, *profil(terrain, coupe))
    tampon = io.BytesIO()
    fig.savefig(tampon, dpi=130)
    plt.close(fig)
    return image(Image.open(tampon).convert("RGB"), "PNG", optimize=True)


def points(terrain, coupes, liste):
    for p in liste:
        images = []
        for im in p.get("images", []):
            if "photo" in im:
                src, source = extrait_photo(im["photo"], im["cadre"]), IGN.format(im["photo"].split("_")[1])
            else:
                src = figure_coupe(terrain, coupes[im["coupe"]], im.get("altitude", False))
                source = "Mesuré sur le LiDAR."
            images.append({"src": src, "legende": im["legende"], "source": source})
        p["images"] = images
    return liste


def main(sortie=SORTIE / "vue_3d.html"):
    cfg, general = (tomllib.loads((d / "config.toml").read_text(encoding="utf-8")) for d in (SORTIE, GENERAL))
    vue = tomllib.loads((SORTIE / "points_3d.toml").read_text(encoding="utf-8"))
    terrain = Terrain(DOSSIER / "garrebourg_MNT.zip", cfg["origine"])
    enclos = [{"pts": fermer([r[2:] for r in e["reperes"]]), "larg": 2} for e in general["enclos"].values()]
    calques = [secteurs(cfg, lire_cadastre(cfg["origine"])), formes(cfg, vue),
               calque("temoin", "Enclos gallo-romains du Schladen", VERT, True, traits=enclos),
               tertres(cfg["origine"]), photos("1950-1965"), photos("1965-1980")]
    ecrire_page(sortie, {"page": vue["page"], "relief": relief(terrain, vue["emprise"]), "calques": calques,
                         "points": points(terrain, general["coupes"] | cfg["coupes"], vue["point"])})


if __name__ == "__main__":
    main()
