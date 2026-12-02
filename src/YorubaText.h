#pragma once
#include <Adafruit_GFX.h>
#include "YorubaFontData.h"
namespace glove {
inline void drawYoruba(Adafruit_GFX& display,int16_t x,int16_t y,const char* text,uint16_t color=1) {
 if(!text)return;
 for(const char* s=text;*s;) {
  const Glyph* g=matchGlyph(s);
  if(!g) {
   g=matchGlyph("?");const uint8_t c=uint8_t(*s);
   size_t skip=(c&0xE0)==0xC0?2:(c&0xF0)==0xE0?3:(c&0xF8)==0xF0?4:1;
   size_t have=1;while(have<skip&&s[have]&&(uint8_t(s[have])&0xC0)==0x80)++have;
   s+=have;
  } else s+=g->bytes;
  if(x+g->width>display.width())break;
  display.drawBitmap(x,y,g->bitmap,g->width,20,color);x+=g->advance;
 }
}
}
