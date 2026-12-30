# Le Schlossberg de Garrebourg : où il est, ce que l'on en sait

**En bref**

- Le Schlossberg est un **versant boisé en forme d'éperon**, à environ 800 m à l'ouest-nord-ouest de l'église de Garrebourg (Moselle). Il domine la vallée de la Zorn, face au plan incliné de Saint-Louis-Arzviller.
- Son nom veut dire « mont du château », mais **je n'ai trouvé aucune trace écrite d'un château à cet endroit**. Le relief ne montre ni fossé ni enceinte.
- Une seule source publiée en parle vraiment : un mémoire de 1988, que je n'ai pu lire qu'à travers Wikipédia.
- À ne pas confondre avec **l'autre Schlossberg, celui du château de Lutzelbourg**, à 3 km au nord-est.

## Position GPS

Rectangle avec marge (WGS 84, degrés décimaux) :

| Limite | Valeur |
|---|---|
| Sud | **48.7100** |
| Nord | **48.7210** |
| Ouest | **7.2180** |
| Est | **7.2300** |

- **Taille** : environ 880 m d'ouest en est et 1 220 m du sud au nord.
- **Point « Schlossberg » des cartes** : 48.71382, 7.22345 ([voir sur OpenStreetMap](https://www.openstreetmap.org/node/11387752338)). Altitude : 286 m.
- **En Lambert-93** : le rectangle tient dans E 1010148 à 1011095, N 6853828 à 6855096. Le point est à E 1010591, N 6854273.
- **Fichier à ouvrir dans un SIG** : [rectangle_schlossberg.geojson](schlossberg_sources/rectangle_schlossberg.geojson).

La marge est volontaire. Les cartes donnent un point, jamais un contour : personne n'indique où le Schlossberg commence et finit. Le rectangle couvre tout l'éperon, et déborde sur le fond de vallée et les pentes voisines.

![Position sur quatre cartes](schlossberg_sources/carte_position.jpg)

## Ce que disent les cartes

| Carte | Le nom y est-il ? | Détail |
|---|---|---|
| [OpenStreetMap](schlossberg_sources/carte_openstreetmap.jpg) | Oui, dans les données | Simple « lieu-dit », ajouté le 1er décembre 2023. Le nom ne s'affiche pas sur l'extrait enregistré (zoom 16). |
| [OpenTopoMap](schlossberg_sources/carte_opentopomap.jpg) | Oui | Reprend les données d'OpenStreetMap |
| [Plan IGN](schlossberg_sources/carte_plan_ign.jpg) et [BD TOPO](schlossberg_sources/ign_bdtopo_schlossberg.geojson) | Oui | Classé « versant », et non sommet ou ruine. Nom validé en 1993, position à 30 m près. |
| [Cadastre](schlossberg_sources/cadastre_lieux_dits_garrebourg.geojson) | **Non** | Le point tombe dans le lieu-dit *Wilmensees* (section 16, parcelle 106) |
| [IGN 1:50 000, 1950](schlossberg_sources/carte_ign_1950.jpg) | Non | Forêt, sans nom |
| [État-major, XIXe siècle](schlossberg_sources/carte_etat_major.jpg) | Non | Forêt, sans nom |
| [Cassini, XVIIIe siècle](schlossberg_sources/carte_cassini.jpg) | Non | La crête est dessinée, sans nom ni ruine |

OpenStreetMap et l'IGN placent le nom au même endroit, à moins d'un mètre près. Le point d'OpenStreetMap vient donc sans doute de l'IGN : **les deux cartes ne se confirment pas l'une l'autre**.

## Ce que montre le relief

![Détail de l'éperon](schlossberg_sources/relief_detail_eperon.jpg)

*Axes en mètres : ajouter 1 010 000 (est) et 6 854 000 (nord) pour obtenir le Lambert-93.*

- **Un éperon étroit**, orienté nord-sud, entre la Zorn à l'ouest et le vallon du Lanzenbrunnental et du Dietersthal à l'est. Sa crête passe à près de 70 m au-dessus de la Zorn.
- **Une barre rocheuse sur la crête**, longue d'environ 95 m, qui culmine vers 291 m. Centre : 48.7154, 7.2244. Elle dépasse de 5 à 7 m le terrain à son pied ouest.
- **Un second rocher, plus petit**, 230 m plus au nord : 48.7174, 7.2245.
- **Pas de fossé ni d'enceinte visible.** Au sud des rochers, la crête ne s'abaisse que de 3 m environ, sans coupure nette.

Ces masses irrégulières ressemblent à des rochers naturels de grès. Le relief seul ne permet pas d'exclure une petite construction posée dessus, ni des trous de poutre taillés dans la roche : il faudrait aller voir.

## Mentions trouvées

### Celles qui concernent ce Schlossberg

**Guy Kremer, 1988**, *Les domaines de l'abbaye de Marmoutier et en particulier ceux de la région de Garrebourg*, mémoire de maîtrise, Strasbourg. Cité par Wikipédia :

> « Garrebourg » signifierait donc « fortin de l'observatoire » ce qui pourrait trouver son sens en considérant le lieu-dit *Schlossberg*, monticule qui domine la vallée de la Zorn.

C'est une **hypothèse sur l'origine du nom du village**, pas le récit d'une découverte. Elle est discutée : le *Dictionnaire* de Nègre, cité par le même article, explique *Garrebourg* par un nom d'homme, *Garo*. Les autres pages web trouvées, comme la version anglaise de Wikipédia ou fr-academic, reprennent ce passage.

### Celles qui concernent un autre lieu

| Source | Ce qu'elle dit | Lieu réel |
|---|---|---|
| *Au pays de Lutzelbourg*, revue *Pays d'Alsace*, 1973 | Au XVIe siècle, un « Gemein- oder Schlossberg » dont la forêt va « de la Zorn jusqu'au Kempel » ; terre cultivée au Schlossberg en 1655, seigle et pommes de terre au XIXe siècle | Lutzelbourg, d'après le contexte |
| Visorando, circuit des Éclusiers | Étape « Schlossberg (Lutzelbourg) » vers le château en ruine | Lutzelbourg |

### Celles où il manque

Ces sources décrivent les vestiges de Garrebourg sans citer le Schlossberg :

- F. X. Kraus, *Kunst und Alterthum in Elsass-Lothringen*, notice *Garburg* (publication de 1876-1892) ;
- Reusch, [*Keltische Siedelungen in den Vogesen*](schlossberg_sources/autres_sources/reusch-1911-keltische-siedelungen-in-den-vogesen.pdf), 1911, pages 433 à 435 sur Garrebourg. Sa carte signale les châteaux médiévaux, mais aucun à Garrebourg ;
- M. Toussaint, *Répertoire archéologique de la Moselle*, 1950 ;
- N. Meyer et A. Nüsslein, étude des habitats des Vosges du Nord, 2014 ;
- la page d'histoire du site de la commune ;
- le dictionnaire topographique DicoTopo, qui connaît d'autres Schlossberg en Moselle, mais pas celui-ci.

## Les noms à ne pas confondre

| Nom | Commune | Position | Remarque |
|---|---|---|---|
| **Schlossberg** | **Garrebourg** | **48.7138, 7.2234** | **Sujet de ce rapport** |
| Schlossgarten | Garrebourg | 48.7062, 7.2349 | « Jardin du château », au sud du village, à 1,2 km. Présent au cadastre. |
| Schlossberg | Lutzelbourg | 48.7324, 7.2527 | Butte du château. L'IGN écrit « Scholssberg », par erreur. |
| Schlossberg | Reinhardsmunster | 48.6831, 7.2998 | Sommet de 584 m, châteaux d'Ochsenstein |
| Schlossberg | Niderviller | 48.7081, 7.1032 | À 9 km à l'ouest |

## D'où peut venir le nom ?

Ce sont des hypothèses, aucune n'est prouvée.

1. **Les rochers.** Une barre de grès isolée sur une crête peut faire penser à une ruine. C'est l'explication la plus simple au vu du relief.
2. **Un poste de guet disparu.** Le site s'y prête : un éperon étroit au-dessus de la vallée. C'est l'idée évoquée par Kremer, mais aucun vestige ni texte trouvé ne l'appuie.
3. **Un lien de propriété avec un château.** Le nom désignerait alors une forêt du seigneur, comme à Lutzelbourg. Rien ne le montre pour Garrebourg.

Le [*Schlossgarten*](schlossgarten_position.md), au sud du village, est aussi intéressant : ce second nom « de château » figure au cadastre, contrairement au Schlossberg. Il pourrait évoquer une demeure seigneuriale dans le village plutôt que sur l'éperon.

## Ce qu'il reste à vérifier

- **Le mémoire de Kremer (1988)**, à demander aux bibliothèques universitaires de Strasbourg. C'est la source la plus importante.
- **Les cartes allemandes au 1:25 000** (1871-1918), que je n'ai pas consultées. Elles diraient si le nom existait avant l'IGN.
- **Les feuilles détaillées du cadastre napoléonien**, aux Archives départementales de la Moselle, cote 35 P 245. Le [plan d'ensemble](schlossgarten_sources/cadastre_napoleonien_tableau_assemblage.jpg) des années 1830 classe l'éperon en « forêt royale », sans nommer le Schlossberg.
- **Une visite des deux rochers**, à la recherche d'entailles ou de maçonnerie. Sans creuser ni utiliser de détecteur : cela demande une autorisation.

## Ressources enregistrées

Dossier [schlossberg_sources](schlossberg_sources/), consulté et enregistré le 30 décembre 2026.

| Fichier | Contenu | Origine |
|---|---|---|
| [rectangle_schlossberg.geojson](schlossberg_sources/rectangle_schlossberg.geojson) | Rectangle et point | Ce rapport |
| [osm_node_11387752338.json](schlossberg_sources/osm_node_11387752338.json) | Fiche du lieu et historique | [OpenStreetMap](https://www.openstreetmap.org/node/11387752338), ODbL |
| [osm_homonymes.json](schlossberg_sources/osm_homonymes.json) | Noms en *Schlossb-* et *Schlossg-* des environs | OpenStreetMap, ODbL |
| [ign_bdtopo_schlossberg.geojson](schlossberg_sources/ign_bdtopo_schlossberg.geojson) | Les deux Schlossberg de l'IGN | [Géoplateforme IGN](https://geoservices.ign.fr/bdtopo) |
| [cadastre_lieux_dits_garrebourg.geojson](schlossberg_sources/cadastre_lieux_dits_garrebourg.geojson) | Les 58 zones de lieux-dits de la commune | [Cadastre Etalab](https://cadastre.data.gouv.fr/datasets/cadastre-etalab) |
| `carte_*.jpg`, [relief_detail_eperon.jpg](schlossberg_sources/relief_detail_eperon.jpg) | Extraits de cartes et relief | IGN, BnF, OpenStreetMap, OpenTopoMap (CC-BY-SA) |
| [wikipedia_garrebourg.wiki.txt](schlossberg_sources/wikipedia_garrebourg.wiki.txt) | Article complet avec ses notes | [Wikipédia](https://fr.wikipedia.org/wiki/Garrebourg), CC BY-SA |
| [commune_histoire.txt](schlossberg_sources/commune_histoire.txt) | Page d'histoire du village | [Commune de Garrebourg](https://garrebourg57.fr/fr/rb/2293982/garrebourg-son-histoire-son-blason) |
| [extraits_numistral.txt](schlossberg_sources/extraits_numistral.txt) | Pages de [*Au pays de Lutzelbourg*](https://www.numistral.fr/ark:/12148/bpt6k9756532f) et de [Kraus](https://www.numistral.fr/ark:/12148/bpt6k32161380) | BNU de Strasbourg, domaine public |
| [reusch-1911…pdf](schlossberg_sources/autres_sources/reusch-1911-keltische-siedelungen-in-den-vogesen.pdf) | Article complet de Reusch, pages 417 à 446, avec sa carte | [Gallica / BnF](https://gallica.bnf.fr/ark:/12148/bpt6k33666w) |

Déjà présents dans le projet : [Toussaint 1950](analyse/sources/toussaint-1950-repertoire-archeologique-moselle.pdf) et [Meyer et Nüsslein 2014](analyse/sources/meyer-nusslein-2014-habitats-parcellaires-vosges-du-nord.pdf).

Consultés en ligne sans copie : [DicoTopo](https://dicotopo.cths.fr/) et [Visorando](https://www.visorando.com/en/walk-la-vallee-des-eclusiers-le-sentier-des-r/).
