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
scripts/install.sh              # copie build/* dans game/, sauvegarde chaque original dans backups/
scripts/restore.sh              # remet tous les originaux
scripts/restore.sh logo000a.iff # remet un seul fichier
scripts/test.sh                 # vérifie les deux scripts sur un faux dossier
```
