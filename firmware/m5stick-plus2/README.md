# SPYKORBE pour M5StickC Plus2

Cible ESP32-PICO-V3-02, flash 8 Mo, PSRAM quad 2 Mo, ST7789 135 × 240.
Cette cible est différente du StickC Plus original à 4 Mo et du StickS3.
Le profil de référence vient du [SDK Muse](https://github.com/facebookincubator/muse-gadget-sdk/blob/5e011153dca517d7f75ac530ab868f083f38880d/esp32/components/muse/boards/board_m5stack_stickc_plus2.c).

## Deux images indépendantes

Pour isoler les problèmes de connexion, lancer `bash compare.sh A`,
`bash compare.sh B` ou `bash compare.sh C` depuis ce dossier sous ESP-IDF
6.0.3. Ce script compile uniquement le profil Muse choisi, sans accès série.

| Profil | Avatar | Wi-Fi TX | Seuil interne | Diagnostic |
|---|---|---:|---:|---|
| A | Muse officiel | 16 | 4096 | SDK d’origine |
| B | Orbe | 8 | 1024 | Télémétrie de l’Orbe |
| C | Orbe | 8 | 1024 | Événements BLE, RAM DMA et scan Wi-Fi prolongé |

Le Plus2 n’expose pas les options de transfert des instructions et des
données constantes en PSRAM nécessaires aux piles de configuration du
StickS3. Ces piles restent internes. Les valeurs DMA sont des instantanés
en octets. Les variantes modifient plusieurs paramètres à la fois et ne
permettent donc pas d’attribuer un changement à un seul paramètre.

- demo contient un banc visuel sans réseau, sans micro et sans écriture
  volontaire en flash. Le moteur commun utilise des entrées synthétiques.
  A déclenche une réaction et B masque ou affiche la population et les
  onze barres F0 à F10. L'anneau suit une croissance mesurée. Le tampon
  image est en PSRAM, les transferts écran utilisent des bandes de 12 lignes
  en RAM interne. La démo ne gère pas la mise en veille sur batterie.
- muse contient l'application Muse avec le pilote Plus2 du SDK et l'avatar
  SPYKORBE. Aucun jeton personnel inclus. L'appairage demande une configuration
  séparée. Les boutons conservent leurs fonctions Muse.

Les deux tables de partitions diffèrent. Ne jamais mélanger leurs fichiers.
Les fichiers flasher_args.json donnent les adresses de chaque jeu.
Aucune sauvegarde de la carte dans ce dépôt. Conserver séparément et
en privé l'image originale intégrale avant tout changement de partitions.

## Reproduire sans carte

Sous Linux, activer ESP-IDF 6.0.3 pour esp32, puis lancer bash build.sh
dans firmware/m5stick-plus2. Le script télécharge le SDK épinglé, construit
les deux versions et affiche le chemin du répertoire de travail. Utiliser
bash simulate.sh suivi de ce chemin avec QEMU Espressif 9.2.2 du 9 novembre 2026.
La révision ECO3 est simulée par un fichier local de 124 octets. Aucun port
série ni eFuse de carte n'est utilisé par ces scripts.

Le test de la démo emploie la même scène, les mêmes poids et une surface
RGB565 135 × 240. Les boutons sont simulés et les appels SPI désactivés.
Les images PNG sont des captures du tampon virtuel en mémoire. La version
Muse avec pilotes réels démarre dans QEMU puis s'arrête sur esp_phy_enable
à l'initialisation du Wi-Fi. Seule la démo passe le contrôle graphique.
Le test QEMU ne mesure ni la radio, ni la batterie, ni la qualité de l’affichage physique.
Sur la démo ESP32 simulée, le test du 15 décembre 2026 a relevé
6 895 pixels allumés à 100 neurones, puis une croissance à 200 avec
`pulse=8` et un retour à 100. Le mode normal de Muse sur carte a été
testé séparément, avec restauration des poids après redémarrage.

## Mémoire et liaison au téléphone

Avec Muse, le moteur conserve en NVS un enregistrement de 268 octets dans
`spykorbe/brain1` avec les 64 poids du prédicteur, la taille choisie, une
version et une somme de contrôle. Première sauvegarde après au moins
30 secondes et 128 observations. Ensuite, délai minimal de 15 minutes entre
écritures au cours de la session. Les modifications récentes peuvent donc être
perdues à l’arrêt. Le rappel des 16 dernières poses reste volatil. L’effacement
des données lors de l’appairage ou du changement de compte peut aussi retirer les poids.

Sous Windows, installer pyserial pour Python 3.12 et lancer
`Connecter-Muse.cmd` depuis ce dossier. Le jeton SDK personnel est transmis
à la carte par USB. Dans l’application Muse, activer les appareils
communautaires en mode développeur puis ajouter le M5 depuis Devices.
Voir le [diagnostic iPhone et les variantes de compilation](DIAGNOSTIC-IOS.md).
