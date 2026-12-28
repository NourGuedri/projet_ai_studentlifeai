# Images et vidéos IA pour l'appli sport

Par défaut, l'appli dessine un personnage animé en SVG. Si vous mettez vos propres images ou vidéos (générées par une IA), l'appli les utilise **à la place** du dessin, exercice par exercice. Rien à coder.

## 1. Où mettre les fichiers
Dans ce dossier (`frontend/public/sport/media/`), puis déclarez-les dans `manifest.json` :

```json
{
  "images": { "squat": "squat.webp", "pushup": "pompes.webp" },
  "videos": { "dev_couche": "dev_couche.mp4" },
  "coach": { "salma": "coach-salma.png", "karim": "coach-karim.png" }
}
```
- La clé est soit la **clé d'un exercice** (tableau plus bas), soit un **mouvement** (`squat`, `pushup`, `lunge`...) qui sert à tous les exercices de ce type. La clé de l'exercice a la priorité.
- Une vidéo (mp4, courte, en boucle, sans son) passe avant une image.
- `coach` : photo ronde du coach (carrée, 256x256 conseillé).
- Après modification : rechargez la page (Ctrl+F5).

## 2. Prompt de style (à copier au début de chaque génération)
> Flat 3D illustrated fitness character, friendly young woman (or man), athletic build, sporty outfit, headband, clean light blue background, soft lighting, full body, side view, consistent style across all images, no text, no logo, square 1:1.

Puis ajoutez l'exercice, par exemple : `doing a barbell hip thrust with her upper back on a bench, in a gym`. Gardez **le même personnage et le même style** (même prompt de base, même "seed" si l'outil le permet).

Pour une vidéo : `same character, 4 second seamless loop, slow controlled repetition, static camera`. Outils possibles : Gemini, Midjourney, ChatGPT (images) ; Veo, Runway, Kling (vidéos).

## 3. Clés des exercices
| Clé | Exercice |
|---|---|
| `pompes` | Pompes |
| `dips` | Dips sur chaise |
| `pike` | Pompes en V (pike) |
| `pompes_serrees` | Pompes mains rapprochées |
| `rowing_table` | Rowing inversé sous une table solide |
| `superman` | Superman (dos) |
| `ytw` | Y-T-W au sol |
| `rowing_sac` | Rowing avec un sac à dos chargé |
| `curl_sac` | Curl biceps avec sac ou bouteilles |
| `squat` | Squats |
| `fentes` | Fentes alternées |
| `pont` | Pont fessier |
| `bulgare` | Squat bulgare (pied arrière sur une chaise) |
| `chaise_mur` | Chaise contre le mur |
| `mollets` | Mollets debout sur une marche |
| `mountain` | Mountain climbers |
| `planche` | Planche sur les avant-bras |
| `gainage_lateral` | Gainage latéral (chaque côté) |
| `dead_bug` | Dead bug |
| `bird_dog` | Bird dog |
| `crunch_inverse` | Crunch inversé |
| `superman_hold` | Superman maintenu |
| `dev_halteres` | Développé couché aux haltères (au sol ou sur banc) |
| `dev_epaules` | Développé épaules aux haltères |
| `elev_lat` | Élévations latérales |
| `triceps_ext` | Extension triceps au-dessus de la tête |
| `ecartes_sol` | Écartés au sol |
| `rowing_1bras` | Rowing un bras |
| `rowing_2bras` | Rowing penché aux haltères |
| `curl_halteres` | Curl biceps |
| `curl_marteau` | Curl marteau |
| `oiseau` | Oiseau (arrière d'épaule) |
| `goblet` | Squat goblet |
| `roumain` | Soulevé de terre roumain |
| `fentes_charge` | Fentes marchées avec haltères |
| `hip_thrust` | Hip thrust (dos sur un canapé) |
| `montees_banc` | Montées sur banc ou chaise solide |
| `mollets_charge` | Mollets debout avec haltères |
| `russian` | Rotations russes avec un haltère |
| `dev_couche` | Développé couché (barre ou machine) |
| `dev_incline` | Développé incliné aux haltères |
| `dev_epaules_m` | Développé épaules (machine) |
| `pec_deck` | Écartés à la machine (pec deck) |
| `triceps_poulie` | Triceps à la poulie |
| `tirage_vertical` | Tirage vertical |
| `rowing_poulie` | Rowing poulie basse |
| `rowing_machine` | Rowing à la machine (appui poitrine) |
| `face_pull` | Face pull à la poulie |
| `curl_poulie` | Curl biceps à la poulie ou barre EZ |
| `squat_barre` | Squat (barre ou Smith) |
| `presse` | Presse à cuisses |
| `leg_curl` | Leg curl (ischio-jambiers) |
| `leg_ext` | Leg extension (quadriceps) |
| `hip_thrust_barre` | Hip thrust à la barre ou à la machine |
| `mollets_machine` | Mollets à la machine |
| `crunch_poulie` | Crunch à la poulie haute |
| `mob_0` | Rotations des épaules |
| `mob_1` | Étirement des ischio-jambiers |
| `mob_2` | Étirement des quadriceps |
| `mob_3` | Chat-vache (dos) |
| `mob_4` | Posture de l'enfant |
| `mob_5` | Étirement des fléchisseurs de hanche |
| `mob_6` | Torsion du buste allongé |
| `mob_7` | Étirement des mollets |

## 4. Mouvements (clés de secours)
`pushup`, `pike`, `dips`, `squat`, `wallsit`, `lunge`, `bridge`, `calf`, `plank`, `sideplank`, `deadbug`, `birddog`, `superman`, `crunch`, `russian`, `climber`, `row`, `curl`, `press`, `lateral`, `benchpress`, `tricepsext`, `pulldown`, `hinge`, `legext`, `legcurl`, `run`, `walk`, `rope`, `bike`, `jacks`, `stretch`, `st_shoulder`, `st_quad`, `st_catcow`, `st_child`, `st_hip`, `st_twist`, `st_calf`
