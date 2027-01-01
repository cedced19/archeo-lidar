"""Vue 3D interactive du champ de tir de Phalsbourg, dans une page HTML autonome.

    uv run python scripts/visualiser_3d_champ_de_tir.py

Reprend les réglages et les mesures de analyser_champ_de_tir.py. Écrit analyse/vue_3d.html, qui s'ouvre
dans un navigateur sans connexion ni serveur, et analyse/TRANSCRIPTIONS.md.
"""
import io
import json
import tomllib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

from analyser_champ_de_tir import BLEU, ORANGE, ROSE, SORTIE, SOURCES, VERT, charger, mesurer_pas, point, tracer_coupe
from visualiser_3d import calque, ecrire_page, image, relief

SONS = "https://decouverto.fr/walks/QBvIOBF/sounds/"
PARCOURS = ("https://decouverto.fr/rando/QBvIOBF", "https://decouverto.fr/rando/YWmL5g3")
COURTS = ("Pas 1", "Pas 2", "Pas 3")
GRIS = "#555555"


def lire(nom):
    return tomllib.loads((SORTIE / nom).read_text(encoding="utf-8"))


# --- Calques -------------------------------------------------------------------

def ouvrages(cfg, mesures):
    traits = [{"pts": [point(m, m["debut"]).round(1).tolist(), point(m, m["pied"]).round(1).tolist()], "larg": 1.6} for m in mesures]
    for m in mesures:
        if m["butte"]:
            demi = 26 if m["nom"] == "Grand pas" else 13
            traits.append({"pts": [point(m, m["crete"], t).round(1).tolist() for t in (-demi, demi)], "coul": ORANGE, "larg": 2.2})
    traits.append({"pts": [[523.5, 604], [526.5, 630], [558, 626], [555, 601]], "coul": ORANGE, "larg": 2.2})
    a = cfg["bande"]["axe"]
    traits.append({"pts": [a[:2], a[2:]], "coul": VERT, "larg": 1.3, "tirets": [7, 5]})
    ronds = [{"centre": list(q), "rayon": 7, "coul": VERT, "larg": 1.3} for q in cfg["monticules"].values()]
    return calque("ouvrages", "Ouvrages du champ de tir", BLEU, True, traits=traits, ronds=ronds,
                  legende=[("Pas de tir", BLEU, "solid"), ("Butte d'arrêt", ORANGE, "solid"), ("Bande effacée, monticules", VERT, "dashed")])


def reguliere(distance, tolerance=6):
    """Vrai si la bosse est proche d'un multiple de 50 m."""
    return abs((distance + 25) % 50 - 25) < tolerance


def marques(mesures):
    ronds = [{"centre": point(m, s).round(1).tolist(), "rayon": 2, "larg": 1.2, "coul": ROSE if reguliere(m["pied"] - s) else GRIS}
             for m in mesures if m["nom"] in COURTS for s, _ in m["bosses"]]
    return calque("marques", "Bosses en travers du fond", ROSE, True, ronds=ronds,
                  legende=[("Proche d'un multiple de 50 m", ROSE, "solid"), ("Autre", GRIS, "solid")])


def parcours():
    p = json.loads((SORTIE / "parcours.json").read_text(encoding="utf-8"))
    return [calque(f"parcours{k}", f"Parcours Découverto n° {k}", c, traits=[{"pts": p[k]["trace"], "larg": 2}]) for k, c in (("1", "#d62828"), ("2", "#7a3db8"))]


def fonds(cfg):
    e0, n0, e1, n1 = cfg["cadre_sources"]
    for f, nom in (("photo_1950-1965", "Photo de 1950-1965"), ("photo_1965-1980", "Photo de 1965-1980"),
                   ("carte_ign_1950", "Carte IGN vers 1950"), ("carte_etat_major", "Carte d'état-major, XIXe siècle")):
        img = image(Image.open(SOURCES / f"{f}.jpg").convert("RGB"), quality=80)
        yield calque(f, nom, "#777", images=[{"image": img, "coins": [[e0, n1], [e1, n1], [e0, n0]]}])


# --- Fiches ----------------------------------------------------------------------

def extrait(cfg, nom, cadre):
    img = Image.open(SOURCES / f"{nom}.jpg").convert("RGB")
    e0, n0, e1, n1 = cfg["cadre_sources"]
    kx, ky = img.width / (e1 - e0), img.height / (n1 - n0)
    a, b, c, d = cadre
    return img.crop([round(v) for v in ((a - e0) * kx, (n1 - d) * ky, (c - e0) * kx, (n1 - b) * ky)])


