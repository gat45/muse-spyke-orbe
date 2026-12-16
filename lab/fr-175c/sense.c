#include "../../firmware/esp32s3/avatar/cortex.h"
static Orb body;
void reset_body(void) {memset(&body,0,sizeof body);}
void observe(float *u,float *out){
    orb_step(&body,u);
    OrbNet *n=&body.net[body.large];
    memcpy(out,n->rates,11*sizeof(float));
    memcpy(out+11,n->pred,4*sizeof(float));
}
