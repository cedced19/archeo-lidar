"""Vue 3D interactive du Wasserwald et du Bannwald, dans une page HTML autonome.

    uv run python scripts/visualiser_3d.py

À lancer après analyser_wasserwald.py, dont il reprend les réglages et les résultats.
La page analyse/vue_3d.html s'ouvre dans un navigateur, sans connexion ni serveur.
La page modele_3d.html est commune avec visualiser_3d_secteurs.py : titres, vues et calques viennent des données.
"""
import base64
import csv
import io
import json
import tomllib
from pathlib import Path

import numpy as np
import pymupdf
from PIL import Image

from analyser_wasserwald import DOSSIER, SORTIE, Terrain, caler, lire_plan, troncons

ICI = Path(__file__).resolve().parent
PAS = 2                 # maille du relief 3D (m) ; les images drapées gardent 0,5 m
MICRO = 2.0             # micro-relief transmis à la page : borné à ± 2 m
SOURCE = "Meyer et Nüsslein 2014, page {} du PDF."
MURS = {"détecté": ("#1f6fd6", "solid", []), "incertain": ("#ffd23f", "dashed", [8, 3]),
        "non détecté": ("#e0218a", "dotted", [3, 3]), "sous la route": ("#111111", "dotted", [3, 3])}


def b64(octets):
    return base64.b64encode(octets).decode("ascii")


def image(img, genre="JPEG", **options):
    tampon = io.BytesIO()
    img.save(tampon, genre, **options)
    return f"data:image/{genre.lower()};base64,{b64(tampon.getvalue())}"


def octets(a, bas, haut):
    return Image.fromarray(np.round(np.clip((a - bas) / (haut - bas), 0, 1) * 255).astype("uint8"))


def decouper(terrain, grille, emprise):
    e0, n0, e1, n1 = emprise
    l, c = round((terrain.n1 - n1) / terrain.pas), round((e0 - terrain.e0) / terrain.pas)
    return grille[l:l + round((n1 - n0) / terrain.pas), c:c + round((e1 - e0) / terrain.pas)]


def reduire(a, k):
    h, w = a.shape[0] // k, a.shape[1] // k
    return a[:h * k, :w * k].reshape(h, k, w, k).mean((1, 3))


def relief(terrain, emprise, pas=PAS):
    k = round(pas / terrain.pas)
    z = decouper(terrain, terrain.z, emprise)
    if np.isnan(z).any():
        raise SystemExit("L'emprise de points_3d.toml dépasse les dalles disponibles.")
    micro = decouper(terrain, terrain.micro, emprise)
    ombre = decouper(terrain, terrain.ombre, emprise)
    bas, haut = np.percentile(ombre, (.5, 99.5))
    zr, mr = reduire(z, k), reduire(micro, k)
    zmin = float(np.floor(zr.min()))
    return {
        "lignes": zr.shape[0], "colonnes": zr.shape[1], "pas": pas, "emprise": emprise, "zmin": zmin,
        "zmax": float(zr.max()), "micro_max": MICRO,
        "z": b64(np.round((zr - zmin) * 100).astype("<u2").tobytes()),
        "m": b64(np.round(np.clip(mr / MICRO, -1, 1) * 127).astype("int8").tobytes()),
        "ombre": image(octets(ombre, bas, haut), quality=82),
        "micro": image(octets(micro, -1, 1), quality=85),
    }


def calque(ident, nom, coul, actif=False, images=(), traits=(), ronds=(), legende=()):
    """Un calque de la page : images drapées, traits et ronds en mètres locaux, sous-légende."""
    return {"id": ident, "nom": nom, "coul": coul, "actif": actif, "images": list(images), "traits": list(traits),
            "ronds": list(ronds), "legende": [dict(zip(("nom", "coul", "style"), l)) for l in legende]}


def figure_transparente(doc, page, cadre, dpi, efface=None):
    """Extrait d'une page en encre sur fond transparent, pour le draper sur le relief."""
    p = doc[page - 1].get_pixmap(clip=pymupdf.Rect(cadre), dpi=dpi)
    a = np.frombuffer(p.samples, "uint8").reshape(p.height, p.width, p.n)[..., :3].astype(float)
    alpha = 255 - a.min(-1)
    if efface:             # légende et échelle du plan, sans objet sur le terrain
        x0, y0, x1, y1 = (round((v - cadre[i % 2]) * dpi / 72) for i, v in enumerate(efface))
        alpha[max(0, y0):y1, max(0, x0):x1] = 0
    encre = np.where(alpha[..., None] > 0, (a - (255 - alpha[..., None])) * 255 / np.maximum(alpha[..., None], 1), 0)
    img = Image.fromarray(np.dstack([encre, alpha]).clip(0, 255).astype("uint8"), "RGBA")
    return image(img, "PNG", optimize=True)


