#pragma once
#include "Arduino.h"
#define EI_CLASSIFIER_PROJECT_ID 1169448
#define EI_CLASSIFIER_LABEL_COUNT 36
#define EI_CLASSIFIER_RAW_SAMPLE_COUNT 150
#define EI_CLASSIFIER_RAW_SAMPLES_PER_FRAME 16
#define EI_CLASSIFIER_DSP_INPUT_FRAME_SIZE 2400
#define EI_CLASSIFIER_NN_INPUT_FRAME_SIZE 2400
#define EI_CLASSIFIER_FREQUENCY 100
#define EI_CLASSIFIER_INTERVAL_MS 10
#define EI_CLASSIFIER_TFLITE_ENABLE_ESP_NN 1
#define EI_CLASSIFIER_FUSION_AXES_STRING "Qw + Qx + Qy + Qz + GYRx + GYRy + GYRz + ACCx + ACCy + ACCz + ACCx_body + ACCy_body + ACCz_body + ACCx_world + ACCy_world + ACCz_world"
inline const char* const ei_classifier_inferencing_categories[]={"a","b","c","d","e","f","g","good","goodbye","h","hello","hungry","i","j","k","l","m","me","n","no","o","p","please","q","r","s","sorry","t","u","v","w","x","y","yes","you","z"};
struct signal_t {size_t total_length=0;int(*get_data)(size_t,size_t,float*)=nullptr;};
struct MockClass {const char* label=nullptr;float value=0;};
struct ei_impulse_result_t {MockClass classification[36];struct {uint64_t dsp_us=1000,classification_us=198000;} timing;};
enum EI_IMPULSE_ERROR {EI_IMPULSE_OK=0,EI_IMPULSE_ERROR_TEST=-1};
inline int fakeWinner=2;inline float fakeTop=.9f,fakeSecond=.05f;inline bool fakeModelError=false;inline unsigned fakeCalls=0;
inline void(*fakeDuringInference)()=nullptr;
inline EI_IMPULSE_ERROR run_classifier(signal_t* signal,ei_impulse_result_t* result,bool){
 ++fakeCalls;assert(signal&&signal->total_length==2400);float first;assert(signal->get_data(0,1,&first)==0);
 for(int i=0;i<20;++i){fakeTimeUs+=10000;if(fakeDuringInference)fakeDuringInference();}
 if(fakeModelError)return EI_IMPULSE_ERROR_TEST;
 for(int j=0;j<36;++j){result->classification[j].label=ei_classifier_inferencing_categories[j];result->classification[j].value=.001f;}
 result->classification[fakeWinner].value=fakeTop;result->classification[(fakeWinner+1)%36].value=fakeSecond;return EI_IMPULSE_OK;
}
