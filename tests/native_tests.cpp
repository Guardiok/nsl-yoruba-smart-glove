#include <cassert>
#include <cstdio>
#include <cstring>
#include <cmath>
#include <vector>
#include <deque>
#include <set>
#include <string>
#include <limits>
#include "Config.h"
#include "ModelContract.h"
#include "WindowBuffer.h"
#include "ButtonControl.h"
#include "Codebook.h"
#include "YorubaFontData.h"
#include "AudioPlayer.h"
#include "GloveMotion.h"
#include "KnownYou.h"
using namespace glove;
static unsigned groups=0;
void passed(const char* name){++groups;std::printf("PASS %s\n",name);}
struct FakeUart {
 std::deque<uint8_t> rx;std::vector<DfPacket> tx;bool replyCount=false;int writeCapacity=128;bool failWrite=false;
 int available(){return int(rx.size());}
 int read(){if(rx.empty())return -1;const int n=rx.front();rx.pop_front();return n;}
 int availableForWrite(){return writeCapacity;}
 size_t write(const uint8_t* p,size_t n){
  if(failWrite)return n? n-1:0;
  assert(n==10);DfParser parser;DfPacket packet;bool ok=false;
  for(size_t i=0;i<n;++i)if(parser.push(p[i],packet))ok=true;
  assert(ok);tx.push_back(packet);if(replyCount&&packet.command==0x48)inject(0x48,35);return n;
 }
 void inject(uint8_t c,uint16_t v){uint8_t b[10];encodeDf(c,v,b);for(uint8_t x:b)rx.push_back(x);}
 unsigned count(uint8_t command) const{unsigned n=0;for(const auto& p:tx)if(p.command==command)++n;return n;}
};
struct Event {AudioEvent kind;uint16_t value;uint32_t tag;};
static std::vector<Event> events;
void eventCb(AudioEvent e,uint16_t v,uint32_t tag){events.push_back({e,v,tag});}
unsigned eventCount(AudioEvent kind){unsigned n=0;for(const auto& e:events)if(e.kind==kind)++n;return n;}
void testModelContract(){
 const char* names="Qw + Qx + Qy + Qz + GYRx + GYRy + GYRz + ACCx + ACCy + ACCz + ACCx_body + ACCy_body + ACCz_body + ACCx_world + ACCy_world + ACCz_world";
 uint8_t map[16];assert(configureAxisMap(names,map));for(unsigned i=0;i<16;++i)assert(map[i]==i);
 assert(!configureAxisMap(nullptr,map));assert(!configureAxisMap(names,nullptr));
 assert(!configureAxisMap("Qw+Qw",map));assert(!configureAxisMap("unknown",map));assert(!configureAxisMap("Qw",map));
 std::string rev;for(int i=15;i>=0;--i){if(!rev.empty())rev+='+';rev+=AxisNames[i];}
 assert(configureAxisMap(rev.c_str(),map));for(unsigned i=0;i<16;++i)assert(map[i]==15-i);
 float scores[36]{};scores[2]=0.8f;scores[23]=0.15f;Ranking rank=rankScores(scores,36);assert(rank.valid&&rank.best==2&&rank.second==0.15f);
 scores[3]=NAN;assert(!rankScores(scores,36).valid);scores[3]=-1;assert(!rankScores(scores,36).valid);
 scores[3]=1.1f;assert(!rankScores(scores,36).valid);assert(!rankScores(scores,35).valid);assert(!rankScores(nullptr,36).valid);
 passed("strict model axes / ranking validation");
}
void testSavedFixture(){
 float selected[2400];for(size_t i=0;i<150;++i)for(size_t j=0;j<16;++j)selected[i*16+j]=KNOWN_YOU[i][5+j];
 assert(hashFloats(selected,2400)==0x0917D3D6);passed("unchanged saved 2400-value fixture hash");
}