def draper(doc, reperes, modele, page, cadre, dpi, efface=None):
    """Image du plan et position au sol de trois de ses coins (haut gauche, haut droit, bas gauche)."""
    vers, _ = caler(reperes, modele)
    x0, y0, x1, y1 = cadre
    return {"image": figure_transparente(doc, page, cadre, dpi, efface),
            "coins": vers(np.array([[x0, y0], [x1, y0], [x0, y1]])).round(2).tolist()}


def plans(doc, cfg):
    images = {"wasserwald": [], "bannwald": [], "sanctuaires": []}
    traces = []
    for nom, plan in cfg["plans"].items():
        images[nom].append(
            draper(doc, plan["reperes"], plan["modele"], plan["page"], plan["cadre"], 300, plan.get("legende")))
        vers, _ = caler(plan["reperes"], plan["modele"])
        fichier = SORTIE / f"murs_{nom}.csv"
        if not fichier.exists():
            raise SystemExit(f"{fichier.name} manque : lancer d'abord scripts/analyser_wasserwald.py")
        with open(fichier, encoding="utf-8-sig") as f:
            classes = {(int(l["num"]), int(l["troncon"])): l["classe"] for l in csv.DictReader(f)}
        for o in lire_plan(doc, plan["page"], plan["cadre"]):
            if o["nature"] != "mur":
                continue
            for j, t in enumerate(troncons(vers(o["pts"]))):
                if classe := classes.get((o["num"], j + 1)):
                    coul, _, tirets = MURS[classe]
                    traces.append({"pts": t.round(1).tolist(), "coul": coul, "larg": 1.2, "tirets": tirets})
    for s in cfg["sanctuaires"].values():
        images["sanctuaires"].append(draper(doc, s["reperes"], "similitude", 30, s["cadre"], 400))
    return images, traces


def formes_lidar(cfg):
    traits = [{"pts": t} for f in cfg["nouveau"] if f["id"] in "AB" for t in f["trait"]]
    traits += [{"pts": p} for _, p in cfg["secteur"]["murs"] + cfg["secteur"]["talus"]]
    ronds = [{"centre": [float(np.mean(f["coupe"][::2])), float(np.mean(f["coupe"][1::2]))],
              "rayon": 13} for f in cfg["nouveau"] if f["id"] in "CDEF"]
    return {"traits": traits, "ronds": ronds}


def points(doc, liste):
    for p in liste:
        for im in p.setdefault("images", []):
            pix = doc[im["page"] - 1].get_pixmap(clip=pymupdf.Rect(im.pop("cadre")), dpi=220)
            im["src"] = image(Image.frombytes("RGB", (pix.width, pix.height), pix.samples), quality=84)
            im["source"] = SOURCE.format(im.pop("page"))
    return liste


def ecrire_page(sortie, donnees):
    page = (ICI / "modele_3d.html").read_text(encoding="utf-8")
    page = page.replace("/*TITRE*/", donnees["page"]["titre"])
    page = page.replace("/*THREE*/", (ICI / "vendor" / "three.bundle.min.js").read_text(encoding="utf-8"))
    page = page.replace('"DONNEES"', json.dumps(donnees, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"))
    sortie.write_text(page, encoding="utf-8", newline="\n")
    print(f"{sortie} : {sortie.stat().st_size / 1e6:.0f} Mo")


def main(sortie=SORTIE / "vue_3d.html"):
    cfg = tomllib.loads((SORTIE / "config.toml").read_text(encoding="utf-8"))
    vue = tomllib.loads((SORTIE / "points_3d.toml").read_text(encoding="utf-8"))
    doc = pymupdf.open(SORTIE / cfg["pdf"])
    terrain = Terrain(DOSSIER / "bannwald-wasserwald.zip", cfg["origine"])
    images, murs = plans(doc, cfg)
    calques = [
        calque("murs", "Murs du plan, selon le test", "#1f6fd6", True, traits=murs,
               legende=[("Mur " + n, c, s) for n, (c, s, _) in MURS.items()]),
        calque("lidar", "Formes absentes des plans", "#ff7a1a", True, **formes_lidar(cfg)),
        calque("plan_wasserwald", "Plan du Wasserwald (fig. 6)", "#111", images=images["wasserwald"]),
        calque("plan_bannwald", "Plan de 1858, Bannwald (fig. 32)", "#111", images=images["bannwald"]),
        calque("plan_sanctuaires", "Plans des sanctuaires (fig. 34)", "#111", images=images["sanctuaires"])]
    ecrire_page(sortie, {"page": vue["page"], "relief": relief(terrain, vue["emprise"]), "calques": calques,
                         "points": points(doc, vue["point"])})


if __name__ == "__main__":
    main()
