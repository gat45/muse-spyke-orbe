/* Prototype 1.75C. Appeler wiki_search depuis une tâche réseau après connexion Wi-Fi et synchro horaire.
   ESP-IDF: esp_http_client, mbedtls avec bundle CA, composant cJSON. Aucun envoi automatique. */
#include <stdio.h>
#include <string.h>
#include <stdbool.h>
#ifdef ESP_PLATFORM
#include "esp_http_client.h"
#include "esp_crt_bundle.h"
#include "cJSON.h"
#else
typedef struct cJSON cJSON;
extern cJSON *cJSON_ParseWithOpts(const char*,const char**,int), *cJSON_GetObjectItemCaseSensitive(const cJSON*,const char*), *cJSON_GetArrayItem(const cJSON*,int);
extern int cJSON_IsArray(const cJSON*),cJSON_GetArraySize(const cJSON*);
extern char *cJSON_GetStringValue(const cJSON*);
extern double cJSON_GetNumberValue(const cJSON*);
extern void cJSON_Delete(cJSON*);
#endif
typedef struct {char title[1021],url[96];} WikiHit;
typedef struct {char data[4097];size_t used;bool overflow;} WikiBuffer;
static bool append_data(WikiBuffer*b,const char*s,size_t n){
 if(n>4096-b->used){b->overflow=true;return false;}
 memcpy(b->data+b->used,s,n); b->used+=n;b->data[b->used]=0;return true;
}
static bool make_url(char out[512],const char*q){
 if(!q||!*q||strlen(q)>96)return false;
 strcpy(out,"https://fr.wikipedia.org/w/api.php?action=query&list=search&format=json&srlimit=3&srprop=&srsearch=");
 char*p=out+strlen(out);bool nonblank=false;
 for(;*q;q++){unsigned char c=*q;if(c<32||c==127)return false;
 if(c!=32)nonblank=true;
 snprintf(p,4,"%%%02X",(unsigned)c);p+=3;}
 return nonblank;
}

static int valid_body(const WikiBuffer*b){
 if(b->overflow||memchr(b->data,0,b->used))return 0;
 for(size_t i=0;i<b->used;i++)if(b->data[i]=='\\'){
 if(i+6<=b->used&&!memcmp(b->data+i,"\\u0000",6))return 0;
 i++;}
 return 1;
}
static int decode(const WikiBuffer*b,int status,WikiHit hits[3]){
 if(status!=200||!valid_body(b))return -1;
 cJSON*r=cJSON_ParseWithOpts(b->data,NULL,1);
 if(!r)return -1;
 #define GET cJSON_GetObjectItemCaseSensitive
 cJSON*a=GET(GET(r,"query"),"search");
 int n=cJSON_IsArray(a)&&!GET(r,"error")?cJSON_GetArraySize(a):-1;
 if(n>3)n=-1;
 for(int i=0;i<n;i++){
 cJSON*item=cJSON_GetArrayItem(a,i);
 const char*t=cJSON_GetStringValue(GET(item,"title"));
 double id=cJSON_GetNumberValue(GET(item,"pageid"));
 if(!t||!*t||strlen(t)>=sizeof hits[i].title||!(id>=1&&id<=2147483647)||id!=(int)id){n=-1;break;}
 for(const unsigned char*p=(const unsigned char*)t;*p;p++)if(*p<32||*p==127){cJSON_Delete(r);return -1;}
 strcpy(hits[i].title,t);
 snprintf(hits[i].url,96,"https://fr.wikipedia.org/?curid=%d",(int)id);}
 cJSON_Delete(r);return n;
}
#ifdef ESP_PLATFORM
static esp_err_t receive_wiki(esp_http_client_event_t*e){
 if(e->event_id==HTTP_EVENT_ON_DATA&&!append_data(e->user_data,e->data,e->data_len))return ESP_FAIL;
 return ESP_OK;
}
/* Retour -1 erreur, 0 aucun résultat, 1..3 entrées valides. Fournir un tampon dédié hors pile. */
int wiki_search(const char*q,WikiBuffer*b,WikiHit hits[3]){
 char url[512];if(!b||!hits||!make_url(url,q))return -1;
 memset(b,0,sizeof(*b));
 esp_http_client_config_t cfg={.url=url,.timeout_ms=5000,.disable_auto_redirect=true,
 .crt_bundle_attach=esp_crt_bundle_attach,.event_handler=receive_wiki,.user_data=b,
 .user_agent="SpykeOrbe/0.1 (https://github.com/gat45/muse-spyke-orbe)"};
 esp_http_client_handle_t h=esp_http_client_init(&cfg);if(!h)return -1;
 int n=-1;
 if(esp_http_client_perform(h)==ESP_OK&&esp_http_client_is_complete_data_received(h))
 n=decode(b,esp_http_client_get_status_code(h),hits);
 esp_http_client_cleanup(h);return n;
}
#else
#include <assert.h>
int main(void){
 char url[512];WikiHit h[3];WikiBuffer b={0};
 assert(make_url(url,"é &")&&strstr(url,"%C3%A9%20%26"));
 assert(!make_url(url," "));assert(!make_url(url,"x\n"));
 char large[98];memset(large,'a',97);large[97]=0;assert(!make_url(url,large));
 const char*s="{\"query\":{\"search\":[{\"title\":\"Énergie\",\"pageid\":42}]}}";
 for(;*s;s++)assert(append_data(&b,s,1));
 assert(decode(&b,200,h)==1&&!strcmp(h[0].title,"Énergie")&&strstr(h[0].url,"curid=42"));
 assert(decode(&b,429,h)==-1);
 assert(!append_data(&b,"",4097)&&decode(&b,200,h)==-1);
 const char*cases[]={"{\"query\":{\"search\":[]}}","{","{\"error\":{}}","{\"query\":{\"search\":[{}]}}","{\"query\":{\"search\":[]}}junk"};
 for(int i=0;i<5;i++){memset(&b,0,sizeof b);append_data(&b,cases[i],strlen(cases[i]));assert(decode(&b,200,h)==(i?-1:0));}
 puts("12 cas OK");return 0;
}
#endif


int wiki_excerpt(const WikiBuffer*b,int status,int id,char*out,size_t cap){
 if(!out||!cap)return -1;
 out[0]=0;
 if(status!=200||id<=0||!valid_body(b))return -1;
 char key[16];snprintf(key,sizeof key,"%d",id);
 cJSON*r=cJSON_ParseWithOpts(b->data,NULL,1);
 if(!r)return -1;
 cJSON*p=GET(GET(GET(r,"query"),"pages"),key);
 const char*t=cJSON_GetStringValue(GET(p,"extract"));
 int ok=!GET(r,"error")&&t&&*t&&strlen(t)<cap&&cJSON_GetNumberValue(GET(p,"pageid"))==id;
 if(ok)strcpy(out,t);
 cJSON_Delete(r);return ok?0:-1;
}
