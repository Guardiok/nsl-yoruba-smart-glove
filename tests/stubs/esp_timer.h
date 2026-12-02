#pragma once
#include "Arduino.h"
using esp_timer_handle_t=void*;
struct esp_timer_create_args_t {void(*callback)(void*)=nullptr;const char* name=nullptr;};
constexpr int ESP_OK=0;
inline int64_t esp_timer_get_time(){return int64_t(fakeTimeUs);}
inline int esp_timer_create(const esp_timer_create_args_t*,esp_timer_handle_t* h){*h=reinterpret_cast<void*>(1);return 0;}
inline int esp_timer_start_periodic(esp_timer_handle_t,uint64_t){return 0;}

inline int esp_timer_stop(esp_timer_handle_t){return 0;}
