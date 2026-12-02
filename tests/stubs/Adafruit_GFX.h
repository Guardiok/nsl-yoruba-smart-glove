#pragma once
#include "Arduino.h"
class Adafruit_GFX {
 public:
 unsigned bitmapCalls=0;
 int16_t width(){return 128;}
 void drawBitmap(int16_t,int16_t,const uint8_t*,int16_t,int16_t,uint16_t){++bitmapCalls;}
};
