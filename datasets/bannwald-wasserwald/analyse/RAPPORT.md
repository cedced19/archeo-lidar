# Wasserwald et Bannwald : les plans archéologiques face au relief LiDAR

Le Wasserwald et le Bannwald (commune de Haegen, Bas-Rhin) sont deux hameaux gallo-romains conservés sous la forêt, près de Saverne. Leurs murs en pierre sèche, effondrés, dessinent encore des voies, des champs et des sanctuaires. Ce rapport superpose les plans publiés par les archéologues au relief mesuré par le LiDAR HD de l'IGN, puis examine ce qui concorde et ce qui ne concorde pas.

**En bref**

- **Les plans et le relief concordent.** Aucun des 300 déplacements au hasard de chaque plan ne tombe aussi bien sur les murs que le calage retenu.
- **Les deux sanctuaires se retrouvent sur le terrain** à 1 ou 2 m près. Au Bannwald, le LiDAR montre en plus une petite construction accolée à l'enclos, absente du plan.
- **Huit formes ou groupes de formes manquent sur les plans consultés**, dont un enclos face au sanctuaire du Wasserwald et deux structures creuses au Bannwald.
- **Le secteur « non relevé » entre les deux hameaux contient des murs.** Ils découpent la crête en grandes parcelles : les champs des deux hameaux se touchaient peut-être.

Les formes nouvelles sont des **indices lus sur le relief, pas des découvertes confirmées**. Aucune n'a été vérifiée sur le terrain, et le relief seul ne donne pas de date.

Une [vue 3D interactive](vue_3d.html) permet de parcourir le relief, d'y draper les plans et d'ouvrir les images de la publication lieu par lieu. Elle s'ouvre dans un navigateur, sans connexion.

