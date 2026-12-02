#pragma once
#include "Adafruit_GFX.h"
#include "Wire.h"
#define SSD1306_WHITE 1
#define SSD1306_DISPLAYOFF 0xAE
#define SSD1306_CHARGEPUMP 0x8D
#define SSD1306_SWITCHCAPVCC 2
class Adafruit_SSD1306:public Adafruit_GFX {
 uint8_t buffer[1024]{};
 public:
 unsigned fullDisplayCalls=0;std::vector<uint8_t> commands;
 void ssd1306_command(uint8_t c){commands.push_back(c);}

 Adafruit_SSD1306(int,int,TwoWire*,int,uint32_t,uint32_t){}
 bool begin(int,uint8_t,bool,bool){return true;}
 void clearDisplay(){memset(buffer,0,sizeof buffer);}
 void setTextSize(int){}
 void setTextColor(int){}
 void setTextWrap(bool){}
 void setCursor(int,int){}
 void display(){++fullDisplayCalls;}
 uint8_t* getBuffer(){return buffer;}
 void print(const char*){}
 void println(const char*){}
 void printf(const char*,...){}
};
