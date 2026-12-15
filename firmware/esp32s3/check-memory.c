#include <assert.h>
#include <stdio.h>
#include "avatar/orb_memory.h"
int main(void) {
    Orb a={0}, b={0};
    OrbMemory m;
    for(int i=0;i<512;i++){
        float u[]={.5f+.45f*sinf(i*.1f),i%9==0,.2f,.4f};
        orb_step(&a,u);
        unsigned hits=0;
        for(unsigned j=0;j<25;j++) hits+=__builtin_popcount(a.fired[a.large][j]);
        assert(hits<=100+100*a.large);
    }
    orb_pack(&m,&a);
    assert(orb_restore(&b,&m));
    assert(!memcmp(a.net[a.large].w,b.net[b.large].w,sizeof(m.w)));
    assert(!b.pulse && !b.net[b.large].length);
    m.checksum++;
    assert(!orb_restore(&b,&m));
    m.w[1][1]=NAN;
    m.checksum=orb_checksum(&m);
    assert(!orb_restore(&b,&m));
    m.large=2;
    m.checksum=orb_checksum(&m);
    assert(!orb_restore(&b,&m));
    printf("memory=%zu brain=%zu OK\n",sizeof(m),sizeof(a));
}
