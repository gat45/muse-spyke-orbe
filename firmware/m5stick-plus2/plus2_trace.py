"""Call telemetry. Only numeric counters, never audio, text, or identifiers."""
from pathlib import Path
import sys

m = Path(sys.argv[1]) / "components/muse"


def edit(old, new):
    global s
    if s.count(old) != 1:
        raise ValueError(old)
    s = s.replace(old, new)


p = m / "muse_voice_call.cpp"
s = p.read_text()
anchor = "static uint32_t s_bad_lines, s_bad_audio, s_dropped_audio, s_frames_out;"
edit(anchor, anchor + """
// All fields below are owned by the session task.
static struct {
    unsigned mic, peak, voiced, appends, failed, heard, responses, audio, audible;
    int64_t next;
} diag;
static void diag_report(void) {
    ESP_LOGI(TAG,"vc_up samples=%u peak=%u above256=%u sent=%u failed=%u",
        diag.mic,diag.peak,diag.voiced,diag.appends,diag.failed);
    ESP_LOGI(TAG,"vc_down heard=%u responses=%u audio=%u audible=%u queued=%u",
        diag.heard,diag.responses,diag.audio,diag.audible,(unsigned)s_frames_out);
}
""")
edit("    s_bad_lines = s_bad_audio = s_dropped_audio = s_frames_out = 0;",
     "    diag = {};\n    s_bad_lines = s_bad_audio = s_dropped_audio = s_frames_out = 0;")
edit('        ESP_LOGI(TAG, "call %s ended:', '        diag_report();\n        ESP_LOGI(TAG, "call %s ended:')
edit("        play(ev, now);", "        diag.audio++;\n        play(ev, now);")
edit("    if (!s_ptt && !muse_vc_hands_free_audio", """    if(audible) diag.audible++;
    if (!s_ptt && !muse_vc_hands_free_audio""")
edit("        if (heard[0]) emit(MUSE_VOICE_CALL_EV_HEARD, heard);",
     "        if (heard[0]) { diag.heard++; emit(MUSE_VOICE_CALL_EV_HEARD, heard); }")
edit("        drop_caption_prefix(s_caption_read);\n        s_caption_response = s_caption_size;",
     "        diag.responses++;\n        drop_caption_prefix(s_caption_read);\n        s_caption_response = s_caption_size;")
i = s.index("    if (s_ptt && s_call.state == MUSE_VC_LIVE && !s_call.held && s_media_id)")
prefix, s = s[:i], s[i:]
edit("        s_mic_off += muse_vc_uplink_push(&s_up, s_mic + s_mic_off, s_mic_len - s_mic_off, s_append, &len);",
     """        size_t first=s_mic_off;
        s_mic_off += muse_vc_uplink_push(&s_up, s_mic + s_mic_off, s_mic_len - s_mic_off, s_append, &len);
        for(size_t j=first;j<s_mic_off;j++) {
            int v=s_mic[j];
            unsigned mag=v<0 ? -v : v;
            if(mag>diag.peak) diag.peak=mag;
            diag.voiced+=mag>256;
            diag.mic++;
        }""")
edit("                return false;\n            }\n            lines++;", """                diag.failed++;
                return false;
            }
            diag.appends++;
            lines++;""")
p.write_text(prefix+"""    if(s_call.state==MUSE_VC_LIVE && now>=diag.next) {
        diag.next=now+3000000;
        diag_report();
    }
"""+s)

p = m / "muse_chat_session.cpp"
s = p.read_text()
edit("        return true;   /* the stream already ended: nothing to send it */",
     """        ESP_LOGW(TAG,"vc_stream already closed");
        return true;   /* the stream already ended: nothing to send it */""")
p.write_text(s)
