#pragma once
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include <math.h>
#include "Config.h"
namespace glove {
struct WindowInfo {uint64_t firstUs=0,lastUs=0,frameId=0;uint32_t faults=0;};
// One-shot, not a rolling window. Firmware must hold dataMux on every operation.
// It freezes at the FIRST complete post-request window, even if inference waits.
// A transport/timing failure aborts this request; it does not invent/resample data.
class WindowBuffer {
 float rows[cfg::Samples][cfg::Axes]{};
 uint64_t stamps[cfg::Samples]{};
 size_t count=0;uint8_t settling=cfg::SettleFrames;
 uint64_t previousUs=0,sequence=0;uint32_t errors=0;
 bool armed=false,complete=false,bad=false;
 public:
 void reset(){count=0;settling=cfg::SettleFrames;previousUs=0;armed=complete=bad=false;}
 void arm(){reset();armed=true;}
 bool push(const float* row,uint64_t timeUs,bool valid,uint32_t pendingTicks=1) {
  if(!armed)return false;
  bool ok=valid&&row&&pendingTicks==1;
  if(previousUs&&(timeUs<=previousUs||timeUs-previousUs<cfg::SampleUs/2||timeUs-previousUs>cfg::SampleUs+cfg::SampleUs/2))ok=false;
  previousUs=timeUs;
  if(row)for(size_t j=0;j<cfg::Axes;++j)if(!isfinite(row[j]))ok=false;
  if(!ok){++errors;bad=true;armed=false;return false;}
  if(settling){--settling;return false;}
  memcpy(rows[count],row,sizeof rows[count]);stamps[count]=timeUs;++count;++sequence;
  if(count==cfg::Samples){armed=false;complete=true;}
  return true;
 }
 bool copy(float* out,uint32_t* offsets,WindowInfo& info,uint64_t=0,size_t=1) const {
  if(!out||!complete||bad||count!=cfg::Samples)return false;
  memcpy(out,rows,sizeof rows);
  if(offsets)for(size_t i=0;i<count;++i)offsets[i]=uint32_t(stamps[i]-stamps[0]);
  info.firstUs=stamps[0];info.lastUs=stamps[count-1];info.frameId=sequence;info.faults=errors;return true;
 }
 bool failed() const{return bad;}
 bool collecting() const{return armed;}
 size_t size() const{return count;}
 uint64_t frameId() const{return sequence;}
 uint32_t faults() const{return errors;}
};
}
