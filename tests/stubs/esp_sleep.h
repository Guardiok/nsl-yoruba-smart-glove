#pragma once
#include "Arduino.h"
using esp_err_t=int;
constexpr int ESP_SLEEP_WAKEUP_ALL=0;
inline int fakeWakePin=-1,fakeWakeLevel=-1,fakeSleepCount=0;
struct FakeDeepSleep {};
inline int esp_sleep_disable_wakeup_source(int){return 0;}
inline int esp_sleep_enable_ext0_wakeup(int pin,int level){fakeWakePin=pin;fakeWakeLevel=level;return 0;}
inline void esp_deep_sleep_start(){++fakeSleepCount;throw FakeDeepSleep{};}
