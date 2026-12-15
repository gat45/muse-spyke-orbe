"""Read only selected telemetry, never store raw device messages."""
import re
import sys
import time
from connecter_muse import open_stick, read_status, describe

pattern = re.compile(
    r"orb_audio (?:mute=\d mirror=\d quiet=\d|peak=\d+ out=\d+ frames=\d+|write_failed=1)"
    r"|recorded [0-9.]+s(?: \(max\))?: rms -?[0-9.]+ dBFS, peak -?[0-9.]+ dBFS|muse reply: [0-9.]+s of audio"
    r"|"
    r"spykorbe: (?:memory (?:restored n=\d+|commit=\w+|skipped|unreadable)|ram=\d+ min=\d+ block=\d+ psram=\d+ stack=\d+|n=\d+ peak_us=\d+ pulse=\d+)"
    r"|next_us=\d+ next_ram=\d+ next_psram=\d+|channel=\d+ mse_e12=\d+ hold_e12=\d+"
    r"|disconnect reason=\d+(?: mtu=\d+ notify=\d+ ram=\d+ block=\d+)?"
    r"|orb_ble ms=\d+ interval=\d+ updates=\d+ mtu_event=\d+ sub_ever=\d+ cccd=\d+ restored=\d+ reads=\d+ writes=\d+ err=\d+"
    r"|orb_wifi ms=\d+ min=\d+ max=\d+ aps=\d+|orb_wifi nap_deferred=1"
    r"|orb_dma start=\d+ block_start=\d+ end=\d+ block_end=\d+"
    r"|[Oo]ut of memory|no memory|connect failed|turn failed|turn done|voice note: [0-9.]+s"
    r"|sent [0-9.]+s of speech|chat/stream ack|mic backlog full|turn cancelled|reply audio"
    r"|vol \d+(?: \(speaker off\))?, mic \d+ dB|playback timing: longest_write_gap_ms=\d+ empty_in_tail=\d+ write_errors=\d+"
    r"|self-test @ \d+ dB: mic L -?[0-9.]+ dBFS \(peak \d+, dc -?\d+\), R -?[0-9.]+ dBFS"
    r"|mtu=\d+ conn=\d+|subscribe notify=\d+|RX write \(\d+ bytes\)|connected conn_handle=\d+"
    r"|scan complete, \d+ APs found|free heap \d+ internal, \d+ psram"
    r"|self-test: capture \d+ Hz, playback \d+ Hz|Guru Meditation|assert failed|abort\(\)"
    r"|BLE setup task allocation failed|SDK token:\s+(?:set|missing|present|configured|none|stored|not set)\b"
    r"|pairing_client_hello|pairing_confirmed|error_pairing_unavailable|invalid stored SDK token")
with open_stick() as port:
    if "--restart" in sys.argv:
        port.rts=True
        time.sleep(.15)
        port.rts=False
    start=time.monotonic()
    while time.monotonic()-start<float(sys.argv[1]):
        line=port.readline(1600).decode(errors="ignore")
        if re.search(r"SDK token:\s+\d+ chars",line):
            print("SDK token present",flush=True)
        match=pattern.search(line)
        if match:
            print(round(time.monotonic()-start,1),match[0],flush=True)
    print(describe(read_status(port)))
