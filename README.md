# Le relief de la vallée de la Zorn vu par le LiDAR HD

Huit dalles de 1 km × 1 km du [MNT LiDAR HD de l'IGN](https://cartes.gouv.fr/telechargement/IGNF_MNT-LIDAR-HD), autour de Lutzelbourg, dans les Vosges du Nord (Moselle et Bas-Rhin). Un MNT (modèle numérique de terrain) décrit le sol nu : les arbres et les bâtiments ont été retirés, ce qui fait apparaître les chemins, les talus et les falaises cachés par la forêt.

![Position des dalles](visualisations/assemblage.png)

| Dalle | Sujet principal | Altitudes | Pente médiane |
|---|---|---|---|
| [1010-6854](#1010-6854) | Éperon de Garrebourg, terrasses agricoles | 224 à 420 m | 16° |
| [1010-6855](#1010-6855) | Plan incliné de Saint-Louis-Arzviller | 206 à 357 m | 14° |
| [1011-6856](#1011-6856) | Tunnels ferroviaires de Hofmühl | 214 à 384 m | 15° |
| [1013-6858](#1013-6858) | Versant du Buergerwald, canal | 206 à 391 m | 11° |
| [1014-6855](#1014-6855) | Plateau du Grosslimersberg | 299 à 468 m | 11° |
| [1014-6858](#1014-6858) | Promontoire de Bellevue, Brunnenthal | 205 à 390 m | 20° |
| [1015-6855](#1015-6855) | Site gallo-romain du Wasserwald | 273 à 459 m | 14° |
| [1016-6855](#1016-6855) | Éperon du Rocher Lorenzo | 210 à 457 m | 23° |

## Reproduire les images

Il faut [uv](https://docs.astral.sh/uv/) et l'archive `export.zip` à la racine du projet. Depuis ce dossier :

```
uv run python scripts/visualiser_dalles.py
```

`uv` installe Python 3.13 et les versions exactes des bibliothèques (fichier `uv.lock`), puis le script recrée tout le dossier `visualisations/`. Le calcul prend environ 30 secondes et ne demande aucun accès réseau une fois les bibliothèques installées. Deux exécutions sur la même machine donnent des fichiers identiques à l'octet près.

**Pour d'autres dalles**, il suffit d'indiquer une autre archive, ou un dossier de fichiers `.tif` :

```
uv run python scripts/visualiser_dalles.py --source autre_export.zip --sortie autres_visualisations
```

Une dalle absente de `annotations.toml` est tout de même traitée, sans nom de lieu, avec un zoom sur la zone au relief le plus marqué.

| Fichier | Rôle |
|---|---|
| `export.zip` | Données d'origine, jamais modifiées et lues sans décompression |
| `scripts/visualiser_dalles.py` | Tout le traitement |
| `annotations.toml` | Titres, noms de lieux, zooms et points de mesure |
| `visualisations/*.png` | Une planche par dalle, plus la carte de situation |
| `visualisations/statistiques.csv` | Altitudes, pentes, rugosité et métadonnées de chaque dalle |
| `visualisations/mesures.csv` | Dénivelés cités dans ce document |

## Démarche

### Les données

Chaque dalle est une grille de 2000 × 2000 altitudes, une tous les 50 cm, en projection Lambert-93 (EPSG:2154) et dans le système d'altitude IGN69. Les huit dalles viennent d'une même campagne aérienne, les 26 et 27 février 2022, donc hors période de feuillaison. Aucun pixel ne manque.

L'IGN calcule ce MNT à partir des points classés « sol » et « eau » et de « points virtuels » ([documentation du produit](https://ecologie.data.gouv.fr/datasets/mnt-lidar-hd)).

Le nom d'une dalle donne son coin **nord-ouest** en kilomètres : 1010-6854 couvre X de 1010 à 1011 et Y de 6853 à 6854. Les fichiers TIF n'indiquent pas eux-mêmes leur projection. Il faut donc la préciser à la main si on les ouvre dans un SIG.

### Lire une planche

- **Carte principale.** La couleur donne l'altitude, du clair (bas) au foncé (haut), avec la même échelle pour toutes les dalles. L'ombrage combine quatre directions de lumière (nord-ouest dominante, puis ouest, nord et nord-est), pour qu'un talus reste visible quelle que soit son orientation. Les courbes de niveau sont espacées de 10 m.
- **Micro-relief.** C'est l'écart entre le terrain et une version lissée de ce terrain (filtre gaussien, σ = 6 m). La forme générale du versant disparaît. Il reste les bosses en rouge et les creux en bleu, à l'échelle du mètre. Un trait fin est souvent un chemin, un fossé ou un muret.
- **Zoom.** Un secteur choisi, en ombrage renforcé par le micro-relief.

### D'où viennent les interprétations

Les planches distinguent deux types de repères :

- **Point plein** : nom ou objet présent dans la BD TOPO ou le Plan IGN, consultés en décembre 2026.
- **Point évidé, en italique** : forme lue dans le relief. C'est une interprétation, qui n'a pas été vérifiée sur le terrain.

### Quelle finesse de détail ?

**Dans ces images, à une date donnée.** Une forme doit être assez large et assez haute pour se distinguer du bruit :

| | Terrain plat | Versant de 20 à 35° |
|---|---|---|
| Largeur minimale | 1 à 2 m | 1 à 2 m |
| Irrégularité normale du sol dans le MNT (écart-type) | 3 à 5 cm | 8 à 11 cm |
| Hauteur à partir de laquelle une forme ressort nettement | environ 10 à 15 cm | environ 25 à 30 cm |

La largeur vient du pas de la grille : il faut au moins deux à quatre pixels de 50 cm pour dessiner un objet. L'irrégularité est mesurée sur ces huit dalles, par carrés de 5 m (colonnes `rugosite_*` de `statistiques.csv`). La hauteur est fixée à environ trois fois cette valeur. Une forme longue et régulière, comme un muret ou un chemin, se repère un peu en dessous de ces seuils. Sous une végétation dense, peu d'impulsions atteignent le sol et le détail se dégrade.

**Entre deux dates.** Ces dalles ne montrent aucun changement dans le temps, puisqu'elles proviennent d'un seul relevé, celui de février 2022. Il faudrait un second relevé à comparer. L'IGN annonce pour le LiDAR HD une [précision absolue de 10 cm en altitude et 50 cm en position](https://www.openig.org/sites/default/files/2025-12/IGN-ATELIER%20LIDAR-2025.pdf). En comparant deux relevés de cette qualité, on obtient les ordres de grandeur suivants :

| Situation | Changement d'altitude détectable |
|---|---|
| Terrain plat | environ 30 cm |
| Versant de 30° | environ 85 cm |

Le seuil monte sur un versant parce qu'un décalage horizontal de 50 cm y crée à lui seul 29 cm d'écart d'altitude. Recaler les deux relevés sur des zones stables, comme des routes, abaisse nettement ces seuils. Un glissement de terrain, une carrière ou un nouveau chemin seraient donc visibles. Une érosion de quelques centimètres par an ne le serait qu'après plusieurs années.

*Calcul : seuil à 95 % = 1,96 × √2 × σ, où σ combine l'erreur d'altitude (10 cm) et l'erreur de position multipliée par la pente (50 cm × tan 30°). Les valeurs de l'IGN sont prises comme des écarts-types et portent sur le nuage de points. La documentation du MNT ne donne pas de précision propre.*

### Limites

- **L'eau n'est pas mesurée finement.** Dans un même bief du canal, les altitudes varient d'environ 1 m et la surface montre des stries ou des triangles. Ce sont des traces d'interpolation. Les niveaux d'eau sont donc approximatifs.
- **Les bâtiments sont retirés, pas leur empreinte.** Leur emplacement apparaît comme une plateforme ou une facette lisse.
- **Un relief ne donne pas d'âge.** Un talus antique et un talus récent peuvent se ressembler.

## Les dalles

### 1010-6854

**Éperon de Garrebourg : terrasses et rebord rocheux**

![Dalle 1010-6854](visualisations/1010_6854.png)

Un éperon arrondi domine de près de 200 m la vallée de la Zorn, à l'ouest, et un vallon au sud-est.

- **Terrasses.** Le nord-est est couvert de dizaines de banquettes étroites qui suivent les courbes de niveau, séparées par de petits talus. Ce dessin est typique d'anciennes parcelles cultivées en pente. Les maisons actuelles y sont posées, sur des plateformes bien visibles dans le zoom.
- **Rebord rocheux.** Une barre de rochers ceinture l'éperon à l'ouest et au sud. À son point le plus abrupt, le terrain chute de 18 m sur 8,5 m de distance. La route forestière du Kreuzkopf passe juste au-dessus.
- **À vérifier.** Près de Holzacker, des levées de terre dessinent des formes anguleuses. Leur origine n'est pas déterminée.

### 1010-6855

**Plan incliné de Saint-Louis-Arzviller**

![Dalle 1010-6855](visualisations/1010_6855.png)

La dalle montre l'ascenseur à bateaux du canal de la Marne au Rhin, mis en service en 1969 pour remplacer dix-sept écluses.

- **La rampe.** C'est le rectangle rainuré du zoom, incliné vers l'est. Le MNT donne une pente de 41 %, exactement celle qui découle des [dimensions publiées](https://en.wikipedia.org/wiki/Saint-Louis-Arzviller_inclined_plane) (44,55 m de haut pour 108,6 m à l'horizontale).
- **Les deux niveaux du canal.** L'écart mesuré entre bief amont et bief aval est de 43,6 m, contre 44,55 m annoncés. La différence d'environ 1 m correspond à l'imprécision des surfaces d'eau.
- **Le point le plus bas.** Il n'est pas dans la rivière mais au pied de la rampe, dans une fosse qui descend environ 17 m sous le canal aval.
- **Autour.** Au nord, la voie ferrée longe la vallée. À l'est, le vallon du Dietersthal entaille le versant boisé, avec un petit plan d'eau. Au sud commencent les terrasses de la dalle 1010-6854.

### 1011-6856

**Tunnels de Hofmühl et butte du Langenbust**

![Dalle 1011-6856](visualisations/1011_6856.png)

La vallée contourne une butte de 384 m, le Langenbust. Le canal, la Zorn et la route suivent le méandre, tandis que la voie ferrée coupe tout droit.

- **Les tunnels.** Deux tranchées profondes s'arrêtent net dans le versant, à l'ouest et à l'est : ce sont les entrées des deux tunnels parallèles de [Hofmühl](https://www.tunnels-ferroviaires.org/fiches/tu57/57244.1.pdf), sur la ligne Paris-Strasbourg. Le plus long mesure 328 m. Le MNT ne décrit que la surface, donc rien n'apparaît entre les deux.
- **La barre rocheuse.** Au-dessus, une ligne de rochers découpés en créneaux suit le versant. C'est la chute la plus forte mesurée sur les huit dalles : 23 m sur 8,5 m de distance.
- **Le sommet.** Il est semé de petites bosses et entouré de replats concentriques. Les replats peuvent venir de l'alternance de bancs de grès durs et tendres. L'origine des bosses reste à vérifier.

### 1013-6858

**Versant du Buergerwald et vallée de la Zorn**

![Dalle 1013-6858](visualisations/1013_6858.png)

Cette dalle offre la coupe la plus simple : un plateau peu incliné au nord, un versant raide, puis un fond de vallée plat vers 207 m.

- **Le fond de vallée.** Le canal, large et régulier, longe le pied du versant. La Zorn serpente plus au sud dans une plaine presque plate, où le zoom laisse deviner un ancien tracé en méandre.
- **Le versant.** Des chemins forestiers le traversent à flanc de pente. Des ravins droits descendent vers le hameau de Malslach, dont les parcelles en gradins sont nettes dans le zoom.
- **Le plateau.** Au nord-est, de fines paires de sillons parallèles évoquent les passages d'engins forestiers, appelés cloisonnements. Au nord-ouest, on reconnaît les champs et les plateformes de maisons d'un quartier habité.

### 1014-6855

**Plateau du Grosslimersberg**

![Dalle 1014-6855](visualisations/1014_6855.png)

C'est la dalle la plus haute (429 m en moyenne) et l'une des plus douces. L'intérêt est dans les détails, invisibles sur une carte classique.

- **Talus rectilignes.** Au sud-est, plusieurs levées droites se croisent presque à angle droit sous la forêt, comme d'anciennes limites de parcelles. L'étude de [Meyer et Nüsslein (2014)](https://hal.science/hal-01007619v1) décrit des parcellaires antiques conservés sous forêt dans ce secteur, mais ne suffit pas à dater ces talus-ci.
- **Champ de bosses.** Au centre, des dizaines de monticules de quelques mètres peuvent être des tas d'épierrement, fréquents dans le secteur selon la même étude, ou des amas rocheux naturels.
- **Vallons.** Un vallon encaissé entaille le plateau au nord-est, un autre au sud-ouest.

### 1014-6858

**Promontoire de Bellevue et vallon du Brunnenthal**

![Dalle 1014-6858](visualisations/1014_6858.png)

Un long promontoire s'avance entre la vallée de la Zorn, au sud-ouest, et le vallon du Brunnenthal, à l'est.

- **Le promontoire.** Le zoom montre deux gradins : un petit plateau sommital bordé d'un ressaut, puis une corniche rocheuse plus basse, où se trouve le rocher de Bellevue. Une route forestière contourne la pointe entre les deux.
- **Le Brunnenthal.** Le ruisseau coule dans une entaille étroite, encadrée par deux chemins.
- **Le versant est.** Une ligne de rochers le parcourt et passe par le Pilsfels. La chute y atteint 19 m sur 8,5 m de distance.
- **L'écluse n° 23.** Dans l'angle sud-ouest, son sas apparaît comme un étroit couloir dans l'axe du canal.

### 1015-6855

**Site gallo-romain du Wasserwald**

![Dalle 1015-6855](visualisations/1015_6855.png)

Cette dalle contient un hameau gallo-romain, [inscrit aux monuments historiques](https://monumentum.fr/monument-historique/pa67000098/haegen-vestiges-gallo-romains-du-wasserwald) en 2015 : bâtiments, enclos, nécropoles et sanctuaire. Les sites de ce type dans le secteur ont été occupés d'environ 15 av. J.-C. à 280 apr. J.-C. ([Meyer et Nüsslein, 2014](https://hal.science/hal-01007619v1)).

- **La voie bordée de murs.** Deux lignes parallèles, distantes de quelques mètres, traversent le zoom d'ouest en est. C'est l'axe du hameau, un chemin entre deux murets appelé localement *Viehweg*.
- **Les enclos.** D'autres lignes, plus fines, partent de cet axe vers le nord et le sud et dessinent des parcelles. Leur disposition correspond au plan des fouilles reproduit dans la même étude (fig. 6).
- **Les chemins creux.** Au nord, un faisceau de sillons ramifiés descend le versant. Le plan des fouilles signale aussi des chemins creux à cet endroit.
- **Les falaises.** Au sud et à l'est, une barre rocheuse limite le plateau, avec une chute de 19,5 m sur 8,5 m de distance.

Ces vestiges ne dépassent souvent que de quelques décimètres : on les voit bien dans le micro-relief, à peine sur la carte principale. Le site est protégé, et toute fouille ou détection de métaux y est soumise à autorisation.

### 1016-6855

**Éperon du Rocher Lorenzo et vallée du Baerenbach**

![Dalle 1016-6855](visualisations/1016_6855.png)

C'est la dalle la plus contrastée : 247 m de dénivelé et une pente supérieure à 30° sur un cinquième de la surface. Le plateau du Wasserwald se termine ici en éperon au-dessus du Baerenbach.

- **La pointe rocheuse.** Le zoom montre deux falaises qui se rejoignent en angle aigu. La face nord, découpée en créneaux, tombe de 17 m sur 6 m de distance. Des blocs éboulés parsèment la pente à son pied.
- **Le Rocher Lorenzo.** Ce site d'escalade, au nord-ouest, est entouré de gros blocs anguleux détachés du plateau.
- **Les chemins.** De longues routes forestières montent en écharpe dans le versant.
- **La vallée.** Le Baerenbach suit le bas du versant sud puis tourne vers le nord. Un bassin rectangulaire et une station de pompage occupent le fond.

## Pour aller plus loin : Wasserwald et Bannwald

Une analyse séparée compare les plans archéologiques publiés de ces deux hameaux gallo-romains au relief LiDAR :

- [le rapport](datasets/bannwald-wasserwald/analyse/RAPPORT.md), produit avec `scripts/analyser_wasserwald.py` ;
- [la vue 3D interactive](https://cedric-jung.eu/archeo-lidar/wasserwald/) ([fichier](datasets/bannwald-wasserwald/analyse/vue_3d.html)), produite avec `scripts/visualiser_3d.py`.

## Pour aller plus loin : Garrebourg

[Le rapport sur Garrebourg](datasets/garrebourg/analyse/RAPPORT.md) étudie les vestiges autour du village, hors zones urbanisées d'après OpenStreetMap. Il est produit avec `scripts/analyser_garrebourg.py`.

Quatre secteurs peu étudiés (Schlossgarten, Schlossberg, Langenbust, Holtzacker) ont [leur propre rapport](datasets/garrebourg/analyse_non_zones_recherchees/analyse_lidar/RAPPORT.md) et [une vue 3D interactive](https://cedric-jung.eu/archeo-lidar/garrebourg/) ([fichier](datasets/garrebourg/analyse_non_zones_recherchees/analyse_lidar/vue_3d.html)), produite avec `scripts/visualiser_3d_secteurs.py`.

## Pour aller plus loin : Phalsbourg, Les Trois-Maisons

Neuf dalles, dont deux déjà décrites plus haut, couvrent les forêts entre Phalsbourg et Lutzelbourg : le Bürgerwald, le Gewinnwald et le Finstingerkopf.

- [Le rapport](datasets/phalsbourg-trois-maisons/analyse/RAPPORT.md) décrit les terrasses, talus et tas visibles sous la forêt, et les études qui en parlent. Il est produit avec `scripts/analyser_phalsbourg.py`.
- [La vue 3D interactive](https://cedric-jung.eu/archeo-lidar/phalsbourg/) ([fichier](datasets/phalsbourg-trois-maisons/analyse/vue_3d.html)) est produite avec `scripts/visualiser_3d_phalsbourg.py`.

## Pour aller plus loin : le champ de tir de Phalsbourg

Entre Vilsberg et Pfalzweyer, la forêt cache un champ de tir militaire allemand, daté de 1889 par la mémoire locale.

- [Le rapport](datasets/phalsbourg-champ-de-tir/analyse/RAPPORT.md) compare le relief, les récits de Théo Schmidt et les documents anciens. Il est produit avec `scripts/analyser_champ_de_tir.py`.
- [La vue 3D interactive](https://cedric-jung.eu/archeo-lidar/champ-de-tir/) ([fichier](datasets/phalsbourg-champ-de-tir/analyse/vue_3d.html)) est produite avec `scripts/visualiser_3d_champ_de_tir.py`.
- [Les transcriptions](datasets/phalsbourg-champ-de-tir/analyse/TRANSCRIPTIONS.md) donnent le texte des douze enregistrements de Découverto.

## Pourquoi tant de barres rocheuses ?

On retrouve une corniche presque continue sur la plupart des dalles. Le sous-sol régional est fait de grès du Trias, surmontés par endroits d'un conglomérat plus résistant à l'érosion. Les bancs durs forment des corniches, les niveaux tendres des pentes, et les blocs détachés s'accumulent au pied. Cette explication vaut pour les Vosges gréseuses en général : la couche exacte de chaque barre n'a pas été vérifiée sur une carte géologique.

## Sources

- Données : IGN, [MNT LiDAR HD : documentation et accès](https://ecologie.data.gouv.fr/datasets/mnt-lidar-hd), Licence Ouverte 2.0. Noms et objets : IGN, BD TOPO et Plan IGN.
- Précision du LiDAR HD : IGN, [atelier LiDAR 2025](https://www.openig.org/sites/default/files/2025-12/IGN-ATELIER%20LIDAR-2025.pdf) (PDF).
- Plan incliné : [Wikipédia (en anglais)](https://en.wikipedia.org/wiki/Saint-Louis-Arzviller_inclined_plane).
- Tunnels : [Inventaire des tunnels ferroviaires de France, fiche 57244.1](https://www.tunnels-ferroviaires.org/fiches/tu57/57244.1.pdf).
- Wasserwald : N. Meyer et A. Nüsslein, [*Une partie de la campagne gallo-romaine du Haut-Empire […] préservée par la forêt*](https://hal.science/hal-01007619v1), 2014 ; [notice PA67000098](https://monumentum.fr/monument-historique/pa67000098/haegen-vestiges-gallo-romains-du-wasserwald).
