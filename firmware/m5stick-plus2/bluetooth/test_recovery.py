"""Replay generated route selection and link loss using mocked radio events."""
import subprocess, sys, tempfile
from pathlib import Path
m=Path(sys.argv[1])/"components/muse"
a=(m/"headset.c").read_text()
h=(m/"plus2_hfp.c").read_text()
def section(src,start,end):
    pos=src.index(start)
    return src[pos:src.index(end,pos)]
src=r"""
#include <stdint.h>
#include <stdbool.h>
#include <assert.h>
#include <stdatomic.h>
#include <string.h>
#include "retry.h"
typedef uint8_t esp_bd_addr_t[6];
typedef int esp_err_t;
enum {ROUTE_LOCAL,ROUTE_HFP,ROUTE_MUSIC};
enum {ESP_OK=0,ESP_BT_STATUS_SUCCESS=0,ESP_A2D_CONNECTION_STATE_DISCONNECTED=0,
 ESP_A2D_CONNECTION_STATE_CONNECTED=2,ESP_A2D_DISC_RSN_ABNORMAL=1,
 ESP_A2D_MEDIA_CTRL_ACK_SUCCESS=0,ESP_A2D_MEDIA_CTRL_CHECK_SRC_RDY=1};
#define ESP_LOGI(...)
#define ESP_LOGW(...)
#define ESP_ERROR_CHECK_WITHOUT_ABORT(...)
#define esp_a2d_source_connect(...) 0
#define esp_a2d_media_ctrl(...) 0
#define esp_bt_gap_get_bond_device_num() 0
#define esp_bt_gap_get_bond_device_list(...) 0
#define esp_bt_gap_start_discovery(...) 0
#define plus2_hfp_stats()
#define plus2_hfp_busy() false
#define observe(...)
static atomic_uint format;
static int calls;
#define plus2_hfp_select(peer) calls++
#define plus2_hfp_cancel()
#define begin_stream() (format=1)
#define headset_stop() (format=0)
"""
src+=section(h,"static atomic_uint route;","static atomic_bool enabled")
src+=section(a,"enum { READY","static void post(")
src+=section(a,"static void silence(","static void begin_stream(")
src+=section(a,"static bool restore_route;","static void radio_task(")
src+=r"""
int main(void) {
    ready=true;
    Event item={.kind=FOUND,.addr={7}}, end={.kind=SCAN_END};
    Event connect={.kind=LINK,.a=2,.addr={7}}, lost={.kind=LINK,.b=1,.addr={7}};
    command('s',0);
    handle(&item,0);
    strcpy(item.name,"known");
    handle(&item,0);
    handle(&end,0);
    assert(count==1);
    for(int k=1;k<=2;k++) {
        command('0',0); handle(&connect,0);
        command(k==1?'h':'p',0);
        assert(plus2_route_get()==k);
        handle(&lost,1);
        assert(!linked && retry.at && plus2_route_get()==k);
        service(retry.at);
        assert(dialing);
        handle(&connect,3000000);
        assert(linked && (k==1 ? calls==2 : play));
        command('x',4000000);
        handle(&lost,5000000);
        assert(!retry.at && !selected && !plus2_route_get());
    }
    command('0',0); handle(&connect,0); command('h',0);
    /* FOREIGN */
    handle(&lost,1);
    for(int i=1;i<=3;i++){
        assert(retry.at && retry.attempts==i);
        service(retry.at); handle(&lost,10000000*i);
    }
    assert(!selected && !retry.at && plus2_route_get()==ROUTE_HFP);
}
"""
if "if(!selected || memcmp(target,e->addr" in a:
    src=src.replace("/* FOREIGN */", """
    Event foreign={.kind=AUTH,.addr={99},.a=1};
    handle(&foreign,0);
    assert(selected && linked);
    started=true;
    foreign.kind=AUDIO; foreign.a=0;
    handle(&foreign,0);
    assert(started && selected && linked);
    """)
with tempfile.TemporaryDirectory() as work:
    exe=Path(work)/'recovery'
    subprocess.run(['gcc','-O2','-fsanitize=undefined','-fno-sanitize-recover=all',
                    '-I',m,'-x','c','-','-o',exe],input=src,text=True,check=True)
    subprocess.run([exe],check=True)
    print("Unnamed device, HFP and A2DP reconnect, explicit cancel, retry exhaustion OK")
