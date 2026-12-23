# Bureau de Hatim Al Maliki – carte WorkAdventure

Carte : <https://play.workadventu.re/_/global/ayman-makki.github.io/bureau-de-cheykh-map/bureau.tmj>

![Aperçu](art/preview-bureau.png)

## Ce que contient la carte

Carte compacte pour 5 à 10 personnes : tout s'ouvre sur un petit riad central.

| Lieu | Fonction WorkAdventure |
|---|---|
| Bureau du Cheykh (au centre, en haut) | Porte verrouillée : sonnette, digicode, ouverture sans code avec le tag `cheykh` ; podium qui diffuse à toute la carte ; bouton de statut au bureau (Disponible, En entretien, Occupé, En prière, Absent) |
| Devant sa porte, dans le riad | Sonnette, digicode, panneau de statut en direct, bancs |
| 4 bureaux (4 × 4 cases, la taille d’une bulle) : Ayman, Nessim, Frère 1, Frère 2 | Plaque nominative à côté de chaque porte |
| Salle de conférence | Visio, écran, tableau blanc partagé (WBO) |
| Espace thé | Canapé, thé, bulles de proximité |
| Riad, entrée | Fontaine avec son (`playAudio`), bulles de proximité |

Le script (`src/main.ts`) ajoute un message de bienvenue, un bouton « 🕌 Prières » dans la barre d'outils, un bandeau pour la prochaine prière et une alerte à chaque heure de prière (Kénitra, méthode marocaine).

## Modifier

| Pour | Faire |
|---|---|
| Les noms sur les plaques des bureaux | Éditer `tools/offices.json`, puis `npm run signs` |
| Le digicode du Cheykh (`1447`) | `DOOR_CODE` dans `tools/build.py`, puis `npm run map` |
| La ville des horaires | `CITY`/`COUNTRY` dans `tools/build.py` et `src/main.ts` |
| Le plan, le mobilier, les zones | `tools/build.py`, puis `npm run map` |

`npm run map` régénère entièrement `bureau.tmj` : une modification faite à la main dans Tiled serait écrasée. `npm run signs` ne touche que les panneaux.

Le digicode figure en clair dans la carte publique : il arrête les visiteurs, pas quelqu'un qui lit le fichier.

## Tester et publier

```bash
npm install
npm run dev       # http://localhost:5173, carte : https://play.workadventu.re/_/global/localhost:5173/bureau.tmj
npm run deploy    # construit et publie sur GitHub Pages (branche gh-pages)
```

Le navigateur peut refuser une carte servie par `localhost` depuis la page https de WorkAdventure ; la version publiée n'a pas ce problème.

## Composants personnalisés

Les pages de `components/` sont publiées avec la carte et s'affichent dans la carte (objet `website`), dans le panneau latéral (`openWebsite`) ou dans une fenêtre (`WA.ui.modal`). Avec `allowApi`, une page lit et écrit les variables de la salle (exemple : `components/cheykh-status.html`).

## Wokas (personnages)

`wokas/` contient des calques de vêtements dessinés sur la silhouette standard de WorkAdventure : thobes, bishts, djellabas, abayas, kufis, imamas, tarbouche, shemaghs, hijabs, barbes. `npm run wokas` les régénère (`tools/wokas.py`).

![Wokas](wokas/preview.png)

L'import de Wokas personnalisés n'existe que dans les offres payantes de WorkAdventure : tableau d'administration, `clothes_*` en « Clothes », `hat_*` en « Hats », `beard_*` en « Accessories ».

## Crédits

Tuiles et objets créés pour cette carte. Polices : Noto (SIL OFL 1.1) et DejaVu (licence Bitstream Vera), dans `tools/fonts/`. Silhouette des Wokas : corps par défaut de WorkAdventure.
