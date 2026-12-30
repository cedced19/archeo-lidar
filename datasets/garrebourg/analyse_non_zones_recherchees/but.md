# But : chercher des traces alamanes dans quatre secteurs peu étudiés de Garrebourg

Ce document fixe l'objectif et les règles de la recherche. Il ne contient pas de résultats nouveaux.

**La question** : le Schlossgarten, le Schlossberg, le Langenbust et le Holtzacker gardent-ils des traces d'une population alamane, ou plus largement de culture germanique, au cours du premier millénaire ?

**La démarche** :

1. rassembler les sources, en français et en allemand ;
2. trouver des sites alamans déjà étudiés, dans un terrain comparable ;
3. comparer leurs formes à celles que montre le relief LiDAR des quatre secteurs.

## Pourquoi ces quatre secteurs

Autour de Garrebourg, l'attention s'est surtout portée sur d'autres lieux :

| Lieu | Commune | Étude existante |
|---|---|---|
| Kessel | Garrebourg | Deux bâtiments et des reliefs sculptés, trouvailles de 1910 publiées par Reusch |
| Tiergarten | Garrebourg | Hameau gallo-romain, plan partiel de 2012 |
| Kreuzkopf et Wintersberg | Garrebourg | Relevé de 1858, nécropole, stèles-maisons |
| Schladen | Garrebourg | Deux enclos cultuels publiés, reste du secteur non relevé |
| Wasserwald | Haegen, à la limite de Hultehouse | Hameau gallo-romain, sanctuaire fouillé à partir de 1971 |
| Bannwald et Limmersberg | Hultehouse et environs | Relevé de 1858, fouilles de nécropoles |

Les quatre secteurs retenus ont été très peu étudiés, ou leurs études restent à retrouver :

