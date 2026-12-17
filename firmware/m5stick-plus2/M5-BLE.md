# M5-BLE — Muse without Wi-Fi (experimental, 2026-12-17)

## Build and scope
From this directory with ESP-IDF 6.0.3 activated:
```sh
python3 test_ble_profile.py
bash compare.sh M5-BLE
```
Build only, no serial access. SDK remains pinned to 5e011153dca517d7f75ac530ab868f083f38880d.
M5-BLE is based on M2 (ORBE 128x128, separate neuron task, World Model), not M4.7.
It skips the old Wi-Fi call patch, enables the original BLE audio/live-call/device-session code, preserves the board identity, 8 MB partition table and NVS layout. It does not erase pairing or flash.
The 8 MB table lacks mg_queue, so offline clip recording is deliberately disabled in this profile. Do not repartition without a separate backup and test.
NimBLE is exclusive: Shokz should pair with the phone for the first trial. Direct M5<->Shokz HFP is not supported in this profile. No claim is made about Muse's phone audio routing: check on Android.

## Protocol evidence
- [SDK BLE component](https://github.com/facebookincubator/muse-gadget-sdk/blob/5e011153dca517d7f75ac530ab868f083f38880d/esp32/components/muse_gadget_ble/README.md#live-call): the Muse app implements the conversation. Reference apps and the Python bench only simulate the peer.
- [Kconfig](https://github.com/facebookincubator/muse-gadget-sdk/blob/5e011153dca517d7f75ac530ab868f083f38880d/esp32/components/muse_gadget_ble/Kconfig): standalone prevents Wi-Fi start; device session allows the phone to relay sealed credentials and session traffic. BLE audio is experimental and may be gated in the app.
- [Protocol](https://github.com/facebookincubator/muse-gadget-sdk/blob/5e011153dca517d7f75ac530ab868f083f38880d/protocols/mgcommands.h#L649-L704): live_call 0x85; hands_free requires a feature flag and a continuous start_mic/stop_mic lifecycle. SDK device mg_proto.c deliberately does not advertise it. Do not simply flip that bit: mg_proto.c's call_mic_ignored() deliberately blocks start_mic in active calls; microphone capture, echo management, simultaneous playback, mute, disconnect and lock must be handled. Any future hands-free implementation must keep explicit user consent, token proof and local microphone indication; preserve the press gate outside an explicitly authorized call.
- [BLE only reference overlay](https://github.com/facebookincubator/muse-gadget-sdk/blob/5e011153dca517d7f75ac530ab868f083f38880d/esp32/devices/sdkconfig.muse-waveshare-c6-18-ble) and [PSRAM reference](https://github.com/facebookincubator/muse-gadget-sdk/blob/5e011153dca517d7f75ac530ab868f083f38880d/esp32/devices/sdkconfig.muse-waveshare-s3-175c-gadget): copied only relevant settings, not board identities, S3 XIP placement or C6 IRAM codec placement.
- [Espressif host stack selection](https://docs.espressif.com/projects/esp-idf/en/v6.0.1/esp32/api-reference/kconfig-reference.html): NimBLE BLE-only versus Bluedroid dual-mode (one host selection). Direct HFP plus the native Muse BLE service requires a Bluedroid port or separate radio, not just enabling both hosts.

## Focused fork check
Compared three exact filenames on seven related repository default branches against the SDK pin: mg_proto.c, mg_voice.c, sdkconfig.muse-m5stack-stickc-plus2.
- [Seeed-Projects/seeedstudio-muse-gadget-sdk](https://github.com/Seeed-Projects/seeedstudio-muse-gadget-sdk) and [bowwowxx/bowwow-muse-ai-stick](https://github.com/bowwowxx/bowwow-muse-ai-stick): all three blob SHAs identical to pin.
- [RaxLinOrg/muse-gadget](https://github.com/RaxLinOrg/muse-gadget): two BLE files differ, but same explicit non-advertisement of hands_free; Plus2 config identical.
- [macky-droid/muse-gadget-sdk](https://github.com/macky-droid/muse-gadget-sdk) and [dan1t0/muse-esp32-unchained](https://github.com/dan1t0/muse-esp32-unchained): two BLE files not retrieved; Plus2 config differs from pin but dual mode remains disabled.
- [samyeei/Muse-charm-mosaico](https://github.com/samyeei/Muse-charm-mosaico) and [exrector/muse-gadget-ios](https://github.com/exrector/muse-gadget-ios): none of the three exact paths retrieved; inconclusive.
- Upstream default branch mg_proto.c still matches pin (6f2198976859d69cd0670eddb98517ce945f83e2).
No verified ready-made Plus2 port solving BLE hands-free plus headset HFP in this sample. Not an exhaustive census of all forks.

### Expanded actual fork scan (GitHub API, newest 100)
Fetched the current first page of /repos/facebookincubator/muse-gadget-sdk/forks?per_page=100&sort=newest, then the two exact default-branch files via raw.githubusercontent.com. Git blob hashes computed from response bytes.
- mg_proto.c: 99 HTTP 200 / 1 HTTP 404; 65 match pin, 34 differ (22+5+5+2 across four other blob hashes). None contains the hands_free token in inspected source.
- Plus2 sdkconfig: 99 HTTP 200 / 1 HTTP 404; every successful file matches pin. No BLE audio/standalone or dual-mode enabling option was found.
The newest 100 are a sample, not the entire fork graph. Results only cover the two queried paths. Evidence: [CSV](ble-forks-2026-12-17.csv); reproduction: `python3 audit_ble_forks.py --pages 1`.



## Test status (not hardware validated)
- Shell syntax: PASS.
- Config validator selftest: 5/5 PASS, including rejecting wrong MTU, wrong image size, missing audio and enabling legacy Wi-Fi call.
- Profile-routing smoke test with real board config and stub Python patches: 6/6 PASS. M2 still invokes Wi-Fi call patch; M5-BLE skips it, retains World Model and M2 worker, appends standalone config.
- Actual SDK source preparation: PASS (real tarballs of pinned SDK and experimental branch; all patch scripts completed; ORBE worker present, BLE flags present).
- Existing repository host suite: PASS (`bash tests/host.sh`, exit 0, including all 24 archived image SHA checks, World Model, worker, HFP PCM and audit regression).
- Official SDK host tests on prepared tree: codecs 8/8, playback 2/2, link policy 4/4, call backstop 3/3, BLE protocol 10/10 (retry with ASAN_OPTIONS=detect_leaks=0 because sandbox ptrace blocks LeakSanitizer; leak checking is not validated). Device session test initially lacked cJSON; final retry with cJSON v1.7.19: 12/12 PASS (341.783 s), including gadget heap check. Total upstream host tests: 39/39. See [raw test result](ble-sdk-host-results-2026-12-17.txt) and [host runner](test_ble_sdk_host.sh). Host heap figures are not ESP32 RAM measurements.
- ESP-IDF build: NOT RUN (toolchain absent in this environment). Actual Kconfig resolution, linker, radio and audio remain unverified. No binary or flash.

## Acceptance sequence
1. Build, check resolved sdkconfig/image size via validator. Save current flash privately; no reset of working pairing just for testing.
2. On hardware, confirm no Wi-Fi association or Wi-Fi session; log free internal RAM, largest DMA block, PSRAM, minimum heap, and SNN timing.
3. With the phone app disconnected, run SDK Python BLE client scan, proof, ptt, playback and call simulation (one BLE central at a time; don't publish tokens or raw speech logs). Verify actual negotiated MTU, 1M PHY fallback, packets, audio drops/underruns. Simulated call state is not a real Muse response.
4. Disconnect bench; pair with actual Muse app using token-only path and user confirmation. Test push-to-talk then spoken answer; Live Call start, connecting, live, end and repeated turns, with Wi-Fi off on M5. Confirm the call is answered by service, not just screen state.
5. Connect Shokz to OnePlus, test real microphone/audio route both when starting from phone and when starting from M5. This routing depends on app/Android. If Muse routes reply to M5 by design, retain local audio or implement the next direct HFP profile.
6. Only after PTT works, implement and test continuous capture and full-duplex echo/mute/disconnect semantics. Then consider a separate Bluedroid dual-mode port if headset must connect to M5.
7. A/B same firmware and workload: RAM, largest contiguous DMA, current/energy, BLE link latency, audio jitter and SNN p95 computation time. Keep M4.7 as recovery.

LC3 16 kHz 32 kb/s uses 40 bytes per 10 ms frame (4 kB/s one way); two directions 8 kB/s payload before GATT overhead. SBC 60 kb/s is 7.5 kB/s per direction. BLE throughput is not established by these codec bitrates. Do not infer 2M PHY from S3/C6 measurements on classic ESP32.
