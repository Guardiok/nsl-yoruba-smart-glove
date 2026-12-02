#pragma once
#include "Arduino.h"
class TwoWire {
 public:
 uint8_t address=0;std::vector<uint8_t> current;std::vector<std::vector<uint8_t>> writes;int remaining=0;
 void begin(int,int,uint32_t){}
 void end(){}
 void setTimeOut(uint32_t){}
 void beginTransmission(uint8_t a){address=a;current.clear();}
 size_t write(uint8_t n){current.push_back(n);return 1;}
 size_t write(const uint8_t* b,size_t n){current.insert(current.end(),b,b+n);return n;}
 uint8_t endTransmission(bool=true){writes.push_back(current);return 0;}
 size_t requestFrom(uint8_t,size_t n,bool){remaining=int(n);return n;}
 int available(){return remaining;}
 int read(){if(remaining)--remaining;return 0;}
};
inline TwoWire Wire;
