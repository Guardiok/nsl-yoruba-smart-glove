#pragma once
#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_Sensor.h>
#include <math.h>
#include <string.h>

// Small raw six-axis adapter, with explicit identity/configuration handling.
// Supports WHO_AM_I 0x68 (MPU6050) and 0x70 (MPU6500-compatible).
// These identities are NOT I2C bus addresses: probe bus 0x68 / 0x69.
// No DMP, FIFO, magnetometer or manufacturer-genuineness claim is involved.
// Transport failures are returned to the caller rather than fabricated as data.
class GloveImu {
 public:
  bool begin(uint8_t address,TwoWire* wire=&Wire,uint32_t frequencyHz=100) {
    initialised=false;bus=wire;addr=address;who=0;error="not initialised";
    if(!bus||(addr!=0x68&&addr!=0x69)||frequencyHz==0||frequencyHz>1000) {
      error="invalid bus/address/rate";return false;
    }
    if(!readBytes(0x75,&who,1)){error="identity read failed";return false;}
    if(who!=0x68&&who!=0x70){error="unsupported WHO_AM_I";return false;}
    const int divisor=int(1000.0f/float(frequencyHz)+0.5f)-1;
    if(divisor<0||divisor>255){error="rate divisor out of range";return false;}
    const uint8_t expectedWho=who;
    if(!writeByte(0x6B,0x80)){error="reset write failed";return false;}
    delay(100);
    uint8_t checkWho=0;
    if(!readBytes(0x75,&checkWho,1)||checkWho!=expectedWho) {
      error="identity changed/lost after reset";return false;
    }
    // Wake with gyro PLL clock; enable all accel/gyro axes; no FIFO or I2C master.
    bool ok=writeByte(0x6B,0x01);
    ok=writeByte(0x6C,0x00)&&ok;
    ok=writeByte(0x6A,0x00)&&ok;
    ok=writeByte(0x38,0x00)&&ok;
    // With gyro FCHOICE_B=00 and DLPF enabled, gyro base sample rate is 1 kHz.
    ok=writeByte(0x1A,0x04)&&ok; // gyro approx20Hz;6050accel approx21Hz
    ok=writeByte(0x19,uint8_t(divisor))&&ok;
    ok=writeByte(0x1B,0x08)&&ok; // +/-500deg/s, self-test off, FCHOICE_B=00
    ok=writeByte(0x1C,0x10)&&ok; // +/-8g, self-test off
    if(who==0x70) {
      // MPU6500 has a SEPARATE accel filter register. Do not write this as
      // an accel-filter setting on MPU6050, where the register map differs.
      ok=writeByte(0x1D,0x04)&&ok; // ACCEL_FCHOICE_B=0, approx20/21Hz DLPF
    }
    if(!ok){error="configuration write failed";return false;}
    delay(50);
    if(!verify(0x6B,0x40,0x00)||!verify(0x6C,0x3F,0x00)||
       !verify(0x1A,0x07,0x04)||!verify(0x19,0xFF,uint8_t(divisor))||
       !verify(0x1B,0x1B,0x08)||!verify(0x1C,0x18,0x10)||
       (who==0x70&&!verify(0x1D,0x0F,0x04))) {
      error="configuration readback failed";return false;
    }
    initialised=true;error="OK";return true;
  }

  uint8_t deviceId() const {return who;}
  uint8_t address() const {return addr;}
  const char* lastError() const {return error;}
  const char* deviceDescription() const {
    if(who==0x70)return "MPU6500-compatible (WHO=0x70)";
    if(who==0x68)return "MPU6050 (WHO=0x68)";
    return "unidentified IMU";
  }

  bool getEvent(sensors_event_t* acceleration,sensors_event_t* gyro,
                sensors_event_t* temperature) {
    if(!initialised||!acceleration||!gyro||!temperature)return false;
    uint8_t raw[14];
    if(!readBytes(0x3B,raw,14)){error="sample read failed";return false;}
    const float ax=float(word(raw+0))*(9.80665f/4096.0f);
    const float ay=float(word(raw+2))*(9.80665f/4096.0f);
    const float az=float(word(raw+4))*(9.80665f/4096.0f);
    constexpr float gyroScale=(3.14159265358979323846f/180.0f)/65.5f;
    const float gx=float(word(raw+8))*gyroScale;
    const float gy=float(word(raw+10))*gyroScale;
    const float gz=float(word(raw+12))*gyroScale;
    const float temp=who==0x70?float(word(raw+6))/333.87f+21.0f:
                                      float(word(raw+6))/340.0f+36.53f;
    if(!isfinite(ax)||!isfinite(ay)||!isfinite(az)||!isfinite(gx)||
       !isfinite(gy)||!isfinite(gz)||!isfinite(temp)){error="nonfinite sample";return false;}
    *acceleration=sensors_event_t{};
    *gyro=sensors_event_t{};*temperature=sensors_event_t{};
    const uint32_t time=millis();
    acceleration->version=sizeof(sensors_event_t);
    acceleration->type=SENSOR_TYPE_ACCELEROMETER;acceleration->timestamp=time;
    acceleration->acceleration.x=ax;acceleration->acceleration.y=ay;acceleration->acceleration.z=az;
    gyro->version=sizeof(sensors_event_t);gyro->type=SENSOR_TYPE_GYROSCOPE;
    gyro->timestamp=time;gyro->gyro.x=gx;gyro->gyro.y=gy;gyro->gyro.z=gz;
    temperature->version=sizeof(sensors_event_t);
    temperature->type=SENSOR_TYPE_AMBIENT_TEMPERATURE;temperature->timestamp=time;
    temperature->temperature=temp;error="OK";return true;
  }

 private:
  TwoWire* bus=nullptr;
  uint8_t addr=0,who=0;
  bool initialised=false;
  const char* error="not initialised";
  static int16_t word(const uint8_t* p) {
    const uint16_t value=(uint16_t(p[0])<<8)|p[1];
    return static_cast<int16_t>(value);
  }
  bool writeByte(uint8_t reg,uint8_t value) {
    bus->beginTransmission(addr);bus->write(reg);bus->write(value);
    return bus->endTransmission()==0;
  }
  bool readBytes(uint8_t reg,uint8_t* out,size_t count) {
    if(!bus)return false;
    bus->beginTransmission(addr);bus->write(reg);
    if(bus->endTransmission(false)!=0)return false;
    if(bus->requestFrom(addr,count,true)!=count) {
      while(bus->available()){bus->read();}
      return false;
    }
    for(size_t i=0;i<count;++i) {
      if(!bus->available())return false;
      out[i]=uint8_t(bus->read());
    }
    return true;
  }
  bool verify(uint8_t reg,uint8_t mask,uint8_t expected) {
    uint8_t value=0;return readBytes(reg,&value,1)&&((value&mask)==expected);
  }
};
