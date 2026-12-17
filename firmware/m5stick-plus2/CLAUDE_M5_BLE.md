# Passation Claude — M5 BLE Muse / ORBE

## Objectif
Faire fonctionner appels et réponses Muse via BLE, Wi-Fi physique du M5 désactivé. Cible M5StickC Plus2 (ESP32 classique, 8 MB flash, 2 MB PSRAM), OnePlus 15, Shokz OpenRun Pro 2. Conserver ORBE/SNN, World Model, NVS, firmware M4.7 et sa récupération.

## État prouvé
- Profil M5-BLE source, préparation SDK réelle PASS, host ORBE PASS, 39/39 tests host SDK. Pas de binaire ESP32 ni test radio physique. Ne pas confondre test de protocole et réponse réelle du service Muse.
- 100 forks récents : 99 profils Plus2 récupérés, identiques au pin. 99 fichiers mg_proto récupérés (65 identiques, 34 différents), aucun hands_free. CSV complet avec noms et empreintes des fichiers.
- SDK BLE utilise NimBLE, HFP classique Bluedroid. Première cible casque connecté au téléphone; routage dans application à vérifier. Portage direct M5+HFP distinct.

## Étapes à exécuter
1. Compiler explicitement M5-BLE (ESP-IDF v6.0.3); vérifier Kconfig résolu, taille et RAM statique, préserver la configuration M4.7. Aucun flash automatique.
2. Test physique après sauvegarde et accord; preuve du BLE seul, capture, retour vocal, appel live/end et stabilité; mesurer heap interne/DMA/PSRAM, débit, jitter, autonomie, SNN.
3. Mains-libres : suivre mgcommands.h hands_free, corriger la logique call_mic_ignored et le cycle capture/playback, conserver token proof, consentement et verrouillage, arrêter mic en fin de call/déconnexion. Ne pas seulement annoncer une feature non prise en charge.
4. Ensuite seulement tester Bluedroid dual-mode avec GATT Muse + HFP, sans deux stacks hôtes concurrentes. Offline queue séparée, table 8 MB sans mg_queue; pas de repartitionnement sans sauvegarde/validation.
5. Documenter résultats réellement mesurés et les limites, puis commit les tests et rapports.

```bash
git fetch origin
git switch experimental/m5-ble-muse
bash tests/host.sh
cd firmware/m5stick-plus2
bash compare.sh M5-BLE
# Après préparation SDK, pour rejouer les suites hôte :
# CJSON_SOURCE_DIR=/path/to/cJSON bash test_ble_sdk_host.sh /path/to/sdk/esp32
# Dans sandbox ptrace seulement, ASAN_OPTIONS=detect_leaks=0 pour le test BLE.
```

## URLs complètes

