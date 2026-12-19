# SpykOrbe sur film transparent • Waveshare 2,06 pouces

[Voir la simulation MP4](Waveshare.mp4)

Le film de 40 × 65 mm monte à 45° vers le spectateur. Le bord bas sert d’origine. Placer le grand axe de l’écran dans la profondeur. Centrer le disque de 26 mm à 16 mm du bord bas, sur fond noir. Masquer la vue directe de l’écran sans intercepter les rayons réfléchis. Vérifier le sens de l’image avec une flèche asymétrique.

À 300 mm du centre virtuel, le disque s’étend entre 3 et 29 mm de hauteur. La limite supérieure vaut 51,38 mm à 0°, 41,88 mm à 10° et 20,16 mm à 30°. La dernière vue coupe ainsi 8,84 mm en haut.

Le calcul utilise une lame plane idéale. La luminosité est illustrative. Le montage réel dépend de la polarisation, de la planéité et de la lumière ambiante. Les reflets secondaires ne sont pas simulés. Le dessin du support est indicatif.

## Reproduire sur ordinateur

Installer FFmpeg avec libx264 et la police DejaVu Sans sous Linux. Exécuter depuis ce dossier dans un environnement Python isolé.

```sh
python -m pip install numpy opencv-python-headless pillow
python reflet.py
```

Le script attend la prise originale privée dans `upload/IMG_1691.mp4` (512 × 910, 269 images à 30 Hz). Elle est exclue du dépôt. Le suivi des deux icônes et le masque circulaire sont calibrés pour cette prise. Adapter les coordonnées pour un autre cadrage. Le rendu conserve les mouvements de l’Orbe et suppose une orientation corrigée sur le LCD ou l’AMOLED. La vidéo est muette.

Le script produit Waveshare.mp4, Apercu.png et un cache orb.npy. Il ne modifie aucun firmware.
