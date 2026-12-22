# SKETY : plan

Point au 22 décembre 2026. ✅ = vérifié, 🟡 = probable mais non testé, 🔴 = difficile ou inconnu.

## Ce qui est en place

- ✅ Copie du jeu dans `game/` (btrfs, presque aucune place), bouteille Bottles **SKETY** séparée : les sauvegardes de l'original ne sont pas touchées.
- ✅ Scripts : `build.sh` (fabrique les fichiers modifiés depuis `data/textures.csv`), `install.sh` (installe et garde chaque original), `restore.sh` (retour en arrière).
- ✅ Outil `.iff` maison sous Linux (`scripts/iff.py`), sans RED MC ni Wine.
- ✅ Premier essai : logo des 76ers remplacé par le logo SKETY, visible sur l'écran de sélection.
- ✅ Parquets : cercle aux couleurs du drapeau (taille du rond central) et bande « MAHAMASINA » sur les 34 parquets complets, vu en match.

À savoir : la « copie originale » est déjà un jeu moddé (rosters 2K26/2K27, fichiers « EDITED WITH RED MCE », mod « Nitrous Global »). SKETY part de cette base.

## Ce que l'on sait des fichiers

| Élément | Fichiers | État |
|---|---|---|
| Logos d'équipes | `logoNNN*.iff` (1 texture) + packs `logos_large/medium/small/tiny.cdf` | ✅ remplaçables |
| Identifiants | CRC32 du nom (`crc32("logo510")`) | ✅ |
| Parquets | `fNNN.iff` : numéro = équipe (`f000` 76ers, `f012` Jazz…), sol = une texture 4096×2048 | ✅ 34 parquets modifiables |
| Parquets des équipes classiques | 56 autres `f*.iff` sans grande texture de sol | 🟡 à comprendre |
| Salles (tribunes, panneaux) | `sNNN.iff`, textures lisibles (`iff.py info`) | 🟡 à explorer |
| Menus | `gooey*.iff` (beaucoup de textures par fichier) | 🟡 |
| Mascottes | `animations_mascot_big/small.iff`, modèles à trouver | 🔴 |
| Musique | `jukeboxmusic.bin`, `eventmusic.bin`, format inconnu | 🔴 |
| Rosters (équipes, noms) | `.ROS` dans les sauvegardes | 🟡 éditeur du jeu, ou Sigil 2K14 / RED MC |

## Faisable

- **Logos et visuels malagasy** : tout ce qui est une texture dans un `.iff` à une seule texture, ou dans les packs de logos. Il reste à étendre l'outil aux fichiers à plusieurs textures (terrains, menus). C'est le même format, avec plus de blocs.
- **Clubs d'Antananarivo en Exhibition** : remplacer des équipes existantes (nom, logo, maillots) dans un roster SKETY. Le nombre de clubs est limité par les emplacements d'équipes du jeu (30 actuelles, plus les classiques).
- **N1A** : utiliser le mode saison ou Association avec un roster SKETY. Le nombre de matchs et le format des playoffs se règlent dans le jeu (🟡 à vérifier).
- **Un seul terrain** : habiller une salle existante aux couleurs du Palais des Sports de Mahamasina (parquet, panneaux), puis la mettre sur toutes les équipes. Pour forcer une seule salle, l'idée est de copier ses fichiers sur ceux des autres (🟡).
- **Données joueurs** : place prévue (`data/players/`), hors périmètre pour l'instant.

## Difficile

- **Poules du SMATCH'IN** 🔴 : 2K14 n'a pas de phase de poules. Piste réaliste : jouer les matchs de poule en Exhibition et tenir le classement avec un script (`data/smatchin/`), puis lancer les playoffs. Les playoffs NBA comptent 16 équipes, ce qui correspond pile aux 1/8 de finale. Il reste à vérifier qu'on peut régler les séries en **un seul match** (🟡).
- **Logo SMATCH'IN au centre du terrain, Smacthy seulement en SMATCH'IN** 🔴 : le jeu ne sait pas changer de décor selon le mode. Solution simple : des **profils** de mods (`normal` et `smatchin`) que l'on installe avec les scripts avant de jouer. C'est le même terrain, avec seulement le logo central et la mascotte qui changent.
- **Mascotte Smacthy** 🔴 : supprimer les mascottes paraît faisable (fichiers à identifier). Créer un vrai modèle 3D de Smacthy demande de la modélisation (Blender) et un outil d'import de modèles 2K14 non encore trouvé. Repli : réhabiller une mascotte existante (textures seulement).
- **Menus en malagasy** 🔴 : les images des menus devraient marcher avec l'outil étendu. Le **texte** est plus dur : les forums signalent que l'édition des textes casse avec RED MC. Il faut encore trouver où sont les textes français.
- **Musiques** 🔴 : format des `.bin` audio inconnu. Sigil 2K14 annonce des outils audio : à tester (téléchargement à valider avec toi). L'hymne SMATCH'IN viendra du lien que tu donneras, et restera hors Git.

## Prochaines étapes

1. ✅ Outil étendu aux fichiers à plusieurs textures, parquet de test sur les 34 parquets.
2. Dessiner le vrai parquet de Mahamasina (propre, sans logos NBA) et le mettre sur les 34 parquets ; comprendre le sol des équipes classiques.
3. Mettre en place les profils de mods (`normal` / `smatchin`) dans `data/` et les scripts.
4. Choisir l'outil de roster : l'éditeur du jeu d'abord, puis Sigil 2K14 si besoin (téléchargement à valider).
5. Étudier le format des musiques (`jukeboxmusic.bin`), et sinon essayer les outils audio de Sigil.
6. Trouver les fichiers des mascottes et les retirer.
7. Lister les clubs d'Antananarivo, la N1A et les universités du SMATCH'IN dans `data/`.