![Vue d'ensemble](01_vue_ensemble.png)

*Les deux zones étudiées. Les lettres renvoient aux formes A à H décrites plus bas.*

## Ce que l'on savait

| Sujet | Information publiée | Source |
|---|---|---|
| Durée d'occupation | De 15/10 av. J.-C. à 260/280 apr. J.-C. environ | [1] |
| Organisation | Hameaux de 80 à 100 ha, le long d'une ou deux voies bordées de murs, avec un sanctuaire et des zones de tombes | [1] |
| Voie principale du Wasserwald, le *Viehweg* | Près de 800 m de long, parcelles à peu près perpendiculaires | [2] |
| Sanctuaire du Wasserwald | Enclos de 30 à 33 m de côté, chapelle dans un angle ; seul sanctuaire du secteur entièrement fouillé : trois reliefs, deux autels, une fosse à offrandes, 350 monnaies | [1], [3] |
| Champs du Wasserwald | Enclos centraux de quelques dizaines d'ares ; champs extérieurs de 1 à 2 ha à l'ouest | [3] |
| Fermes | Les plus grandes, L1 et L2, atteignent 600 à 700 m² ; 18 moulins à main trouvés sur le site | [1] |
| Bannwald | Connu surtout par le relevé d'Henri Ehrhardt de 1858, jugé imprécis et incomplet par les auteurs | [1] |
| Perturbations possibles | Verreries médiévales, places de charbonniers, chemins creux | [1] |
| Protection | Wasserwald inscrit aux monuments historiques le 24 septembre 2015 | [4] |

## Méthode

1. **Relief.** Les neuf dalles du dossier sont assemblées en une carte de 3 km × 3 km, avec un point tous les 50 cm.
2. **Plans.** Les murs sont extraits directement des dessins vectoriels du PDF de Meyer et Nüsslein [1], sans les redessiner.
3. **Calage.** Chaque plan est posé sur le relief grâce à des points reconnaissables sur les deux documents : angles, carrefours, extrémités de murs.
4. **Test mur par mur.** Le programme cherche, autour de la position prévue, une petite crête de même forme. Il fait la même recherche à 300 endroits au hasard. Un mur est dit **détecté** si le hasard fait aussi bien dans moins de 5 % des cas, **incertain** entre 5 et 20 %, **non détecté** au-delà.
5. **Lecture à l'œil** du relief pour repérer ce que les plans ne montrent pas. Les formes retenues ont été comparées aux routes, sentiers et limites communales de la BD TOPO.

Le test est sévère. Beaucoup de murs classés « incertains » se voient à l'œil nu, car le programme ignore les angles et les raccords avec les murs voisins. « Non détecté » ne veut donc pas dire « disparu ».

## Ce qui concorde

### Wasserwald

![Plan du Wasserwald sur le relief](02_wasserwald_plan_et_relief.png)

Le plan de François Pétry se pose sur le relief avec un écart moyen de **7 m**. Sur 76 tronçons testés, 21 sont détectés, alors que le hasard en donnerait environ 4.

| Élément du plan | Longueur testée | Détecté | Incertain | Non détecté | À l'œil sur le relief |
|---|---|---|---|---|---|
| Viehweg, deux murs | 1 299 m | 682 m | 527 m | 90 m | Très net : deux crêtes espacées de 5 m, hautes de 25 à 40 cm au-dessus de la chaussée |
| Voie est et sanctuaire | 865 m | 262 m | 507 m | 96 m | Net jusqu'au sanctuaire, confus au nord de la route |
| Mur sud-ouest n° 1 | 348 m | 348 m | 0 | 0 | Le plus net du site |
| Mur sud-ouest n° 2 | 396 m | 99 m | 297 m | 0 | Net au sud, discret au nord |
| Murs de l'angle nord-ouest | 215 m | 193 m | 22 m | 0 | Net |
| Voie ouest | 276 m | 0 | 226 m | 50 m | Visible, basse |
| Parcelles nord-ouest (L1, L2, enclos 1972) | 409 m | 0 | 350 m | 59 m | Visible par morceaux |
| Enclos du bâtiment T | 196 m | 0 | 196 m | 0 | Visible, irrégulier |
| Mur intermédiaire sud-ouest | 176 m | 0 | 131 m | 45 m | À peine perceptible |
| Petits bâtiments | 240 m | 0 | 105 m | 135 m | Rarement lisibles |

### Bannwald

![Plan du Bannwald sur le relief](04_bannwald_plan_et_relief.png)

Le plan, issu du relevé de 1858, tombe à **18 m** près en moyenne, et 30 m au pire. C'est remarquable pour un levé forestier de cette époque, mais trop imprécis pour valider chaque mur : 5 tronçons sur 36 sont détectés, contre 2 attendus par hasard. C'est la disposition générale qui convainc :

- la voie double au sud, avec des murs latéraux de part et d'autre ;
- l'enclos rectangulaire au nord-ouest ;
- le nœud de murs, d'où partent plusieurs branches ;
- la longue terrasse centrale.

### Les deux sanctuaires

![Les deux sanctuaires](03_sanctuaires.png)

*Points jaunes : repères utilisés pour le calage. Traits bleus : plan publié.*

- **Bannwald.** L'enclos ressort comme un parallélogramme d'environ 40 m sur 32 m, longé par la voie. Il correspond au plan publié à **moins de 1 m** en moyenne. La chapelle ne laisse qu'un léger bombement.
- **Wasserwald.** Le mur sud et la voie sont nets, et l'écart est de 1,4 m. L'intérieur est chaotique et la chapelle ne se distingue pas. Les fouilles menées à partir de 1971 expliquent probablement ce désordre.

## Ce qui ne concorde pas

### Écarts des plans

| Écart | Mesure | Explication proposée |
|---|---|---|
| Échelle graphique du plan du Wasserwald (fig. 6) | Le plan est 15 % plus petit que ne l'indique sa barre d'échelle | Erreur de mise en page probable. Avec l'échelle corrigée, le Viehweg retrouve ses « près de 800 m » ; avec la barre imprimée, il dépasserait 900 m. Sur la fig. 34, l'échelle est juste à 2 % près |
| Nord du plan du Wasserwald | Décalé de 13° (fig. 6) et 10° (fig. 34) par rapport au quadrillage Lambert-93 | Le nord géographique n'en explique que 3°. Le reste peut venir d'un nord magnétique ou d'un défaut de report |
| Chemins creux au nord du Wasserwald | L'éventail existe, mais ses branches sont décalées de 20 à 40 m et plus nombreuses | Tracé schématique sur le plan |
| Mur à l'est du nœud, au Bannwald | Le plan le fait descendre vers le sud ; le relief montre un ressaut plein est, 20 à 40 m plus au nord | Imprécision de 1858, ou confusion avec un rebord rocheux |
| Voie nord du Bannwald | Environ 400 m de murs introuvables | La route forestière actuelle suit le même tracé et les a sans doute détruits. Les auteurs signalent ce phénomène près des cols [1] |

### Formes absentes des plans consultés

![Formes non cartographiées](05_formes_non_cartographiees.png)

*En haut, le relief ; en rose, la ligne de coupe. En bas, la hauteur le long de cette ligne, pente générale retirée.*

| | Forme | Mesures | Lecture proposée | Confiance |
|---|---|---|---|---|
| **A** | Enclos face au sanctuaire du Wasserwald, de l'autre côté de la voie | Environ 37 ares ; levée de 30 cm | Parcelle liée à la voie, peut-être une dépendance du sanctuaire | Bonne pour l'enclos, faible pour sa fonction |
| **B** | Longue levée partant de la voie est | Environ 400 m ; 50 cm de haut | Limite de champ ou talus de culture. Les plans n'en dessinent que le tout début | Bonne à l'ouest ; à l'est, un rebord naturel est possible |
| **C** | Tertre rond à cuvette centrale | Environ 14 m de large, 1,7 m de haut, creux de 60 cm | Tas d'épierrement ou tertre funéraire, ouvert en son centre | Forme certaine, nature inconnue |
| **D** | Structure creuse ovale, au Bannwald | Environ 17 × 20 m, 80 cm de haut | Bâtiment effondré ou enclos | Moyenne : le secteur est rocheux |
| **E** | Structure creuse rectangulaire, 50 m au nord de D | Environ 22 × 14 m, 60 cm de haut | Bâtiment effondré, avec une possible cloison | Moyenne à bonne |
| **F** | Annexe accolée au sanctuaire du Bannwald | Environ 13 × 9 m, 75 cm à 1 m de haut | Pièce ou petit enclos entre le sanctuaire et la voie, coupé par la route | Bonne pour la forme ; un effet du talus routier reste possible |
| **G** | Mur nord-sud à l'ouest du Wasserwald | Environ 250 m, 35 cm de haut | Limite de parcelle | Bonne |
| **H** | Talus est-ouest | Environ 270 m, dénivelé proche de 1 m | Terrasse de culture | Moyenne |

### Le secteur « non relevé » entre les deux hameaux

![Secteur du Gross-Limmersberg](07_secteur_non_releve.png)

La synthèse de 2014 laisse le Gross-Limmersberg en blanc. Le relief y montre quatre lignes de murs à peu près perpendiculaires à la crête (G, I, J et L) et deux talus parallèles (H et M). Aucun ne suit une limite communale ni une route actuelle. J'ai écarté une autre ligne, à l'ouest, parce qu'elle longe un sentier.

Un plan publié en 1860 [5] semble déjà dessiner quelques murs dans ce secteur, mais l'image disponible est trop petite pour les comparer un à un. Ces murs sont donc absents de la synthèse récente, pas forcément inconnus.

## Déductions archéologiques

Ces hypothèses sont classées de la plus solide à la plus fragile.

1. **La voie commande le découpage du sol.** Au Wasserwald comme au Bannwald, les murs de parcelles partent de la voie double. La voie a donc été tracée avant les parcelles, ou en même temps. C'est le modèle proposé par François Pétry ; le relief le confirme.
2. **Les champs continuaient à l'ouest du Wasserwald.** H, I et L ferment une parcelle d'environ 2 ha. Cela correspond aux champs extérieurs de 1 à 2 ha décrits de ce côté [3]. Les deux hameaux auraient alors eu des terroirs contigus, sans forêt entre eux au moment de leur extension maximale.
3. **Ce découpage rappelle celui du Saveux**, plus au sud, où des murs perpendiculaires à la crête reviennent tous les 100 à 150 m [1]. Ici, l'espacement est plus large : 150 m entre G et I, puis environ 280 m jusqu'à L.
4. **Le sanctuaire du Wasserwald n'était pas isolé.** L'enclos A lui fait face et s'appuie sur la même voie. Sa surface est celle des enclos centraux du hameau. Il pourrait s'agir d'une ferme voisine, d'un espace de rassemblement ou d'un simple pré : seule une prospection permettrait de trancher.
5. **Le Bannwald était peut-être plus bâti que son plan ne le montre.** Les structures D et E se trouvent dans une zone où il n'indique aucun bâtiment, et leurs dimensions restent compatibles avec les bâtiments connus du secteur. Les auteurs signalent eux-mêmes de nombreux oublis en 1858.
6. **Le faisceau de chemins creux peut être plus récent que le hameau.** Ses branches se recoupent et changent de tracé, signe d'un long usage. Certaines peuvent dater des verreries ou du charbonnage.

## Limites

- **Date.** Un mur romain, médiéval ou moderne peut avoir la même forme.
- **Repères choisis à l'œil.** Les points de calage sont placés sur des murs visibles, ce qui favorise la concordance. Le décalage au hasard du plan entier limite ce biais sans l'annuler.
- **Finesse.** Un mur de moins de 10 à 15 cm de haut, ou une fondation enfouie, échappe au LiDAR.
- **Sources non lues.** Les chroniques de fouille de François Pétry dans *Gallia* (1972, 1974, 1976, 1982, 1984) et l'article de 1860 sont en ligne, mais leur texte complet n'a pas pu être téléchargé automatiquement. Une forme « absente des plans » ici peut y être décrite.

**Avant toute diffusion.** Le Wasserwald est protégé, et des vestiges non répertoriés attirent les fouilles clandestines. Mieux vaut signaler les formes A à M au service régional de l'archéologie (DRAC Grand Est) que publier leur position. Toute fouille et toute recherche au détecteur de métaux exigent une autorisation.

## Reproduire l'analyse

Depuis la racine du projet, en une minute environ :

```
uv run python scripts/analyser_wasserwald.py
```

La vue 3D a son propre script, à lancer ensuite (environ 30 secondes) :

```
uv run python scripts/visualiser_3d.py
```

| Fichier | Contenu |
|---|---|
| `vue_3d.html` | Vue 3D interactive, en un seul fichier |
| `points_3d.toml` | Lieux cliquables de la vue 3D : position, texte, images extraites du PDF |
| `config.toml` | Points de calage, noms des murs, tracés et coupes des formes A à M |
| `murs_wasserwald.csv`, `murs_bannwald.csv` | Résultat du test pour chaque tronçon |
| `calages.csv` | Échelle, rotation et écarts de chaque calage |
| `profils.csv` | Hauteurs mesurées et longueurs tracées |
| `06_profils_voies.png` | Coupes des deux voies |
| `sources/` | PDF utilisés |

Les positions E et N sont en mètres depuis le point Lambert-93 (1 014 000 ; 6 854 000).

## Sources

PDF enregistrés dans [`sources/`](sources/) :

- **[1]** N. Meyer et A. Nüsslein, « Une partie de la campagne gallo-romaine du Haut-Empire des cités des Médiomatriques et des Triboques préservée par la forêt », dans *Les parcellaires conservés sous forêt*, Paris, 2014. [PDF](sources/meyer-nusslein-2014-habitats-parcellaires-vosges-du-nord.pdf), [notice HAL](https://hal.science/hal-01007619v1). Les plans utilisés sont les fig. 6 (d'après Pétry 1977 et 1994, relevé Ensai et E. Kern), 32 et 34.
- IGN, *Atelier LiDAR*, 2025, pour la précision des données. [PDF](sources/ign-atelier-lidar-2025.pdf).

Pages web :

- **[2]** [Site du Wasserwald](https://fr.wikipedia.org/wiki/Site_du_Wasserwald), Wikipédia.
- **[3]** [Vestiges archéologiques des forêts entre Saverne et Dabo](https://histoiresdeforets.com/vosges/vestiges-archeologiques-des-forets-entre-saverne-et-dabo/), Histoires de forêts, d'après les travaux de F. Pétry. Le plan de 1860 y est reproduit.
- **[4]** [Vestiges gallo-romains du Wasserwald](https://monumentum.fr/monument-historique/pa67000098/haegen-vestiges-gallo-romains-du-wasserwald), Monumentum, notice PA67000098.
- [Sanctuaires de Germanie supérieure](https://www1.leiza.de/transformation/deutschland/temples/heiligtuemerobergermanienengl.htm), LEIZA : classe le Wasserwald parmi les petits temples à une seule pièce, sans galerie.
- BD TOPO de l'IGN : routes, sentiers, limites communales et ruines.

Repérés, mais non lus en entier :

- **[5]** A. Goldenberg, « Castrum gallo-romain du Gross-Limmersberg », *Bulletin de la Société pour la conservation des monuments historiques d'Alsace*, 3, 1860, p. 127-137. [Bibliothèque de Heidelberg](https://digi.ub.uni-heidelberg.de/diglit/bmha1860/0333).
- F. Pétry, « Circonscription d'Alsace », *Gallia* : [1972](https://www.persee.fr/doc/galia_0016-4119_1972_num_30_2_2616), [1974](https://www.persee.fr/doc/galia_0016-4119_1974_num_32_2_2674), [1976](https://www.persee.fr/doc/galia_0016-4119_1976_num_34_2_1633), [1982](https://www.persee.fr/doc/galia_0016-4119_1982_num_40_2_1873), [1984](https://www.persee.fr/doc/galia_0016-4119_1984_num_42_2_1924).
