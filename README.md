# SKETY

Mod malagasy de NBA 2K14 (PC, sous Fedora avec Bottles).
Aucun fichier du jeu ni aucune musique n'est dans ce dépôt.

## Structure

| Dossier | Contenu | Dans Git |
|---|---|---|
| `game/` | Copie du jeu (copie btrfs `cp --reflink`) | non |
| `build/` | Fichiers du jeu modifiés, prêts à installer (même nom que dans `game/`) | non |
| `backups/` | Originaux des fichiers remplacés | non |
| `assets/` | Sources : logos, textures, Smacthy ; `assets/music/` reste local | oui, sauf la musique |
| `data/` | Clubs, N1A, SMATCH'IN, et plus tard les joueurs | oui |
| `scripts/` | Installation et retour en arrière | oui |
| `docs/` | Plan et notes | oui |

## Lancer le jeu

Bouteille Bottles **SKETY**, programme **SKETY** (`game/nba2k14.exe`).
Elle est séparée de la bouteille NBA2K14 : les sauvegardes de l'original ne sont jamais touchées.

## Installer / retirer les mods

Jeu fermé :

```sh
scripts/build.sh                # refait build/ d'après data/textures.csv (cible,image source)
scripts/install.sh              # copie build/* dans game/, sauvegarde chaque original dans backups/
scripts/restore.sh              # remet tous les originaux
scripts/restore.sh logo000a.iff # remet un seul fichier
scripts/test.sh                 # vérifie install/restore sur un faux dossier
scripts/test_iff.py             # vérifie l'outil .iff sur un faux fichier
```

## Outil .iff

`scripts/iff.py` lit et remplace les textures des .iff (logos, parquets, salles…) et des packs de logos :

```sh
scripts/iff.py info   game/f000.iff                 # liste les textures : @1120: DXT5 4096x2048…
scripts/iff.py export game/f000.iff@1120 sol.png    # une texture
scripts/iff.py export game/f000.iff out/            # toutes les textures
scripts/iff.py import game/logo000.iff mon-logo.png build/logo000.iff
scripts/iff.py overlay game/f000.iff@1120 calque.png build/f000.iff   # pose une image transparente par-dessus
scripts/iff.py pack-export game/logos_large.cdf logo510 logo.png
scripts/iff.py pack-import game/logos_large.cdf logo510 mon-logo.png build/logos_large.cdf
```

Une texture est désignée par `fichier@id` (l'id vient de `info`). Le format est décrit en tête de `iff.py`.

`data/textures.csv` : `cible,image[,overlay]`, la cible étant `logo510.iff`, `f000.iff@1120` ou `logos_large.cdf:logo510`.
`overlay` garde la texture d'origine et pose notre image dessus : nos sources restent à nous, et aucun fichier du jeu n'entre dans Git.

Fichiers repérés : `logoNNN*.iff` et `logos_*.cdf` (logos d'équipes, CRC32 du nom), `fNNN.iff` (parquets : `f000` = 76ers, texture du sol `@1120`), `sNNN.iff` (salles).

## Parquet

`scripts/court.py assets/courts/mahamasina.jpg` dessine le parquet de Mahamasina (couleurs et dimensions en tête du fichier), puis `build.sh` le pose sur les 34 parquets.
La géométrie vient du parquet des 76ers, mesuré en pixels. Le jeu dessine lui-même la ligne à 3 points et le contour du rond central.

Besoin : Python 3 avec Pillow et numpy (pour `court.py`), et ImageMagick (`magick`).
