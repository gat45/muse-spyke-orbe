#define main baseline
#include "wiki.c"
#undef main
int main(int argc,char**argv){
 char url[512];WikiHit h[3]; WikiBuffer b={0};
 if(argc>1){if(!make_url(url,argv[1]))return 1; puts(url);return 0;}
 char s[512];size_t n;while((n=fread(s,1,sizeof s,stdin)))append_data(&b,s,n);
 if(b.used && strstr(b.data,"pages")){char x[2048];return wiki_excerpt(&b,200,13031273,x,sizeof x)||strncmp(x,"ESP32",5);}
 int k=decode(&b,200,h);printf("%zu bytes overflow=%d hits=%d\n",b.used,b.overflow,k);
 for(int i=0;i<k;i++)printf("%s %s\n",h[i].title,h[i].url);
 return k<0;
}
