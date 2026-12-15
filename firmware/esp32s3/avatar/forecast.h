#pragma once
#include "cortex.h"

// Predict next resource levels from the previous window. Score before training.
typedef struct {
    float w[3][19], x[19], prev[3], next[3], loss[3], hold[3];
    unsigned ready, samples;
} OrbForecast;

static inline void forecast_step(OrbForecast *f,const float pose[4],
                                 const float rates[11],const float now[3]) {
    float norm=.02f;
    for(int i=0;i<19;i++) norm+=f->x[i]*f->x[i];
    if(f->ready) {
        for(int j=0;j<3;j++) {
            float e=now[j]-f->next[j], d=now[j]-f->prev[j];
            f->loss[j]+=e*e;
            f->hold[j]+=d*d;
            for(int i=0;i<19;i++) f->w[j][i]+=.12f*e*f->x[i]/norm;
        }
        f->samples++;
    }
    f->x[0]=.1f;
    memcpy(f->x+1,rates,11*sizeof(float));
    memcpy(f->x+12,pose,4*sizeof(float));
    for(int j=0;j<3;j++) f->x[16+j]=f->ready ? now[j]-f->prev[j] : 0;
    for(int j=0;j<3;j++) {
        float change=0;
        for(int i=0;i<19;i++) change+=f->w[j][i]*f->x[i];
        f->next[j]=orb_clip(now[j]+change);
        f->prev[j]=now[j];
    }
    f->ready=1;
}