def figure(terrain, mesures, coupe=None, profil=None):
    fig, ax = plt.subplots(figsize=(6.4, 3.2), layout="constrained")
    if coupe:
        tracer_coupe(terrain, ax, coupe, "")
    else:
        m = next(m for m in mesures if m["nom"] == profil)
        ax.plot(m["pied"] - m["s"], m["fond"], color=ROSE, lw=1.8)
        for s, _ in m["bosses"]:
            d = m["pied"] - s
            if reguliere(d):
                ax.annotate(f"{d:.0f} m", (d, m["fond"][int(s / .5)]), xytext=(0, 14), textcoords="offset points", ha="center",
                            fontsize=9, arrowprops={"arrowstyle": "-", "color": "#777777", "lw": .8})
        ax.set(xlim=(m["pied"] - m["debut"] + 15, -25), xlabel="Distance au pied de la butte (m)", ylabel="Altitude (m)")
        ax.spines[["top", "right"]].set_visible(False)
    tampon = io.BytesIO()
    fig.savefig(tampon, dpi=130)
    plt.close(fig)
    return image(Image.open(tampon).convert("RGB"), "PNG", optimize=True)


def points(terrain, cfg, mesures, liste, pistes):
    for p in liste:
        images = []
        for im in p.get("images", []):
            source = im.get("source", "Mesuré sur le LiDAR.")
            if "carte" in im:
                src = image(extrait(cfg, im["carte"], im["cadre"]), quality=84)
            elif "fichier" in im:
                src = image(Image.open(SOURCES / im["fichier"]).convert("RGB"), quality=84)
            elif "decouverto" in im:
                src, source = image(Image.open(SOURCES / "decouverto" / im["decouverto"]).convert("RGB"), quality=82), "Photo Découverto."
            else:
                src = figure(terrain, mesures, cfg["coupes"].get(im.get("coupe")), im.get("profil"))
            images.append({"src": src, "legende": im["legende"], "source": source})
        p["images"] = images
        p["recits"] = [{"titre": f"Transcription : {t['titre']}", "texte": t["texte"], "note": t.get("note"), "url": SONS + t["son"]}
                       for t in (pistes[i] for i in p.get("recits", []))]
    return liste


def ecrire_transcriptions(pistes):
    lignes = ["# Transcription des récits sur le champ de tir", "",
              f"Douze enregistrements accompagnent les deux parcours Découverto ([parcours 1]({PARCOURS[0]}), [parcours 2]({PARCOURS[1]})). "
              "Ce sont les mêmes fichiers dans les deux. Les récits viennent de Théo Schmidt ; les parcours ont été imaginés avec Sylvain Lorich.", "",
              "**Comment ce texte a été obtenu.** Transcription automatique sur un ordinateur local (Whisper, modèle *large-v3-turbo*), comparée à celle "
              "d'un second modèle (*small*). Les noms propres et l'orthographe ont été corrigés d'après les pages des parcours et les cartes. "
              "**Personne n'a encore réécouté l'ensemble.** Les mots entre crochets sont incertains.", "",
              "Trois autres points des parcours n'ont qu'un son vide de moins de 2 secondes : « La grande tranchée de 500 mètres », « Les petites tranchées "
              "de 150 mètres » et « Point d'entraînement pour tir à la mitrailleuse ».", ""]
    for t in pistes.values():
        lignes += [f"## {t['titre']}", "", f"*{t['duree_s']} secondes, [écouter]({SONS}{t['son']})*", ""]
        for p in t["texte"]:
            lignes += [p, ""]
        if "note" in t:
            lignes += [f"> Remarque : {t['note']}", ""]
    (SORTIE / "TRANSCRIPTIONS.md").write_text("\n".join(lignes), encoding="utf-8", newline="\n")


def main(sortie=SORTIE / "vue_3d.html"):
    cfg, vue = lire("config.toml"), lire("points_3d.toml")
    pistes = {t["id"]: t for t in lire("transcriptions.toml")["piste"]}
    utilises = [i for p in vue["point"] for i in p.get("recits", [])]
    if sorted(utilises) != sorted(pistes):
        raise SystemExit(f"Récits oubliés, répétés ou inconnus : {set(pistes) ^ set(utilises) or utilises}")
    terrain = charger(cfg)
    mesures = [mesurer_pas(terrain, n, p) for n, p in cfg["pas"].items()]
    calques = [ouvrages(cfg, mesures), marques(mesures), *parcours(), *fonds(cfg)]
    ecrire_page(sortie, {"page": vue["page"], "relief": relief(terrain, vue["emprise"], vue["maille"]), "calques": calques,
                         "points": points(terrain, cfg, mesures, vue["point"], pistes)})
    ecrire_transcriptions(pistes)


if __name__ == "__main__":
    main()
