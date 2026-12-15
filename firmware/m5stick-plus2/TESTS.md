# M5StickC Plus2 et Muse sur iPhone

Essais du 15 décembre 2026 avec ESP-IDF 6.0.3 et le [SDK Muse](https://github.com/facebookincubator/muse-gadget-sdk/tree/5e011153dca517d7f75ac530ab868f083f38880d/esp32). Même carte ESP32, flash 8 Mo, PSRAM 2 Mo. Images relues après écriture. L’utilisateur a constaté le même échec immédiat dans Muse à chaque essai.

| Tag | Variante | RAM interne libre au démarrage (octets) | PSRAM libre (octets) | AP au premier scan |
|---|---|---:|---:|---:|
| plus2/test-A | SDK officiel sans Orbe | 39 035 | 875 284 | 0 |
| plus2/test-B | Orbe, 8 tampons TX, seuil interne 1 024 octets | 67 099 | 787 936 | 0 |
| plus2/test-C | B avec traces BLE/DMA et scan actif 30–180 ms par canal | 66 887 | 788 272 | 0 |

La réinitialisation de l’appairage en B était manuelle. L’échec existe déjà en A. Plusieurs paramètres changent entre A et B, ce qui empêche d’attribuer le gain de mémoire à un seul changement.

En C, la liaison dure 269 ms. MTU 23, aucun événement MTU, aucun abonnement et aucune lecture ou écriture dans les compteurs Link. Motif NimBLE 531 (0x213, fin demandée par le pair). Mémoire DMA libre identique aux deux relevés, 49 767 octets, plus grand bloc 47 104. Ces compteurs ne couvrent pas toute la découverte GATT. Ils ne donnent pas la raison de la décision côté téléphone.

## Portages

Sur 772 branches par défaut de forks publics examinées, 770 reprennent un pilote Plus2 et un profil Plus2 présents dans l’historique officiel. Deux n’ont pas ces fichiers. Pour les chemins communs, 8 serveurs BLE, 15 gestionnaires Wi-Fi et un fichier d’appairage diffèrent de cet historique. La comparaison porte sur les chemins examinés, sans validation matérielle des forks.

- [EvenG2 Hub](https://github.com/GOB52/EvenG2-Muse-Hub-M5/blob/1544f10196fdfdfae9f91577bae8534f93396459/hub/sdkconfig.hub-cplus2) active CONFIG_MUSE_HATCH_COMPACT_BUFFERS pour réduire les tampons vocaux sur 2 Mo. Le problème décrit arrive en session de chat. Aucun effet établi sur le premier contact BLE.
- [M5Stack UserDemo](https://github.com/m5stack/M5StickCPlus2-UserDemo/blob/ffbf214436/src/test/test_wifi.cpp) passe en station et déconnecte avant le scan. [Arduino ESP32 2.0.7](https://github.com/espressif/arduino-esp32/blob/2.0.7/libraries/WiFi/src/WiFiScan.cpp) utilise esp_wifi_scan_start en mode non bloquant avec 100–300 ms par canal par défaut. Muse utilise le même appel en mode bloquant.
- Le scan général C finit en 119 ms. Vérifier la chronologie de app_wifi_nap, esp_wifi_disconnect et WIFI_EVENT_SCAN_DONE avant de conclure à une interruption. Comparer avec un scan isolé devant un point d’accès 2,4 GHz connu. Pour BLE, relever la découverte des services et caractéristiques avec un client GATT indépendant sur le même iPhone avant de modifier les paramètres de sécurité.
