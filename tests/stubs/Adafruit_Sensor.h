#pragma once
#include "Arduino.h"
#define SENSOR_TYPE_ACCELEROMETER 1
#define SENSOR_TYPE_GYROSCOPE 4
#define SENSOR_TYPE_AMBIENT_TEMPERATURE 13
struct Vec3 {float x=0,y=0,z=0;};
struct sensors_event_t {int version=0,type=0;uint32_t timestamp=0;Vec3 acceleration,gyro;float temperature=0;};