- Repo M5: https://github.com/gat45/muse-spyke-orbe
- Branche: https://github.com/gat45/muse-spyke-orbe/tree/experimental/m5-ble-muse
- PR: https://github.com/gat45/muse-spyke-orbe/pull/4
- M5-BLE.md: https://github.com/gat45/muse-spyke-orbe/blob/experimental/m5-ble-muse/firmware/m5stick-plus2/M5-BLE.md
- sdkconfig.m5-ble: https://github.com/gat45/muse-spyke-orbe/blob/experimental/m5-ble-muse/firmware/m5stick-plus2/sdkconfig.m5-ble
- prepare.sh: https://github.com/gat45/muse-spyke-orbe/blob/experimental/m5-ble-muse/firmware/m5stick-plus2/prepare.sh
- compare.sh: https://github.com/gat45/muse-spyke-orbe/blob/experimental/m5-ble-muse/firmware/m5stick-plus2/compare.sh
- test_ble_profile.py: https://github.com/gat45/muse-spyke-orbe/blob/experimental/m5-ble-muse/firmware/m5stick-plus2/test_ble_profile.py
- test_ble_sdk_host.sh: https://github.com/gat45/muse-spyke-orbe/blob/experimental/m5-ble-muse/firmware/m5stick-plus2/test_ble_sdk_host.sh
- ble-sdk-host-results-2026-12-17.txt: https://github.com/gat45/muse-spyke-orbe/blob/experimental/m5-ble-muse/firmware/m5stick-plus2/ble-sdk-host-results-2026-12-17.txt
- audit_ble_forks.py: https://github.com/gat45/muse-spyke-orbe/blob/experimental/m5-ble-muse/firmware/m5stick-plus2/audit_ble_forks.py
- ble-forks-2026-12-17.csv: https://github.com/gat45/muse-spyke-orbe/blob/experimental/m5-ble-muse/firmware/m5stick-plus2/ble-forks-2026-12-17.csv
- TESTS.md: https://github.com/gat45/muse-spyke-orbe/blob/experimental/m5-ble-muse/firmware/m5stick-plus2/TESTS.md
- plus2_call.py: https://github.com/gat45/muse-spyke-orbe/blob/experimental/m5-ble-muse/firmware/m5stick-plus2/plus2_call.py
- plus2_m.py: https://github.com/gat45/muse-spyke-orbe/blob/experimental/m5-ble-muse/firmware/m5stick-plus2/plus2_m.py
- plus2_exclusive.py: https://github.com/gat45/muse-spyke-orbe/blob/experimental/m5-ble-muse/firmware/m5stick-plus2/plus2_exclusive.py
- plus2_session.py: https://github.com/gat45/muse-spyke-orbe/blob/experimental/m5-ble-muse/firmware/m5stick-plus2/plus2_session.py
- orb_worker.h: https://github.com/gat45/muse-spyke-orbe/blob/experimental/m5-ble-muse/firmware/m5stick-plus2/orb_worker.h
- orb_world_device.h: https://github.com/gat45/muse-spyke-orbe/blob/experimental/m5-ble-muse/firmware/m5stick-plus2/orb_world_device.h
- Suite ORBE: https://github.com/gat45/muse-spyke-orbe/blob/experimental/m5-ble-muse/tests/host.sh
- SDK officiel: https://github.com/facebookincubator/muse-gadget-sdk
- SDK épinglé: https://github.com/facebookincubator/muse-gadget-sdk/tree/5e011153dca517d7f75ac530ab868f083f38880d
- esp32/README.md: https://github.com/facebookincubator/muse-gadget-sdk/blob/5e011153dca517d7f75ac530ab868f083f38880d/esp32/README.md
- esp32/AGENTS.md: https://github.com/facebookincubator/muse-gadget-sdk/blob/5e011153dca517d7f75ac530ab868f083f38880d/esp32/AGENTS.md
- protocols/README.md: https://github.com/facebookincubator/muse-gadget-sdk/blob/5e011153dca517d7f75ac530ab868f083f38880d/protocols/README.md
- protocols/mgcommands.h: https://github.com/facebookincubator/muse-gadget-sdk/blob/5e011153dca517d7f75ac530ab868f083f38880d/protocols/mgcommands.h
- esp32/components/muse_gadget_ble/README.md: https://github.com/facebookincubator/muse-gadget-sdk/blob/5e011153dca517d7f75ac530ab868f083f38880d/esp32/components/muse_gadget_ble/README.md
- esp32/components/muse_gadget_ble/Kconfig: https://github.com/facebookincubator/muse-gadget-sdk/blob/5e011153dca517d7f75ac530ab868f083f38880d/esp32/components/muse_gadget_ble/Kconfig
- esp32/components/muse_gadget_ble/mg_proto.c: https://github.com/facebookincubator/muse-gadget-sdk/blob/5e011153dca517d7f75ac530ab868f083f38880d/esp32/components/muse_gadget_ble/mg_proto.c
- esp32/components/muse_gadget_ble/mg_voice.c: https://github.com/facebookincubator/muse-gadget-sdk/blob/5e011153dca517d7f75ac530ab868f083f38880d/esp32/components/muse_gadget_ble/mg_voice.c
- esp32/components/muse_gadget_ble/mg_ble.c: https://github.com/facebookincubator/muse-gadget-sdk/blob/5e011153dca517d7f75ac530ab868f083f38880d/esp32/components/muse_gadget_ble/mg_ble.c
- esp32/components/muse_gadget_ble/mg_play.c: https://github.com/facebookincubator/muse-gadget-sdk/blob/5e011153dca517d7f75ac530ab868f083f38880d/esp32/components/muse_gadget_ble/mg_play.c
- esp32/components/muse_gadget_ble/mg_session.c: https://github.com/facebookincubator/muse-gadget-sdk/blob/5e011153dca517d7f75ac530ab868f083f38880d/esp32/components/muse_gadget_ble/mg_session.c
- esp32/main/mg_glue.c: https://github.com/facebookincubator/muse-gadget-sdk/blob/5e011153dca517d7f75ac530ab868f083f38880d/esp32/main/mg_glue.c
- esp32/components/muse/muse_voice.c: https://github.com/facebookincubator/muse-gadget-sdk/blob/5e011153dca517d7f75ac530ab868f083f38880d/esp32/components/muse/muse_voice.c
- esp32/components/muse/muse_call.c: https://github.com/facebookincubator/muse-gadget-sdk/blob/5e011153dca517d7f75ac530ab868f083f38880d/esp32/components/muse/muse_call.c
- esp32/devices/sdkconfig.muse-m5stack-stickc-plus2: https://github.com/facebookincubator/muse-gadget-sdk/blob/5e011153dca517d7f75ac530ab868f083f38880d/esp32/devices/sdkconfig.muse-m5stack-stickc-plus2
- esp32/devices/sdkconfig.muse-waveshare-c6-18-ble: https://github.com/facebookincubator/muse-gadget-sdk/blob/5e011153dca517d7f75ac530ab868f083f38880d/esp32/devices/sdkconfig.muse-waveshare-c6-18-ble
- esp32/devices/sdkconfig.muse-waveshare-s3-175c-gadget: https://github.com/facebookincubator/muse-gadget-sdk/blob/5e011153dca517d7f75ac530ab868f083f38880d/esp32/devices/sdkconfig.muse-waveshare-s3-175c-gadget
- esp32/partitions_muse_8mb.csv: https://github.com/facebookincubator/muse-gadget-sdk/blob/5e011153dca517d7f75ac530ab868f083f38880d/esp32/partitions_muse_8mb.csv
- esp32/tools/mg_ble_client.py: https://github.com/facebookincubator/muse-gadget-sdk/blob/5e011153dca517d7f75ac530ab868f083f38880d/esp32/tools/mg_ble_client.py
- esp32/cmake/validate_config.cmake: https://github.com/facebookincubator/muse-gadget-sdk/blob/5e011153dca517d7f75ac530ab868f083f38880d/esp32/cmake/validate_config.cmake
- esp32/tests/test_mg_ble.py: https://github.com/facebookincubator/muse-gadget-sdk/blob/5e011153dca517d7f75ac530ab868f083f38880d/esp32/tests/test_mg_ble.py
- esp32/tests/test_mg_session.py: https://github.com/facebookincubator/muse-gadget-sdk/blob/5e011153dca517d7f75ac530ab868f083f38880d/esp32/tests/test_mg_session.py
- esp32/tests/test_mg_codecs.py: https://github.com/facebookincubator/muse-gadget-sdk/blob/5e011153dca517d7f75ac530ab868f083f38880d/esp32/tests/test_mg_codecs.py
- esp32/tests/test_mg_play.py: https://github.com/facebookincubator/muse-gadget-sdk/blob/5e011153dca517d7f75ac530ab868f083f38880d/esp32/tests/test_mg_play.py
- esp32/tests/test_mg_linkpol.py: https://github.com/facebookincubator/muse-gadget-sdk/blob/5e011153dca517d7f75ac530ab868f083f38880d/esp32/tests/test_mg_linkpol.py
- esp32/tests/test_muse_call_backstop.py: https://github.com/facebookincubator/muse-gadget-sdk/blob/5e011153dca517d7f75ac530ab868f083f38880d/esp32/tests/test_muse_call_backstop.py
- ESP-IDF Kconfig ESP32: https://docs.espressif.com/projects/esp-idf/en/v6.0.1/esp32/api-reference/kconfig-reference.html
- FAQ Espressif Wi-Fi/Bluetooth: https://github.com/espressif/esp-faq/blob/master/docs/en/software-framework/wifi.rst
- cJSON utilisé en test: https://github.com/DaveGamble/cJSON/tree/v1.7.19
- API forks: https://api.github.com/repos/facebookincubator/muse-gadget-sdk/forks?per_page=100&sort=newest
- Seeed-Projects/seeedstudio-muse-gadget-sdk: https://github.com/Seeed-Projects/seeedstudio-muse-gadget-sdk
- bowwowxx/bowwow-muse-ai-stick: https://github.com/bowwowxx/bowwow-muse-ai-stick
- RaxLinOrg/muse-gadget: https://github.com/RaxLinOrg/muse-gadget
- macky-droid/muse-gadget-sdk: https://github.com/macky-droid/muse-gadget-sdk
- dan1t0/muse-esp32-unchained: https://github.com/dan1t0/muse-esp32-unchained
- samyeei/Muse-charm-mosaico: https://github.com/samyeei/Muse-charm-mosaico
- exrector/muse-gadget-ios: https://github.com/exrector/muse-gadget-ios

Le CSV permet de reconstruire les URL de chacun des 100 forks via https://github.com/ suivi du champ repo. Le contrôle ne couvre pas tous les forks existants.
