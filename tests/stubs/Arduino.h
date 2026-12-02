#pragma once
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdarg.h>
#include <string.h>
#include <string>
#include <vector>
#include <deque>
#define PROGMEM
#define CONFIG_IDF_TARGET_ESP32 1
#define HIGH 1
#define LOW 0
#define INPUT_PULLUP 2
#define INPUT 1
#define SERIAL_8N1 0
inline uint64_t fakeTimeUs=0;
inline int fakeButton=HIGH;
inline uint32_t millis(){return uint32_t(fakeTimeUs/1000);}
inline void delay(uint32_t ms){fakeTimeUs+=uint64_t(ms)*1000;}
inline int digitalRead(int){return fakeButton;}
inline void pinMode(int,int){}
inline uint32_t getCpuFrequencyMhz(){return 240;}
class HardwareSerial {
 public:
 std::deque<uint8_t> rx;std::vector<std::vector<uint8_t>> packets;std::string text;bool replyCount=false;
 explicit HardwareSerial(int=0){}
 void begin(uint32_t,int=0,int=-1,int=-1){}
 void flush(){}
 void end(){}
 int available(){return int(rx.size());}
 int read(){if(rx.empty())return -1;int n=rx.front();rx.pop_front();return n;}
 int availableForWrite(){return 128;}
 void inject(uint8_t c,uint16_t v){
  uint8_t b[]={0x7E,0xFF,6,c,0,uint8_t(v>>8),uint8_t(v),0,0,0xEF};
  uint16_t sum=uint16_t(0-(uint16_t(b[1])+b[2]+b[3]+b[4]+b[5]+b[6]));b[7]=uint8_t(sum>>8);b[8]=uint8_t(sum);
  for(uint8_t x:b)rx.push_back(x);
 }
 size_t write(const uint8_t* p,size_t n){packets.emplace_back(p,p+n);if(replyCount&&n==10&&p[3]==0x48)inject(0x48,35);return n;}
 size_t print(const char* s){if(s)text+=s;return s?strlen(s):0;}
 size_t print(char c){text+=c;return 1;}
 size_t print(uint32_t n){text+=std::to_string(n);return 1;}
 size_t print(float f,int digits=2){char b[80];snprintf(b,sizeof b,"%.*f",digits,double(f));text+=b;return strlen(b);}
 size_t println(){text+='\n';return 1;}
 size_t println(const char* s){return print(s)+println();}
 size_t printf(const char* format,...){char b[4096];va_list a;va_start(a,format);int n=vsnprintf(b,sizeof b,format,a);va_end(a);if(n>0)text.append(b,size_t(n)<sizeof b?size_t(n):sizeof b-1);return n>0?size_t(n):0;}
};
inline HardwareSerial Serial;
struct MockEsp {void restart(){throw 999;}uint32_t getFreeHeap(){return 100000;}uint32_t getMinFreeHeap(){return 90000;}};
inline MockEsp ESP;
