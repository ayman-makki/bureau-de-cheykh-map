# Bureau de Hatim Al Maliki – carte WorkAdventure

Carte : <https://play.workadventu.re/_/global/ayman-makki.github.io/bureau-de-cheykh-map/bureau.tmj>

![Aperçu](art/preview-bureau.png)

## Ce que contient la carte

| Lieu | Fonction WorkAdventure |
|---|---|
| Entrée, jardin, Riad avec fontaine | Bulles de proximité ; son de la fontaine (`playAudio`) ; panneau des horaires de prière intégré dans la carte |
| Bureau du Cheykh (centre) | Porte verrouillée : sonnette, digicode, ouverture sans code avec le tag `cheykh` ; podium qui diffuse à toute la carte ; visio privée (Jitsi, modérateur `cheykh`) ; bouton de statut au bureau (Disponible, En entretien, Occupé, En prière, Absent) |
| Salle d'attente | Sonnette, panneau de statut du Cheykh en direct, message à l'entrée |
| Musalla, ablutions | Zone silencieuse, mihrab, minbar, rangées de prière, horaires intégrés |
| Amphithéâtre | Estrade et public dans la même visio ; le public entre micro et caméra coupés ; caméra cadrée sur la salle |
| Salle de conférence, salle des cours | Visio ; tableaux blancs partagés (WBO) |
| Majlis | Visio de détente, thé |
| Bibliothèque | Zone silencieuse ; Coran (quran.com), Shamela, Tanzil, Dorar (nouvel onglet) |
| 12 bureaux | Plaque nominative à côté de chaque porte |
| 2 open spaces | Îlots de travail, coin silencieux, coin thé, tableau blanc |
| Jardin (seconde carte) | Koubba avec visio, coin de dhikr silencieux ; passage par le portail ouest |

Le script (`src/main.ts`) ajoute un message de bienvenue, un bouton « 🕌 Prières » dans la barre d'outils, un bandeau pour la prochaine prière et une alerte à chaque heure de prière (Kénitra, méthode marocaine).

## Modifier

| Pour | Faire |
|---|---|
| Les noms sur les plaques des bureaux | Éditer `tools/offices.json`, puis `npm run signs` |
| Le digicode du Cheykh (`1447`) | `DOOR_CODE` dans `tools/build.py`, puis `npm run map` |
| La ville des horaires | `CITY`/`COUNTRY` dans `tools/build.py` et `src/main.ts` |
| Le plan, le mobilier, les zones | `tools/build.py`, puis `npm run map` |

`npm run map` régénère entièrement `bureau.tmj` et `jardin.tmj` : une modification faite à la main dans Tiled serait écrasée. `npm run signs` ne touche que les panneaux.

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
