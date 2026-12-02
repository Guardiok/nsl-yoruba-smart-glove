#pragma once
#include <stdint.h>
using SemaphoreHandle_t=void*;using TaskHandle_t=void*;using portMUX_TYPE=int;
#define portMUX_INITIALIZER_UNLOCKED 0
#define portENTER_CRITICAL(m) (void)(m)
#define portEXIT_CRITICAL(m) (void)(m)
#define pdTRUE 1
#define pdPASS 1
#define portMAX_DELAY UINT32_MAX
inline SemaphoreHandle_t xSemaphoreCreateMutex(){return reinterpret_cast<void*>(1);}
inline int xSemaphoreTake(SemaphoreHandle_t,uint32_t){return 1;}
inline void xSemaphoreGive(SemaphoreHandle_t){}
inline void(*fakeNotifyHook)()=nullptr;
inline void xTaskNotifyGive(TaskHandle_t){if(fakeNotifyHook)fakeNotifyHook();}
inline uint32_t ulTaskNotifyTake(int,uint32_t){return 1;}
inline int xTaskCreatePinnedToCore(void(*)(void*),const char*,uint32_t,void*,int,TaskHandle_t* h,int){*h=reinterpret_cast<void*>(1);return 1;}
