"""Only numeric telemetry and fixed states may appear in the call log."""
from monitor import filtered_event

for expected in (
    "vc_up samples=13000 peak=800 above256=520 sent=12 failed=0",
    "vc_down heard=1 responses=2 audio=88 audible=44 queued=42",
    "server error: code session_dead, type failed",
    "ended: CALL ENDED: ALL QUIET after 42.2s; 4 audio frames played, 0 dropped, 0 bad audio, 0 bad lines, 0 long lines skipped",
    "input held",
    "response done: completed",
):
    assert filtered_event("call private-id " + expected + " private-suffix") == expected
assert filtered_event("transcript: private-text") is None
assert filtered_event("server error: code private message with speech, type failed") is None
print("Call telemetry filter OK")
