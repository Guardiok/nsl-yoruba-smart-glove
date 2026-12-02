#pragma once
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include <math.h>
#include "Config.h"

namespace glove {
static const char* const AxisNames[cfg::Axes]={
 "Qw","Qx","Qy","Qz","GYRx","GYRy","GYRz","ACCx","ACCy","ACCz",
 "ACCx_body","ACCy_body","ACCz_body","ACCx_world","ACCy_world","ACCz_world"
};
inline bool configureAxisMap(const char* text,uint8_t* out) {
 if(!text||!out||strlen(text)>=384)return false;
 char names[384];strcpy(names,text);char* save=nullptr;size_t count=0;uint32_t seen=0;
 for(char* item=strtok_r(names,"+",&save);item;item=strtok_r(nullptr,"+",&save)) {
  while(*item==' ')++item;
  char* end=item+strlen(item);while(end>item&&end[-1]==' ')*--end='\0';
  size_t found=cfg::Axes;
  for(size_t j=0;j<cfg::Axes;++j)if(strcmp(item,AxisNames[j])==0){found=j;break;}
  if(found==cfg::Axes||count>=cfg::Axes||(seen&(1UL<<found)))return false;
  out[count++]=uint8_t(found);seen|=1UL<<found;
 }
 return count==cfg::Axes&&seen==0xFFFFUL;
}
inline uint32_t hashFloats(const float* values,size_t count) {
 uint32_t hash=2166136261UL;
 for(size_t i=0;i<count;++i) {
  uint32_t bits=0;memcpy(&bits,values+i,sizeof bits);
  for(unsigned byte=0;byte<4;++byte){hash^=(bits>>(8*byte))&0xFFU;hash*=16777619UL;}
 }
 return hash;
}
struct Ranking {int best=-1;float top=0,second=0;bool valid=false;};
inline Ranking rankScores(const float* scores,size_t count) {
 Ranking r;if(!scores||count!=cfg::Labels)return r;
 for(size_t i=0;i<count;++i)if(!isfinite(scores[i])||scores[i]<0||scores[i]>1)return r;
 r.best=0;r.top=scores[0];r.second=-1;
 for(size_t i=1;i<count;++i) {
  if(scores[i]>r.top){r.second=r.top;r.top=scores[i];r.best=int(i);}
  else if(scores[i]>r.second)r.second=scores[i];
 }
 if(r.second<0)r.second=0;
 r.valid=true;return r;
}
}
