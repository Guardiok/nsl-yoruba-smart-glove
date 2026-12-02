#pragma once
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include "Config.h"
namespace glove {
struct DfPacket {uint8_t command=0;uint16_t value=0;};
inline void encodeDf(uint8_t command,uint16_t value,uint8_t* b) {
 b[0]=0x7E;b[1]=0xFF;b[2]=6;b[3]=command;b[4]=0;
 b[5]=uint8_t(value>>8);b[6]=uint8_t(value);
 const uint16_t sum=uint16_t(0-(uint16_t(b[1])+b[2]+b[3]+b[4]+b[5]+b[6]));
 b[7]=uint8_t(sum>>8);b[8]=uint8_t(sum);b[9]=0xEF;
}
class DfParser {
 uint8_t bytes[10]{};size_t count=0;
 public:
 void reset(){count=0;}
 bool push(uint8_t byte,DfPacket& p) {
  if(count==0&&byte!=0x7E)return false;
  bytes[count++]=byte;if(count<10)return false;
  const uint16_t sum=uint16_t(0-(uint16_t(bytes[1])+bytes[2]+bytes[3]+bytes[4]+bytes[5]+bytes[6]));
  if(bytes[0]==0x7E&&bytes[1]==0xFF&&bytes[2]==6&&bytes[9]==0xEF&&bytes[7]==uint8_t(sum>>8)&&bytes[8]==uint8_t(sum)) {
   p.command=bytes[3];p.value=(uint16_t(bytes[5])<<8)|bytes[6];count=0;return true;
  }
  memmove(bytes,bytes+1,9);count=9;
  while(count&&bytes[0]!=0x7E){memmove(bytes,bytes+1,--count);}
  return false;
 }
};
enum class AudioEvent {Count,CardIn,CardOut,Error,PlaySent,Finished,Timeout,Stopped,NoResponse,StandbySent};
using AudioCallback=void(*)(AudioEvent,uint16_t,uint32_t);
// No FIFO of speech, no repeated-label latch, no busy-player rejection.
// The newest deliberate request replaces an older pending/playing request.
// SD-count replies are diagnostics, not a prerequisite for sending playback.
// Command transmission is NOT a measurement/proof of audible onset or correctness.
template<class Transport> class AudioPlayer {
 Transport& io;AudioCallback callback;DfParser parser;
 bool armed=cfg::AudioAtBoot,playing=false,sent=false,initialising=false,softReset=false;
 bool haveTx=false,urgentStop=false,standbyPending=false,standby=false,volumePending=false,noReplyReported=false;
 uint8_t initStep=0,volumeLevel=cfg::InitialVolume;
 int fileCount=-1;uint16_t pendingTrack=0,activeTrack=0;
 uint32_t activeTag=0,pendingTag=0,initAt=0,lastTx=0,queuedAt=0,playAt=0;
 void event(AudioEvent e,uint16_t value=0,uint32_t tag=0){if(callback)callback(e,value,tag);}
 void onPacket(const DfPacket& p,uint32_t now) {
  if(p.command==0x48){fileCount=p.value;event(AudioEvent::Count,p.value);}
  else if(p.command==0x3A&&(p.value&2)){fileCount=-1;event(AudioEvent::CardIn,p.value);}
  else if(p.command==0x3B&&(p.value&2)){fileCount=0;stop(now);event(AudioEvent::CardOut,p.value);}
  else if(p.command==0x40){event(AudioEvent::Error,p.value,activeTag);}
  else if(p.command==0x3D&&sent&&uint32_t(now-playAt)>=200) {
   const uint32_t tag=activeTag;playing=sent=false;activeTrack=0;activeTag=0;event(AudioEvent::Finished,p.value,tag);
  }
 }
 public:
 explicit AudioPlayer(Transport& t,AudioCallback cb=nullptr):io(t),callback(cb){}
 void begin(uint32_t now,bool resetModule=false) {
  armed=cfg::AudioAtBoot;playing=sent=false;initialising=true;softReset=resetModule;
  haveTx=urgentStop=standbyPending=standby=volumePending=noReplyReported=false;
  initStep=0;initAt=now;fileCount=-1;pendingTrack=activeTrack=0;activeTag=pendingTag=0;parser.reset();
 }
 bool ready() const{return !initialising&&!standby&&!standbyPending;}
 bool enabled() const{return armed;}
 bool busy() const{return playing||pendingTrack!=0;}
 int files() const{return fileCount;}
 uint8_t volume() const{return volumeLevel;}
 bool initialisingNow() const{return initialising;}
 bool standbySent() const{return standby&&!standbyPending&&!urgentStop;}
 bool enable(bool on,uint32_t now){armed=on;if(!on)stop(now);return true;}
 void stop(uint32_t) {
  const uint32_t tag=activeTag;const bool had=busy();
  pendingTrack=activeTrack=0;pendingTag=activeTag=0;playing=sent=false;urgentStop=true;
  if(had)event(AudioEvent::Stopped,0,tag);
 }
 bool setVolume(unsigned v){if(v>cfg::MaxVolume)return false;volumeLevel=uint8_t(v);volumePending=true;return true;}
 bool play(uint16_t track,uint32_t tag,uint32_t now) {
  if(!armed||!ready()||track==0||track>35)return false;
  if(playing||sent)urgentStop=true;
  // A single latest request, not a queue: overwrite any unsent old token.
  pendingTrack=track;pendingTag=tag;queuedAt=now;playing=sent=false;return true;
 }
 void requestStandby(uint32_t now){stop(now);armed=false;initialising=false;volumePending=false;standbyPending=true;}
 void tick(uint32_t now) {
  DfPacket p;unsigned consumed=0;
  while(io.available()&&consumed++<128){const int c=io.read();if(c>=0&&parser.push(uint8_t(c),p))onPacket(p,now);}
  if(!initialising&&fileCount<0&&!noReplyReported&&uint32_t(now-initAt)>=6500) {
   noReplyReported=true;event(AudioEvent::NoResponse);
  }
  if(pendingTrack&&uint32_t(now-queuedAt)>cfg::PendingPlayTimeoutMs) {
   const uint32_t tag=pendingTag;pendingTrack=0;pendingTag=0;event(AudioEvent::Timeout,0,tag);
  }
  if(playing&&sent&&uint32_t(now-playAt)>cfg::PlaybackTimeoutMs) {
   const uint32_t tag=activeTag;stop(now);event(AudioEvent::Timeout,0,tag);
  }
  if((haveTx&&uint32_t(now-lastTx)<100)||io.availableForWrite()<10)return;
  uint8_t code=0;uint16_t value=0;uint32_t tag=0;
  if(urgentStop){code=0x16;urgentStop=false;}
  else if(standbyPending){code=0x0A;standbyPending=false;standby=true;}
  else if(initialising) {
   static const uint16_t due[5]={0,1800,2000,2200,2400};
   static const uint8_t commands[5]={0x16,0x16,0x09,0x06,0x48};
   if(uint32_t(now-initAt)<due[initStep])return;
   code=commands[initStep];if(initStep==0&&softReset)code=0x0C;
   if(initStep==2)value=2;
   if(initStep==3)value=volumeLevel;
   if(++initStep==5)initialising=false;
  } else if(volumePending&&!standby){code=0x06;value=volumeLevel;volumePending=false;}
  else if(pendingTrack&&armed&&!standby) {
   code=0x12;value=pendingTrack;tag=pendingTag;pendingTrack=0;pendingTag=0;
  } else return;
  uint8_t b[10];encodeDf(code,value,b);const size_t written=io.write(b,sizeof b);lastTx=now;haveTx=true;
  if(written!=sizeof b){pendingTrack=0;playing=sent=false;event(AudioEvent::Error,0xFFFF,tag);return;}
  if(code==0x12){activeTrack=value;activeTag=tag;playing=sent=true;playAt=now;event(AudioEvent::PlaySent,value,tag);}
  if(code==0x0A)event(AudioEvent::StandbySent);
 }
};
}
