"""M4.6: let Muse negotiate before allocating SCO radio slots."""
from pathlib import Path
import sys

m = Path(sys.argv[1]) / "components/muse"


def edit(old, new):
    global s
    if s.count(old) != 1:
        raise ValueError(old)
    s = s.replace(old, new)


p = m / "headset.c"
s = p.read_text()
edit("        e.kind = AUTH;", """        e.kind = AUTH;
        memcpy(e.addr,p->auth_cmpl.bda,sizeof e.addr);""")
edit("        e.kind = AUDIO;", """        e.kind = AUDIO;
        memcpy(e.addr,p->audio_stat.remote_bda,sizeof e.addr);""")
for kind in ("AUTH", "AUDIO"):
    label = "    case " + kind + ":"
    edit(label, label + "\n        if(!selected || memcmp(target,e->addr,sizeof target)) break;")
# The radio task handles silence after checking the peer address.
edit("        if (!e.a) headset_stop();", "")
edit("        if (e.a == ESP_A2D_CONNECTION_STATE_DISCONNECTED)\n            headset_stop();", "")
edit("static bool starting;", "static bool starting;\nstatic atomic_bool radio_failed;")
edit("observe(5, false, false, true);", "radio_failed=true; observe(5, false, false, true);")
edit('ESP_LOGE(TAG, "event queue unavailable");', 'radio_failed=true; ESP_LOGE(TAG, "event queue unavailable");')
edit("    if(!starting &&", """    // Controller init is not reentrant after partial initialization.
    if(radio_failed) { ESP_LOGE(TAG,"radio init failed; restart required"); return; }
    if(!starting &&""")
p.write_text(s)

p = m / "plus2_hfp.h"
p.write_text(p.read_text() + "\nvoid plus2_live(void);\nbool plus2_playable(void);\n")
p = m / "plus2_hfp.c"
s = p.read_text()
edit("static atomic_uint start_ms, sco_ms;", """static atomic_uint start_ms;
static atomic_bool live, dropped;
static unsigned attempts;
static int64_t next_try;
void plus2_live(void) { if(requested) live=true; }
bool plus2_playable(void) { return !requested || (live && rate && slc && enabled); }""")
edit("        start_ms=sco_ms=0;", "        start_ms=0;")
edit("                sco_ms=key_ms();\n                start_ms=sco_ms;", "                start_ms=key_ms();")
edit("if((!requested && (!sco_ms || key_ms()-sco_ms>=1500)) || !slc || !enabled ||",
     "if(!requested || !live || !slc || !enabled ||")
edit("        if(s==ESP_HF_AUDIO_STATE_DISCONNECTED) { rate=0; capture=false; }", """
        if(memcmp(p->audio_stat.remote_addr,peer,sizeof peer)) break;
        if(s==ESP_HF_AUDIO_STATE_DISCONNECTED) {
            if(rate && requested && live) dropped=true;
            rate=0;
            capture=false;
            flush=true;
        }""")
edit("            rate=0;\n            enabled=false;", """            rate=0;
            capture=false;
            dropped=false;
            flush=true;
            enabled=false;""")
edit("    if(enabled || requested || slc) return;", "    if(enabled || slc) return;")
edit("    stop_key=false;", "    stop_key=false;\n    live=false;\n    dropped=false;")
edit("        sco_ms=0;\n        if(requested && slc)", "        if(requested && slc)")
a = s.index("    if(!requested && sco_ms")
z = s.index("bool plus2_hfp_read", a)
s = s[:a] + """    int64_t now=esp_timer_get_time();
    if(!requested || !live || !enabled || !slc) {
        if(pending && slc) {
            esp_hf_ag_ciev_report(peer,ESP_HF_IND_TYPE_CALL,0);
            if(rate) esp_hf_ag_audio_disconnect(peer);
        }
        pending=false;
        if(!requested) attempts=0;
        return;
    }
    if(!pending) {
        pending=true;
        next_try=since=now;
        esp_hf_ag_ciev_report(peer,ESP_HF_IND_TYPE_CALL,1);
        attempts=0;
    }
    if(rate) return;
    if(atomic_exchange(&dropped,false)) next_try=since=now;
    if(now-since>=8000000) {
        stop_key=true;
        return;
    }
    // One initial request, then at most three retries across this SLC.
    if(attempts<4 && now>=next_try) {
        attempts++;
        next_try=now+1500000;
        esp_err_t e=esp_hf_ag_audio_connect(peer);
        ESP_LOGI(TAG,"SCO attempt=%u %s",attempts,esp_err_to_name(e));
    }
}

""" + s[z:]
edit("static bool pending, closing;", "static bool pending;")
p.write_text(s)

p = m / "muse_voice.c"
s = p.read_text()
edit("                c.live = true;", """                c.live = true;
                if(!ptt) plus2_live();""")
edit("        if (!c.hung_up && !(ptt && (c.held || c.release_until))) {",
     "        if (plus2_playable() && !c.hung_up && !(ptt && (c.held || c.release_until))) {")
edit("    while (!ended) {", """    int64_t setup_deadline=esp_timer_get_time()+30000000LL;
    while (!ended) {
        if(!ptt && !c.live && !c.hung_up && esp_timer_get_time()>setup_deadline) {
            ESP_LOGW(TAG,"Muse setup timeout");
            c.hung_up=true;
        }""")
p.write_text(s)

p = m / "muse_audio.c"
s = p.read_text()
edit("    if (!s_chain || !frames) {", """    // The buzzer equalizer is inappropriate for a headset.
    if (plus2_hfp_busy() || !s_chain || !frames) {""")
p.write_text(s)

p = m / "muse_voice_call.cpp"
s = p.read_text()
edit("    if (audible) {\n        if (!s_ptt)", """    if (audible) {
        if(s_format==audio_format::unknown) ESP_LOGI(TAG,"Muse audible PCM received");
        if (!s_ptt)""")
p.write_text(s)
