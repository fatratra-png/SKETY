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
scripts/build.sh                # fabrique build/* d'après data/textures.csv (fichier du jeu,image source)
scripts/install.sh              # copie build/* dans game/, sauvegarde chaque original dans backups/
scripts/restore.sh              # remet tous les originaux
scripts/restore.sh logo000a.iff # remet un seul fichier
scripts/test.sh                 # vérifie install/restore sur un faux dossier
scripts/test_iff.py             # vérifie l'outil .iff sur un faux fichier
```

## Outil .iff

`scripts/iff.py` lit et remplace la texture d'un .iff à une seule texture (les logos) :

```sh
scripts/iff.py info   game/logo000.iff
scripts/iff.py export game/logo000.iff logo.png
scripts/iff.py import game/logo000.iff mon-logo.png build/logo000.iff
```

Besoin : Python 3 et ImageMagick (`magick`). Le format est décrit en tête du fichier.