| | Schlossgarten | Schlossberg | Langenbust | Holtzacker |
|---|---|---|---|---|
| Position (WGS 84) | 48.7068, 7.2350 | 48.7138, 7.2234 | 48.7233, 7.2398 | 48.7084, 7.2253 |
| Terrain | Croupe habitée, au sud du village | Éperon boisé au-dessus de la Zorn | Hauteur boisée, au nord du village | Au sud-ouest du village |
| Ce que l'on sait | Nom au cadastre, « jardin du château ». Aucun texte trouvé. | Nom à l'IGN, « mont du château ». Une seule mention publiée, Kremer, 1988. | « Vestiges d'habitations » et carrés de pierres sèches signalés par Reusch en 1911. « Non relevé » en 2014. | Nom au cadastre (*Holzacker*), « champ du bois ». Des recherches y auraient eu lieu, mais aucune étude n'a été trouvée dans ce dépôt. |
| Ce que montre le relief | Pas de fossé ni d'enceinte. Terrain cultivé puis bâti. | Deux barres rocheuses. Pas de fossé ni d'enceinte visible. | Environ 200 tertres groupés, des gradins, un petit anneau de 7 m | Des terrasses. Juste au sud, des levées de terre anguleuses, probablement récentes |
| Document de départ | [schlossgarten_position.md](../schlossgarten_position.md) | [schlossberg_position.md](../schlossberg_position.md) | [RAPPORT.md](../analyse/RAPPORT.md) | [README, dalle 1010-6854](../../../README.md#1010-6854) |

**Trois zones à revoir avant l'analyse LiDAR :**

- **Schlossgarten** : l'analyse précédente excluait les zones urbanisées, donc une bonne partie du lieu-dit. Il faut la refaire sans cette exclusion.
- **Langenbust** : le rectangle déjà analysé (N 6855150 à 6855620, Lambert-93) se trouve juste au nord des parcelles que le cadastre nomme *Langenboest* (N 6854283 à 6855029). Il faut étudier les deux.
- **Holtzacker** : il n'a jamais été analysé comme un secteur à part. Le lieu-dit du cadastre va de E 1010495 à 1011027 et de N 6853549 à 6853811 (Lambert-93). Le secteur « Éperon sud-ouest » du rapport n'en couvre qu'un coin.

## L'hypothèse à tester

Des Alamans, ou des populations de culture germanique, auraient vécu à Garrebourg entre le IIe-IIIe siècle et le Xe siècle environ. **C'est une hypothèse de travail, pas un fait acquis.** La recherche doit pouvoir la confirmer, la nuancer ou l'écarter.

### Les indices de départ

| Indice | Ce qu'il suggère | Sa limite |
|---|---|---|
| Église de Garrebourg dédiée à saint **Colomban** en 1141, selon l'historien René Bornert | Colomban a prêché chez les Alamans vers 610-612 | La commune et Wikipédia nomment saint **Coloman**, mort en 1012, sans lien avec les Alamans. La charte de 1142 reste à lire. |
| Chapelle **Saint-Fridolin**, à Haselbourg, commune voisine | Fridolin est un saint honoré en pays alaman | Bâtiment du XIIIe ou XIVe siècle au plus tôt. Le baptistère, dit du Xe siècle ou antique, n'est pas daté par une étude. |
| Le **parler local**, le bas alémanique (confirmé par l'auteur de la demande) | Un héritage linguistique alaman | Le village est resté désert une vingtaine d'années pendant la guerre de Trente Ans, puis a été repeuplé : le dialecte a pu arriver ou changer à ce moment. Wikipédia parle de francique lorrain, à tort selon l'auteur : chercher un atlas linguistique à citer. |
| Le nom **Garrebourg**, du germanique *Garo* et *Burg* ; *Garebergh* au début du IXe siècle | Un nom germanique déjà en place à cette date | Un nom germanique peut être franc autant qu'alaman |

Un patron d'église ou un dialecte ne prouve pas à lui seul une présence alamane : les deux peuvent être arrivés bien plus tard. Voir [saints_des_alamans.md](../saints/saints_des_alamans.md).

### Ce qui va contre l'hypothèse

À citer et à discuter dans les résultats, sans l'écarter :

- Les hameaux gallo-romains du secteur sont abandonnés vers 260-280.
- Wikipédia juge « vraisemblable » que le lieu fut inhabité pendant les siècles suivants.
- La commune fait naître le village au Xe siècle, par défrichement. Cela s'accorde mal avec la mention du IXe siècle : **contradiction à éclaircir**.

À l'inverse, Meyer et Nüsslein (2014) signalent du matériel du IVe siècle et du mobilier mérovingien autour du col de Saverne, ainsi que des enceintes réoccupées dans l'Antiquité tardive. **C'est la piste la plus proche et la plus concrète.**

### Trois périodes à ne pas mélanger

| Période | Question |
|---|---|
| IIe-IIIe siècle | Y a-t-il des éléments germaniques dans les hameaux gallo-romains, ou seulement des Gallo-Romains ? |
| Fin du IIIe au Ve siècle | Le secteur est-il vide, réoccupé, ou tenu depuis des hauteurs ? |
| VIe-Xe siècle | Qui s'installe : Alamans, Francs, dépendants de l'abbaye de Marmoutier ? Peut-on les distinguer ? |

## Le travail demandé

### 1. Rechercher les sources

**En français et en allemand.** Garrebourg était dans l'Empire allemand de 1871 à 1918 : une partie des études locales, dont celle de Reusch, est en allemand.

- **Noms du village** : Garrebourg, Garburg, Garbourg, Gaarbuerj, Garebergh, Garebeurc.
- **Noms des secteurs** : Schlossgarten, Schlossberg, Langenbust, Langenbeest, Langenboest, Holtzacker, Holzacker.
- **Communes voisines** : Hultehouse (*Hültenhausen*), Haselbourg (*Haselburg*), Lutzelbourg (*Lützelburg*), Dabo (*Dagsburg*), Haegen, Saverne (*Zabern*), Marmoutier (*Maursmünster*), Phalsbourg (*Pfalzburg*), Sarrebourg (*Saarburg*).
- **Termes français** : Alamans, haut Moyen Âge, mérovingien, Antiquité tardive, habitat de hauteur, enceinte, nécropole, tertre, fond de cabane.
- **Termes allemands** : *Alamannen*, *Alemannen*, *frühmittelalterlich*, *Merowingerzeit*, *Völkerwanderungszeit*, *Höhensiedlung*, *Ringwall*, *Reihengräber*, *Grabhügel*, *Grubenhaus*, *Wüstung*, *Landesausbau*.

**À chercher en priorité :**

1. la charte de Théodewin de 1142 (Schoepflin, *Alsatia diplomatica*, tome I, n° 270), pour trancher entre Coloman et Colomban ;
2. le mémoire de Guy Kremer (1988) sur les domaines de l'abbaye de Marmoutier autour de Garrebourg ;
3. les travaux cités par Meyer et Nüsslein sur l'Antiquité tardive et l'époque mérovingienne près de Saverne : Ring 2013, Goubet et Meyer 2012, Meyer 2014 ;
4. l'article de Reusch de 1915-1916, *Keltische Siedlungen im Freiwald und im Weiherwald*, que Toussaint cite à propos du Langenbust ;
5. les cartes allemandes au 1:25 000 et les feuilles détaillées du cadastre napoléonien (Archives de la Moselle, 35 P 245) ;
6. les recherches déjà menées au Holtzacker : auteur, date et résultats ;
7. les études de dialecte (bas alémanique) et de noms de lieux.

### 2. Trouver des sites comparables

Constituer un tableau de sites alamans ou germaniques **datés par des fouilles**, du plus proche au plus lointain :

1. Vosges du Nord, col de Saverne et pays de Sarrebourg ;
2. Alsace et reste de la Moselle ;
3. Forêt-Noire, Bade, Wurtemberg, Palatinat ;
4. nord de la Suisse.

Pour chaque site, noter : position, altitude, type de terrain, période, moyen de datation, formes et dimensions, visibilité au LiDAR, source.

Les regrouper ensuite par **type** (habitat de hauteur, hameau, nécropole, tertres, champs et terrasses), puis rapprocher chaque secteur de Garrebourg des types qui lui ressemblent. Inclure aussi des sites de moyenne montagne sur grès, le terrain le plus proche de celui de Garrebourg.

### 3. Comparer avec le LiDAR

- **Chercher** : fossés, talus barrant un éperon, enceintes, plateformes, terrasses, tertres, chemins creux, enclos.
- **Mesurer** chaque forme : taille, hauteur, orientation, position en Lambert-93.
- **Comparer** ces mesures à celles des sites de référence, en notant les ressemblances **et** les différences.
- **Tester aussi les autres explications** : gallo-romain, médiéval, moderne, charbonnage, carrière, rocher naturel.
- **Comparer avec des témoins** : Tiergarten, Wasserwald et Bannwald, dont l'occupation gallo-romaine est connue. Une forme présente là-bas aussi n'est pas un indice alaman.

**Deux limites à garder en tête :**

- **Un relief ne donne ni date ni peuple.** Le LiDAR peut montrer une ressemblance et désigner un endroit à vérifier. Il ne peut pas prouver que des Alamans y vivaient.
- **L'absence de trace ne prouve rien.** Des maisons en bois ou des tombes à plat laissent peu ou pas de relief, surtout sous un village ou des labours.

## Conserver toutes les sources

**Règle : dans le doute, on garde.** Une source qui paraît peu utile peut mettre un lecteur expérimenté sur une piste.

| Cas | Décision |
|---|---|
| Parle de Garrebourg, d'un lieu voisin ou d'un des quatre secteurs | Garder |
| Parle des Alamans ou du premier millénaire dans une région comparable | Garder |
| Lien faible ou indirect : nom de lieu, famille, abbaye, dialecte, carte, site similaire | Garder, avec la mention « pertinence faible » |
| Contredit l'hypothèse | Garder, et le signaler |
| Aucun rapport ni avec Garrebourg et ses environs, ni avec les Alamans, **et** aucune piste imaginable | Peut être exclue |

- **Ne jamais supprimer** une source déjà enregistrée. Si elle semble inutile, baisser sa pertinence et dire pourquoi.
- **Où** : dans un sous-dossier `sources/`, à côté de ce fichier. Enregistrer le document complet quand c'est permis, sinon l'extrait utile, la référence et le lien.
- **Index** : tenir un fichier `sources/index.md` avec, pour chaque source :
  - titre, auteur, date et langue ;
  - lien, date de consultation et fichier local ;
  - lieux et périodes concernés ;
  - pertinence (forte, moyenne, faible) et piste possible ;
  - état : lue en entier, lue en partie ou seulement repérée.
- **Sources en allemand** : garder le texte original et traduire en français les passages utiles.
- **Sources introuvables ou payantes** : les inscrire quand même, avec l'endroit où les demander.
- **Recherches sans résultat** : noter les mots-clés et les sites essayés, pour ne pas les refaire.

## Résultats attendus

1. Le dossier `sources/` et son index.
2. Le tableau des sites comparables, regroupés par type.
3. Une fiche par secteur : ce que disent les sources, ce que montre le relief, les ressemblances et les différences.
4. Une synthèse qui répond à la question de départ, pour chacune des trois périodes.

Chaque affirmation doit être rangée dans l'une de ces catégories : **attesté** (texte ou fouille), **observé** (relief), **déduit** ou **supposé**. « On ne peut pas conclure » est une réponse valable.

**Sur le terrain** : ni fouille ni détecteur de métaux sans autorisation. Avant de diffuser des positions précises, prévenir le service régional de l'archéologie (DRAC Grand Est).

## Documents déjà disponibles

- [Rapport LiDAR des quatre secteurs](analyse_lidar/RAPPORT.md)
- [Rapport LiDAR de Garrebourg](../analyse/RAPPORT.md), avec ses [secteurs](../analyse/secteurs.csv) et ses [tertres](../analyse/tertres.csv)
- [Rapport du Wasserwald et du Bannwald](../../bannwald-wasserwald/analyse/RAPPORT.md)
- [Schlossberg](../schlossberg_position.md), [Schlossgarten](../schlossgarten_position.md) et [origine du nom Ehrenweg](../schlossgarten_sources/ehrenweg_origine.md)
- [Les saints des Alamans](../saints/saints_des_alamans.md)
- [Reusch, 1911](../schlossberg_sources/autres_sources/reusch-1911-keltische-siedelungen-in-den-vogesen.pdf), et sa [traduction française](../schlossberg_sources/autres_sources/reusch-1911-traduction-fr.pdf)
- [Toussaint, 1950](../analyse/sources/toussaint-1950-repertoire-archeologique-moselle.pdf)
- [Meyer et Nüsslein, 2014](../analyse/sources/meyer-nusslein-2014-habitats-parcellaires-vosges-du-nord.pdf)
- [Lieux-dits du cadastre](../schlossberg_sources/cadastre_lieux_dits_garrebourg.geojson)