void testOneShot(){
 WindowBuffer b;float row[16]{},out[2400];uint32_t offsets[150];WindowInfo info;uint64_t ts=0;
 for(unsigned i=0;i<300;++i){ts+=10000;b.push(row,ts,true);}assert(b.size()==0&&!b.copy(out,nullptr,info));
 b.arm();for(unsigned i=0;i<165;++i){row[0]=float(i);ts+=10000;b.push(row,ts,true);}
 assert(b.copy(out,offsets,info)&&out[0]==15&&out[2384]==164&&offsets[149]==1490000);
 const uint64_t id=info.frameId;for(unsigned i=0;i<300;++i){row[0]=999;ts+=10000;b.push(row,ts,true);}
 assert(b.copy(out,offsets,info)&&out[0]==15&&info.frameId==id&&!b.collecting());
 b.reset();assert(b.size()==0&&!b.copy(out,nullptr,info));passed("idle ignored / one fresh first-complete window frozen / exact sample order");
}
void testWindowFaults(){
 WindowBuffer b;float row[16]{},out[2400];WindowInfo info;uint64_t t=10000;
 for(unsigned reason=0;reason<5;++reason){
  b.arm();b.push(row,t,true);t+=10000;
  if(reason==0){row[0]=NAN;b.push(row,t,true);row[0]=0;}
  if(reason==1)b.push(row,t,true,2);
  if(reason==2)b.push(row,t-10000,true);
  if(reason==3)b.push(row,t+10000,true);
  if(reason==4)b.push(row,t,false);
  assert(b.failed()&&!b.copy(out,nullptr,info));
  for(unsigned i=0;i<200;++i){t+=10000;b.push(row,t,true);}assert(b.failed()&&!b.copy(out,nullptr,info));
 }
 assert(b.faults()==5);passed("NaN/missed tick/nonmonotonic/gap/transport faults abort until NEW deliberate arm");
}
void testButtons(){
 auto sequence=[](uint32_t base,int kind){
  ButtonControl b;b.begin(base,false);std::vector<ButtonEvent> got;
  for(uint32_t t=0;t<5200;++t){
   bool down=false;
   if(kind==0)down=(t>=10&&t<100)||(t>=220&&t<310);
   if(kind==1)down=t>=10&&t<100;
   if(kind==2)down=t>=10&&t<4500;
   if(kind==3)down=(t>=10&&t<100)||(t>=220&&t<4700);
   if(kind==4)down=t>=10&&t<25;
   const auto e=b.update(base+t,down);if(e!=ButtonEvent::None)got.push_back(e);
  }return got;
 };
 auto got=sequence(0,0);assert(got.size()==1&&got[0]==ButtonEvent::DoubleClick);
 assert(sequence(0,1).empty()&&sequence(0,4).empty());
 for(int kind:{2,3}){got=sequence(0,kind);assert(got.size()==2&&got[0]==ButtonEvent::SleepHold&&got[1]==ButtonEvent::SleepReleased);}
 got=sequence(0xFFFFFF00u,0);assert(got.size()==1&&got[0]==ButtonEvent::DoubleClick);
 ButtonControl wake;wake.begin(0,true);for(uint32_t t=0;t<5000;++t)assert(wake.update(t,true)==ButtonEvent::None);
 for(uint32_t t=5000;t<5100;++t)assert(wake.update(t,false)==ButtonEvent::None);
 passed("double click only / single+bounce ignored / four-second hold / second-long-press priority / wake press ignored / millis wrap");
}
void initialiseDemo(AudioPlayer<FakeUart>& p,FakeUart& u,bool reply=false){
 u.replyCount=reply;p.begin(0);for(uint32_t t=0;t<=3000;t+=20)p.tick(t);
 assert(p.ready()&&p.enabled()&&p.volume()==30);
 bool volume30=false;for(const auto& x:u.tx)if(x.command==6&&x.value==30)volume30=true;assert(volume30);
}
void testAudioDefaultAndNoCountGate(){
 events.clear();FakeUart u;AudioPlayer<FakeUart> p(u,eventCb);initialiseDemo(p,u);
 assert(p.files()==-1&&p.play(5,1,3100));p.tick(3100);assert(u.count(0x12)==1&&u.tx.back().value==5);
 assert(!p.play(0,2,3200)&&!p.play(36,2,3200)&&!p.setVolume(31));
 p.tick(7000);assert(eventCount(AudioEvent::NoResponse)==1&&p.enabled());
 passed("startup ON at30; missing SD-count REPLY does not gate MP3 command; valid track bounds");
}
void testAudioLatestRepeat(){
 FakeUart u;AudioPlayer<FakeUart> p(u);initialiseDemo(p,u,true);
 assert(p.play(5,1,3100));p.tick(3100);assert(u.tx.back().command==0x12);
 assert(p.play(5,2,3200));p.tick(3200);assert(u.tx.back().command==0x16);
 p.tick(3300);assert(u.tx.back().command==0x12&&u.tx.back().value==5&&u.count(0x12)==2);
 assert(p.play(8,3,3400)&&p.play(9,4,3401));p.tick(3401);p.tick(3501);
 assert(u.tx.back().command==0x12&&u.tx.back().value==9&&u.count(0x12)==3);
 passed("same-track repeat accepted / playing clip preempted / only newest pending audio survives");
}
void testAudioCancelErrorAndStandby(){
 events.clear();FakeUart u;AudioPlayer<FakeUart> p(u,eventCb);initialiseDemo(p,u);
 assert(p.play(8,1,3100));p.stop(3101);p.tick(3101);assert(u.count(0x12)==0);
 assert(p.play(8,2,3300));p.tick(3300);u.inject(0x40,6);p.tick(3400);assert(p.enabled());
 assert(p.play(8,3,3500));p.tick(3500);p.tick(3600);assert(u.count(0x12)==2);
 p.requestStandby(3700);p.tick(3700);p.tick(3800);assert(p.standbySent()&&!p.ready()&&!p.enabled()&&u.tx.back().command==0x0A);
 p.begin(3900,true);p.tick(3900);assert(u.tx.back().command==0x0C);
 passed("capture cancel removes pending old speech / module error not a permanent software mute / stop then standby");
}
void testAudioTimeoutAndBackpressure(){
 events.clear();FakeUart u;AudioPlayer<FakeUart> p(u,eventCb);initialiseDemo(p,u);
 u.writeCapacity=0;assert(p.play(8,1,3100));p.tick(4200);u.writeCapacity=128;p.tick(4400);assert(u.count(0x12)==0&&p.enabled());
 assert(p.play(8,2,4500));p.tick(4500);p.tick(4500+cfg::PlaybackTimeoutMs+1);assert(!p.busy()&&p.enabled());
 assert(eventCount(AudioEvent::Timeout)==2);
 passed("UART backpressure drops stale request / completion timeout stops without permanent mute");
}
void testCodebookAndFont(){
 std::set<unsigned> tracks;std::set<std::string> labels;
 for(const auto& r:Codebook){assert(labels.insert(r.label).second);if(r.track)assert(tracks.insert(r.track).second);
  unsigned width=0;for(const char* s=r.text;*s;){const Glyph* g=matchGlyph(s);assert(g);width+=g->advance;s+=g->bytes;}assert(width+2<=128);
 }
 assert(tracks.size()==35&&*tracks.begin()==1&&*tracks.rbegin()==35);
 assert(std::strcmp(Codebook[tokenIndex("c")].text,"Ẹ")==0&&Codebook[tokenIndex("c")].track==5);
 assert(std::strcmp(Codebook[tokenIndex("q")].text,"Gb")==0&&Codebook[tokenIndex("q")].track==8);
 assert(std::strcmp(Codebook[tokenIndex("x")].text,"Ọ")==0&&Codebook[tokenIndex("x")].track==17);
 assert(std::strcmp(Codebook[tokenIndex("z")].text,"Ṣ")==0&&Codebook[tokenIndex("z")].track==21);
 const Token& v=Codebook[tokenIndex("v")];assert(v.track==0&&std::strcmp(v.text," ")==0&&v.kind==TokenKind::Space);
 assert(Codebook[tokenIndex("h")].track==9&&std::strcmp(Codebook[tokenIndex("h")].text,"H")==0);
 assert(tokenIndex(nullptr)==-1&&tokenIndex("wrong")==-1);
 passed("36 exact labels/35 independent tracks/one silent space/all Yoruba glyph coverage");
}
void testProtocol(){
 uint8_t b[10];encodeDf(0x12,5,b);const uint8_t expected[]={0x7E,0xFF,6,0x12,0,0,5,0xFE,0xE4,0xEF};assert(std::memcmp(b,expected,10)==0);
 DfParser p;DfPacket packet;assert(!p.push(1,packet));bool ok=false;
 for(auto x:b)if(p.push(x,packet))ok=true;
 assert(ok&&packet.command==0x12&&packet.value==5);
 b[8]^=1;for(auto x:b)assert(!p.push(x,packet));encodeDf(0x48,35,b);
 ok=false;for(auto x:b)if(p.push(x,packet))ok=true;
 assert(ok&&packet.command==0x48&&packet.value==35);
 uint32_t random=1;for(unsigned i=0;i<100000;++i){random=random*1664525u+1013904223u;p.push(uint8_t(random>>24),packet);}
 encodeDf(0x3D,5,b);ok=false;for(auto x:b)if(p.push(x,packet))ok=true;assert(ok&&packet.command==0x3D);
 passed("DFPlayer MP3-folder command/checksum/noise/recovery parser");
}
void testMotionUnchanged(){
 GloveMotion m;assert(m.beginFromGravity(0,0,9.8f));
 for(unsigned i=0;i<10000;++i)assert(m.update(0,0,0,0,0,9.8f,.01f));
 assert(std::fabs(m.w-1)<1e-5);float bx,by,bz,wx,wy,wz;m.linearAcceleration(0,0,9.8f,9.8f,bx,by,bz,wx,wy,wz);
 assert(std::fabs(bx)+std::fabs(by)+std::fabs(bz)<1e-5);assert(!m.update(NAN,0,0,0,0,9.8f,.01f));
 passed("preserved filter finite/quaternion/gravity-removal sanity");
}
int main(){testModelContract();testSavedFixture();testOneShot();testWindowFaults();testButtons();testCodebookAndFont();testProtocol();testAudioDefaultAndNoCountGate();testAudioLatestRepeat();testAudioCancelErrorAndStandby();testAudioTimeoutAndBackpressure();testMotionUnchanged();std::printf("ALL %u TEST GROUPS PASSED (host logic/UART MOCKED, NOT physical validation).\n",groups);return 0;}
