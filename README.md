# Bureau de Hatim Al Maliki – carte WorkAdventure

La carte est hébergée par WorkAdventure (`bureau/bureau.wam` du monde) : c'est la version à utiliser, la seule qui a le podium natif. Elle s'ouvre depuis la liste des cartes du monde, dans l'administration.

Copie sans podium sur GitHub Pages : <https://play.workadventu.re/_/global/ayman-makki.github.io/bureau-de-cheykh-map/bureau.tmj>

![Aperçu](art/preview-bureau.png)

## Ce que contient la carte

Carte compacte pour 5 à 10 personnes : tout s'ouvre sur un petit riad central.

| Lieu | Fonction WorkAdventure |
|---|---|
| Bureau du Cheykh (au centre, en haut) | Porte verrouillée : sonnette, digicode, ouverture sans code avec le tag `cheykh` ; podium natif (estrade) entendu et vu dans le riad et la salle de conférence ; bouton de statut au bureau (Disponible, En entretien, Occupé, En prière, Absent) |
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
| Le podium et ses zones d'auditoire | `AREAS` dans `tools/wam.py`, puis `npm run podium` |

`npm run map` régénère entièrement `bureau.tmj` : une modification faite à la main dans Tiled serait écrasée. `npm run signs` ne touche que les panneaux.

Le podium n'est pas dans `bureau.tmj` : c'est une zone de l'éditeur de carte, stockée dans `bureau.wam` chez WorkAdventure. `npm run podium` y réécrit les trois zones qu'il possède (podium, auditoire du riad, auditoire de la salle de conférence) et laisse les autres zones dessinées dans l'éditeur.

Le digicode figure en clair dans la carte publique : il arrête les visiteurs, pas quelqu'un qui lit le fichier.

## Tester et publier

```bash
npm install
npm run dev       # http://localhost:5173, carte : https://play.workadventu.re/_/global/localhost:5173/bureau.tmj
npm run upload    # construit, envoie la carte à WorkAdventure, puis réécrit le podium
npm run deploy    # construit et publie la copie sur GitHub Pages (branche gh-pages)
```

`npm run upload` lit l'adresse du stockage et le dossier dans `.env`, et la clé d'API dans `.env.secret`, que Git ignore. Ne jamais mettre la clé dans `.env` : ce fichier est publié.

Le navigateur peut refuser une carte servie par `localhost` depuis la page https de WorkAdventure ; la version publiée n'a pas ce problème.

## Composants personnalisés

Les pages de `components/` sont publiées avec la carte et s'affichent dans la carte (objet `website`), dans le panneau latéral (`openWebsite`) ou dans une fenêtre (`WA.ui.modal`). Avec `allowApi`, une page lit et écrit les variables de la salle (exemple : `components/cheykh-status.html`).

## Wokas (personnages)

`wokas/` contient des calques de vêtements dessinés sur la silhouette standard de WorkAdventure : thobes, bishts, djellabas, abayas, kufis, imamas, tarbouche, shemaghs, hijabs, barbes. `npm run wokas` les régénère (`tools/wokas.py`).

![Wokas](wokas/preview.png)

`wokas/complets/` contient les 8 personnages de l'aperçu en une seule image chacun (corps, yeux et vêtements) : Le Cheykh, Talib, Marocain, Khaliji, Imam, trois sœurs.

Import : tableau d'administration, « Import custom Woka or Companion texture », un fichier à la fois (96 × 128) : `wokas/complets/*` en « Woka » (personnage tout prêt, choisi sur le premier écran), `clothes_*` en « Clothes », `hat_*` en « Hats », `beard_*` en « Accessories ». WorkAdventure n'offre pas d'API pour cet import.

## Crédits

Tuiles et objets créés pour cette carte. Polices : Noto (SIL OFL 1.1) et DejaVu (licence Bitstream Vera), dans `tools/fonts/`. Silhouette des Wokas, corps et yeux des Wokas complets (`tools/woka_base/`) : ceux de WorkAdventure.
