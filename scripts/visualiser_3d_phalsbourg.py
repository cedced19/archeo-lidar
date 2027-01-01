"""Vue 3D interactive du Bürgerwald, du Gewinnwald et du château de Lutzelbourg, dans une page HTML autonome.

    uv run python scripts/visualiser_3d_phalsbourg.py

À lancer après analyser_phalsbourg.py, dont il reprend les réglages et les résultats.
La page analyse/vue_3d.html s'ouvre dans un navigateur, sans connexion ni serveur.
"""
import csv
import tomllib

from PIL import Image

from analyser_phalsbourg import DOSSIER, SORTIE, SOURCES
from analyser_wasserwald import Terrain
from visualiser_3d import calque, ecrire_page, image, relief
from visualiser_3d_secteurs import BLEU, JAUNE, ROSE, ROUGE, fermer, figure_coupe

CREDITS = {"photo_1950-1965": "Photo aérienne IGN, 1950-1965.",
           "carte_etat_major": "Carte d'état-major, XIXe siècle, IGN.", "carte_cassini": "Carte de Cassini, XVIIIe siècle, BnF et IGN."}


def extrait(nom, cadre):
    """Partie d'une carte ou photo qui couvre toute la zone, à raison de 1 pixel par mètre, nord en haut."""
    img = Image.open(SOURCES / f"{nom}.jpg").convert("RGB")
    e0, n0, e1, n1 = cadre
    if min(e0, n0) < 0 or e1 > img.width or n1 > img.height:
        raise SystemExit(f"Le cadre {cadre} dépasse l'image {nom}.")
    return img.crop((e0, img.height - n1, e1, img.height - n0))


# --- Calques -------------------------------------------------------------------

def secteurs(cfg, emprise):
    traits = []
    for e0, n0, e1, n1 in cfg["secteurs"].values():
        if e0 >= emprise[0] and n0 >= emprise[1] and e1 <= emprise[2] and n1 <= emprise[3]:
            traits.append({"pts": fermer([(e0, n0), (e1, n0), (e1, n1), (e0, n1)]), "larg": 2.5})
    return calque("secteurs", "Secteurs étudiés", BLEU, traits=traits)


def talus(cfg, vue):
    dedans = [q for lieu, t in cfg["talus"].items() if lieu != "Finstingerkopf" for q in t.values()]
    return calque("talus", "Talus, tas et creux lus sur le relief", ROSE, True, traits=[{"pts": q, "larg": 1.8} for q in dedans],
                  ronds=[{"centre": [e, n], "rayon": r} for e, n, r in vue["entourer"]])


def tertres(origine, emprise):
    fichier = SORTIE / "tertres.csv"
    if not fichier.exists():
        raise SystemExit("tertres.csv manque : lancer d'abord scripts/analyser_phalsbourg.py")
    ronds = []
    with open(fichier, encoding="utf-8-sig") as f:
        for l in csv.DictReader(f):
            e, n = round(float(l["E_L93"]) - origine[0], 1), round(float(l["N_L93"]) - origine[1], 1)
            if l["sous_foret"] == "oui" and emprise[0] < e < emprise[2] and emprise[1] < n < emprise[3]:
                ronds.append({"centre": [e, n], "rayon": 4, "larg": 1, "coul": ROUGE if l["groupe"] == "oui" else JAUNE})
    return calque("tertres", "Tertres détectés sous la forêt", ROUGE, ronds=ronds,
                  legende=[("Groupé", ROUGE, "solid"), ("Isolé, peu sûr", JAUNE, "solid")])


def drape(ident, nom, fichier, emprise, qualite=72):
    e0, n0, e1, n1 = emprise
    return calque(ident, nom, "#777", images=[{"image": image(extrait(fichier, emprise), quality=qualite),
                                               "coins": [[e0, n1], [e1, n1], [e0, n0]]}])


# --- Fiches ----------------------------------------------------------------------

def points(terrain, coupes, liste):
    for p in liste:
        images = []
        for im in p.get("images", []):
            if "coupe" in im:
                src, source = figure_coupe(terrain, coupes[im["coupe"]], False), "Mesuré sur le LiDAR."
            else:
                img = extrait(im["fichier"], im["cadre"])
                k = max(1, 900 / max(img.size))        # les petits extraits seraient trop petits à l'écran
                img = img.resize((round(img.width * k), round(img.height * k)), Image.LANCZOS)
                src, source = image(img, quality=80), CREDITS[im["fichier"]]
            images.append({"src": src, "legende": im["legende"], "source": source})
        p["images"] = images
    return liste


def main(sortie=SORTIE / "vue_3d.html"):
    cfg = tomllib.loads((SORTIE / "config.toml").read_text(encoding="utf-8"))
    vue = tomllib.loads((SORTIE / "points_3d.toml").read_text(encoding="utf-8"))
    emprise = vue["emprise"]
    terrain = Terrain(DOSSIER / "phalsbourg_MNT.zip", cfg["origine"])
    calques = [talus(cfg, vue), tertres(cfg["origine"], emprise), secteurs(cfg, emprise),
               drape("photo_1950", "Photo de 1950-1965", "photo_1950-1965", emprise),
               drape("etat_major", "Carte d'état-major (XIXe siècle)", "carte_etat_major", emprise)]
    ecrire_page(sortie, {"page": vue["page"], "relief": relief(terrain, emprise), "calques": calques,
                         "points": points(terrain, cfg["coupes"], vue["point"])})


if __name__ == "__main__":
    main()
