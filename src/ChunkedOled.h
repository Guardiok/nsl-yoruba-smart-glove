#pragma once
#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_SSD1306.h>
#include <freertos/FreeRTOS.h>
#include <freertos/semphr.h>

// Runtime display() would hold a 100kHz shared bus for a full framebuffer.
// Instead send <=16 data bytes per transaction and release the mutex each time.
// Only the main task touches the OLED framebuffer/driver; IMU task uses same mutex.
class ChunkedOled {
 Adafruit_SSD1306& oled;TwoWire& wire;SemaphoreHandle_t mutex;
 uint8_t address=0;size_t offset=0;bool active=false,failed=false,needAddress=true;
 public:
 ChunkedOled(Adafruit_SSD1306& d,TwoWire& w,SemaphoreHandle_t& m):oled(d),wire(w),mutex(m){}
 void attach(uint8_t a,SemaphoreHandle_t m){address=a;mutex=m;}
 bool busy() const{return active;}
 bool error() const{return failed;}
 void start(){if(!address||!mutex||failed)return;offset=0;needAddress=true;active=true;}
 // true only when the entire requested framebuffer has been transferred.
 bool tick() {
  if(!active||!mutex)return false;
  if(xSemaphoreTake(mutex,0)!=pdTRUE)return false;
  wire.beginTransmission(address);
  if(needAddress) {
   const uint8_t commands[]={0x00,0x21,0,127,0x22,0,7};
   wire.write(commands,sizeof commands);
  } else {
   wire.write(uint8_t(0x40));
   const size_t n=(1024-offset)<16?(1024-offset):16;
   wire.write(oled.getBuffer()+offset,n);
  }
  const uint8_t error=wire.endTransmission();xSemaphoreGive(mutex);
  if(error){failed=true;active=false;return false;}
  if(needAddress){needAddress=false;return false;}
  offset+=16;if(offset>=1024){active=false;return true;}return false;
 }
};
