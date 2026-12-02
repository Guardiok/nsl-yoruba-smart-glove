/*
 * User-requested MANUAL demonstration fork. No automatic gesture output.
 * BOOT double-click -> fresh 150x16 @100Hz -> one argmax -> OLED + mapped MP3.
 * Hold BOOT >=4s, then RELEASE -> ESP32 deep sleep; BOOT wakes. EN is RESET.
 * Audio enabled at startup, volume25/30. V remains intentionally silent.
 * No score/margin/stability/repeat gates. Low-confidence winners can be wrong.
 * The original model, scaler, vocabulary and IMU feature helpers are unchanged.
 * Software/compile checks do NOT establish physical recognition/audio/sleep current.
 */
#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <Adafruit_Sensor.h>
#include <esp_timer.h>
#include <esp_sleep.h>
#include <driver/rtc_io.h>
#include <atomic>
#include <freertos/FreeRTOS.h>
#include <freertos/task.h>
#include <freertos/semphr.h>
#include <NSL_GLOVE_IMU_inferencing.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "Config.h"
#include "GloveImu.h"
#include "GloveMotion.h"
#include "KnownYou.h"
#include "ModelContract.h"
#include "WindowBuffer.h"
#include "ButtonControl.h"
#include "Codebook.h"
#include "AudioPlayer.h"
#include "YorubaText.h"
#include "ChunkedOled.h"

#if !defined(CONFIG_IDF_TARGET_ESP32)
#error "Classic dual-core ESP32 DevKit required; not ESP32-C3/S2/S3."
#endif
static_assert(EI_CLASSIFIER_PROJECT_ID==1169448,"Use the supplied IMU36 project SDK.");
static_assert(EI_CLASSIFIER_LABEL_COUNT==cfg::Labels,"Expected all 36 outputs.");
static_assert(EI_CLASSIFIER_RAW_SAMPLE_COUNT==cfg::Samples,"Expected 150 samples.");
static_assert(EI_CLASSIFIER_RAW_SAMPLES_PER_FRAME==cfg::Axes,"Expected 16 IMU channels.");
static_assert(EI_CLASSIFIER_DSP_INPUT_FRAME_SIZE==cfg::Values,"Expected 2400 inputs.");
static_assert(EI_CLASSIFIER_NN_INPUT_FRAME_SIZE==cfg::Values,"Wrong NN input size.");
static_assert(EI_CLASSIFIER_FREQUENCY==100&&EI_CLASSIFIER_INTERVAL_MS==10,"Do not change model sampling rate.");
static_assert(KNOWN_YOU_SAMPLES==150&&KNOWN_YOU_AXES==21,"Wrong saved source fixture.");
static_assert(sizeof(float)==4,"32-bit float feature/hash contract required.");
static_assert(cfg::Button==14,"This build uses the GPIO14.");
using namespace glove;

Adafruit_SSD1306 oled(128,64,&Wire,-1,cfg::I2cHz,cfg::I2cHz);
GloveImu imu;
GloveMotion motion;
SemaphoreHandle_t busMutex=nullptr;
TaskHandle_t acquisitionHandle=nullptr;
esp_timer_handle_t sampleTimer=nullptr;
portMUX_TYPE dataMux=portMUX_INITIALIZER_UNLOCKED;
ChunkedOled screen(oled,Wire,busMutex);
HardwareSerial dfSerial(2);
void onAudioEvent(AudioEvent,uint16_t,uint32_t);
AudioPlayer<HardwareSerial> audio(dfSerial,onAudioEvent);
WindowBuffer windows;
ButtonControl button;
std::atomic<bool> parkAcquisition{false},acquisitionParked{false};
bool sleepPending=false,inferenceBusy=false,startupReadyShown=false;
uint8_t axisMap[cfg::Axes]{};
uint8_t imuAddress=0,imuWho=0,oledAddress=0;
bool imuOK=false,oledOK=false,scoresVerbose=false,valuesVerbose=false;
float gyroBias[3]{};
struct Snapshot {float axes[cfg::Axes]{};uint64_t atUs=0;uint32_t missed=0;bool valid=false;};
Snapshot latest;
static float inferenceFrame[cfg::Values];
static uint32_t frameOffsets[cfg::Samples];
uint64_t manualRequestUs=0;
uint32_t inferenceId=0,outputId=0,lastValueLogMs=0;
int lastOutputIndex=-1;
enum class ManualMode {None,Inference,Csv};
ManualMode manualMode=ManualMode::None;
bool buttonDown=false;
struct UiState {
 char text[80]="Manual demo";
 char note[22]="BOOT twice: capture";
 int rawIndex=-1;float rawScore=-1;
 uint32_t outputId=0;uint64_t windowEndUs=0;
};
UiState ui;bool uiDirty=true;
uint32_t displayOutputId=0;uint64_t displayWindowEndUs=0;


uint64_t nowUs(){return uint64_t(esp_timer_get_time());}
void setUi(const char* text,const char* note,int index=-1,float score=-1,uint32_t eventId=0,uint64_t endUs=0) {
 snprintf(ui.text,sizeof ui.text,"%s",text?text:"");snprintf(ui.note,sizeof ui.note,"%s",note?note:"");
 ui.rawIndex=index;ui.rawScore=score;ui.outputId=eventId;ui.windowEndUs=endUs;uiDirty=true;
}
void resetWindow() {
 portENTER_CRITICAL(&dataMux);windows.reset();portEXIT_CRITICAL(&dataMux);
}
void cancelCapture(const char* reason,bool stopAudio=true) {
 manualMode=ManualMode::None;resetWindow();if(stopAudio)audio.stop(millis());
 Serial.printf("event=CONTROL action=CANCEL reason=%s\n",reason);
 setUi("Manual ready","BOOT twice: capture");
}
void onAudioEvent(AudioEvent e,uint16_t value,uint32_t tag) {
 const char* name="UNKNOWN";
 switch(e) {
 case AudioEvent::Count:name="SD_COUNT";break;
 case AudioEvent::CardIn:name="SD_INSERTED";break;
 case AudioEvent::CardOut:name="SD_REMOVED";break;
 case AudioEvent::Error:name="MODULE_ERROR";break;
 case AudioEvent::PlaySent:name="PLAY_COMMAND_SENT";break;
 case AudioEvent::Finished:name="FINISH_MESSAGE";break;
 case AudioEvent::Timeout:name="COMMAND_OR_COMPLETION_TIMEOUT";break;
 case AudioEvent::Stopped:name="STOPPED";break;
 case AudioEvent::NoResponse:name="NO_SD_COUNT_RESPONSE_DIAGNOSTIC_ONLY";break;
 case AudioEvent::StandbySent:name="STANDBY_COMMAND_SENT";break;
 }
 Serial.printf("event=AUDIO kind=%s value=%u output_id=%lu timestamp_us=%llu\n",name,unsigned(value),(unsigned long)tag,(unsigned long long)nowUs());
 if(e==AudioEvent::Count&&value<35)Serial.println("event=AUDIO_NOTE text=Fewer_than_35_total_files_reported_full_codebook_not_ready");
 if(e==AudioEvent::PlaySent&&tag==outputId)snprintf(ui.note,sizeof ui.note,"MP3 command sent");
 if(e==AudioEvent::Error)snprintf(ui.note,sizeof ui.note,"Audio module error");
 if(e==AudioEvent::Timeout)snprintf(ui.note,sizeof ui.note,"Audio request timeout");
 uiDirty=true;
}

// Only deliberate LIVE_MANUAL or explicit mapping/repeat controls request speech.
// The preserved silent V entry is the intentional exception to audible playback.
void emitToken(int index,const char* source,float score=-1,uint64_t windowEndUs=0) {
 if(index<0||index>=int(cfg::Labels)||sleepPending)return;
 const Token& token=Codebook[index];const uint32_t id=++outputId;
 const char* audioState="AUDIO_OFF";
 if(token.track==0){audio.stop(millis());audioState="SILENT_SPACE";}
 else if(!audio.enabled())audioState="AUDIO_OFF";
 else if(!audio.ready())audioState="STARTUP_NOT_READY_TRY_AGAIN";
 else audioState=audio.play(token.track,id,millis())?"LATEST_PLAY_REQUESTED":"PLAY_REQUEST_FAILED";
 lastOutputIndex=index;
 setUi(token.kind==TokenKind::Space?"[space]":token.text,
  token.track==0?"V: intentionally mute":(!audio.enabled()?"Result / AUDIO OFF":(!audio.ready()?"Audio starting...":"Result / play request")),
  index,score,id,windowEndUs);
 Serial.printf("event=OUTPUT id=%lu source=%s label=%s score=%.8f text_utf8=\"%s\" track=%u audio=%s timestamp_us=%llu\n",
  (unsigned long)id,source,token.label,score,token.text,unsigned(token.track),audioState,(unsigned long long)nowUs());
}

void timerNotify(void*) {if(acquisitionHandle)xTaskNotifyGive(acquisitionHandle);}
void acquisitionTask(void*) {
 uint64_t previousUs=0;uint32_t missed=0;
 for(;;) {
  const uint32_t pending=ulTaskNotifyTake(pdTRUE,portMAX_DELAY);
  if(parkAcquisition.load()){acquisitionParked.store(true);continue;}
  acquisitionParked.store(false);
  if(pending>1)missed+=pending-1;
  Snapshot sample;sample.missed=missed;
  sensors_event_t a{},g{},temperature{};
  xSemaphoreTake(busMutex,portMAX_DELAY);
  const bool got=imu.getEvent(&a,&g,&temperature);
  xSemaphoreGive(busMutex);
  sample.atUs=nowUs();const float dt=previousUs?float(sample.atUs-previousUs)*1e-6f:0.01f;previousUs=sample.atUs;
  bool valid=got;
  if(valid) {
   const float gx=g.gyro.x-gyroBias[0],gy=g.gyro.y-gyroBias[1],gz=g.gyro.z-gyroBias[2];
   if(dt>0.15f)motion.ready=false;
   valid=motion.update(gx,gy,gz,a.acceleration.x,a.acceleration.y,a.acceleration.z,dt>0.15f?0.01f:dt);
   // Identical 16 SI-unit feature construction to the evaluation baseline.
   sample.axes[0]=motion.w;sample.axes[1]=motion.x;sample.axes[2]=motion.y;sample.axes[3]=motion.z;
   sample.axes[4]=gx;sample.axes[5]=gy;sample.axes[6]=gz;
   sample.axes[7]=a.acceleration.x;sample.axes[8]=a.acceleration.y;sample.axes[9]=a.acceleration.z;
   motion.linearAcceleration(sample.axes[7],sample.axes[8],sample.axes[9],9.8f,
    sample.axes[10],sample.axes[11],sample.axes[12],sample.axes[13],sample.axes[14],sample.axes[15]);
   for(size_t j=0;j<cfg::Axes;++j)if(!isfinite(sample.axes[j]))valid=false;
  }
  sample.valid=valid;float mapped[cfg::Axes];
  for(size_t j=0;j<cfg::Axes;++j)mapped[j]=sample.axes[axisMap[j]];
  portENTER_CRITICAL(&dataMux);
  latest=sample;windows.push(mapped,sample.atUs,valid,pending);
  portEXIT_CRITICAL(&dataMux);
 }
}

int frameGetData(size_t offset,size_t length,float* out) {
 if(!out||offset>cfg::Values||length>cfg::Values-offset)return -1;
 memcpy(out,inferenceFrame+offset,length*sizeof(float));return 0;
}
struct InferenceStats {uint64_t wallUs=0,dspUs=0,nnUs=0;uint32_t inHash=0,outHash=0;int best=-1;float top=0;bool ok=false;};
InferenceStats classify(const char* origin,const WindowInfo* live=nullptr,bool playManual=false) {
 InferenceStats stats;const uint32_t id=++inferenceId;
 for(size_t i=0;i<cfg::Values;++i)if(!isfinite(inferenceFrame[i])) {
  Serial.printf("event=INFERENCE_ERROR id=%lu reason=NONFINITE_INPUT\n",(unsigned long)id);
  setUi("Invalid input","No audio requested");return stats;
 }
 stats.inHash=hashFloats(inferenceFrame,cfg::Values);
 signal_t signal{};signal.total_length=cfg::Values;signal.get_data=frameGetData;
 ei_impulse_result_t result{};const uint32_t heapBefore=ESP.getFreeHeap();
 // Only the unchanged classifier is inside this wall interval.
 inferenceBusy=true;
 const uint64_t start=nowUs();const EI_IMPULSE_ERROR err=run_classifier(&signal,&result,false);const uint64_t end=nowUs();
 inferenceBusy=false;stats.wallUs=end-start;stats.dspUs=result.timing.dsp_us;stats.nnUs=result.timing.classification_us;
 if(err!=EI_IMPULSE_OK) {
  Serial.printf("event=INFERENCE_ERROR id=%lu code=%d wall_us=%llu\n",(unsigned long)id,int(err),(unsigned long long)stats.wallUs);
  setUi("Inference error","No audio requested");return stats;
 }
 float scores[cfg::Labels];
 for(size_t j=0;j<cfg::Labels;++j) {
  if(!result.classification[j].label||strcmp(result.classification[j].label,Codebook[j].label)!=0) {
   Serial.println("event=INFERENCE_ERROR reason=LABEL_ORDER_MISMATCH");setUi("Model label error","No audio requested");return stats;
  }
  scores[j]=result.classification[j].value;
 }
 const Ranking rank=rankScores(scores,cfg::Labels);
 if(!rank.valid){Serial.println("event=INFERENCE_ERROR reason=INVALID_SCORES");setUi("Invalid scores","No audio requested");return stats;}
 stats.ok=true;stats.best=rank.best;stats.top=rank.top;stats.outHash=hashFloats(scores,cfg::Labels);
 const Token& token=Codebook[rank.best];const bool doPlay=playManual&&live&&!sleepPending;
 if(doPlay)emitToken(rank.best,"LIVE_MANUAL",rank.top,live->lastUs);
 else setUi(token.kind==TokenKind::Space?"[space]":token.text,"SAVED / NOT LIVE",rank.best,rank.top);
 Serial.printf("event=INFERENCE id=%lu origin=%s label=%s score=%.8f runner_up=%.8f margin=%.8f decision=%s wall_us=%llu sdk_dsp_us=%llu sdk_nn_us=%llu input_fnv1a=%08lX output_fnv1a=%08lX heap_before=%u heap_after=%u min_heap=%u\n",
  (unsigned long)id,origin,token.label,rank.top,rank.second,rank.top-rank.second,doPlay?"MANUAL_ARGMAX":"REPORT_ONLY",
  (unsigned long long)stats.wallUs,(unsigned long long)stats.dspUs,(unsigned long long)stats.nnUs,
  (unsigned long)stats.inHash,(unsigned long)stats.outHash,unsigned(heapBefore),unsigned(ESP.getFreeHeap()),unsigned(ESP.getMinFreeHeap()));
 if(live)Serial.printf("event=WINDOW inference_id=%lu first_us=%llu last_us=%llu span_us=%llu request_to_model_done_us=%llu faults_at_snapshot=%lu\n",
  (unsigned long)id,(unsigned long long)live->firstUs,(unsigned long long)live->lastUs,
  (unsigned long long)(live->lastUs-live->firstUs),(unsigned long long)(end-manualRequestUs),(unsigned long)live->faults);
 if(scoresVerbose)for(size_t j=0;j<cfg::Labels;++j)Serial.printf("event=SCORE inference_id=%lu label=%s value=%.8f\n",(unsigned long)id,Codebook[j].label,scores[j]);
 return stats;
}

void replaySaved(bool three) {
 cancelCapture("SAVED_REPLAY");
 Serial.println("event=REPLAY scope=SAVED_TRAINING_SOURCE_NOT_LIVE_OR_TEST audio=NEVER_REQUESTED");
 InferenceStats runs[3];const unsigned count=three?3:1;
 for(unsigned run=0;run<count;++run) {
  for(size_t i=0;i<cfg::Samples;++i)for(size_t j=0;j<cfg::Axes;++j)inferenceFrame[i*cfg::Axes+j]=KNOWN_YOU[i][5+axisMap[j]];
  runs[run]=classify("SAVED_SOURCE");
  if(!runs[run].ok)return;
  audio.tick(millis());
 }
 if(three)Serial.printf("event=REPLAY_SUMMARY input_hash_stable=%u output_hash_stable=%u run1_wall_us=%llu warm_mean_wall_us=%.1f\n",
  unsigned(runs[0].inHash==runs[1].inHash&&runs[1].inHash==runs[2].inHash),
  unsigned(runs[0].outHash==runs[1].outHash&&runs[1].outHash==runs[2].outHash),
  (unsigned long long)runs[0].wallUs,double(runs[1].wallUs+runs[2].wallUs)/2.0);
 resetWindow();
}
void requestManual(ManualMode mode) {
 if(mode==ManualMode::Inference&&audio.enabled()&&!audio.ready()) {
  Serial.println("event=CONTROL action=CAPTURE_WAIT reason=AUDIO_STARTING");setUi("Audio starting...","Wait for Manual ready");return;
 }
 if(sleepPending||manualMode!=ManualMode::None||inferenceBusy) {
  Serial.println("event=CONTROL action=CAPTURE_IGNORED reason=BUSY_OR_SLEEP_PENDING no_queue=1");return;
 }
 if(!imuOK||!acquisitionHandle){Serial.println("event=CONTROL action=MANUAL_DENIED reason=IMU_UNAVAILABLE");setUi("IMU unavailable","Check sensor supply");return;}
 audio.stop(millis()); // Stop any old clip at capture START, not after the new result.
 manualMode=mode;manualRequestUs=nowUs();
 portENTER_CRITICAL(&dataMux);windows.arm();portEXIT_CRITICAL(&dataMux);
 setUi("Sampling gesture...",mode==ManualMode::Csv?"CSV / NO PLAYBACK":"One window / 100 Hz");
 Serial.printf("event=CAPTURE source=FRESH_MANUAL settle_frames=15 rows=150 expected_rate_hz=100 audio_on_result=%u\n",unsigned(mode==ManualMode::Inference));
}
void pollWindows() {
 if(sleepPending||manualMode==ManualMode::None)return;
 WindowInfo info;bool ready=false,bad=false;
 portENTER_CRITICAL(&dataMux);
 bad=windows.failed();ready=windows.copy(inferenceFrame,frameOffsets,info);
 portEXIT_CRITICAL(&dataMux);
 if(bad) {
  manualMode=ManualMode::None;resetWindow();Serial.println("event=ACQUISITION_FAULT reason=INVALID_OR_MISSED_SAMPLE request_aborted=1");
  setUi("Sample timing fault","Double BOOT to retry");return;
 }
 if(!ready) {
  if(nowUs()-manualRequestUs>cfg::ManualTimeoutUs) {
   manualMode=ManualMode::None;resetWindow();Serial.println("event=ACQUISITION_FAULT reason=MANUAL_TIMEOUT no_inference_or_audio=1");
   setUi("No valid window","Double BOOT to retry");
  }
  return;
 }
 const ManualMode pending=manualMode;manualMode=ManualMode::None;
 if(pending==ManualMode::Csv) {
  Serial.print("timestamp_us");for(size_t j=0;j<cfg::Axes;++j){Serial.print(',');Serial.print(AxisNames[axisMap[j]]);}Serial.println();
  for(size_t i=0;i<cfg::Samples;++i){Serial.print(frameOffsets[i]);for(size_t j=0;j<cfg::Axes;++j){Serial.print(',');Serial.print(inferenceFrame[i*cfg::Axes+j],6);}Serial.println();}
  setUi("CSV complete","NO inference or audio");
 } else classify("LIVE_MANUAL",&info,true);
 resetWindow();
}

void printStatus() {
 Snapshot sample;size_t rows;uint32_t faults;
 portENTER_CRITICAL(&dataMux);sample=latest;rows=windows.size();faults=windows.faults();portEXIT_CRITICAL(&dataMux);
 Serial.printf("event=STATUS version=%s mode=MANUAL_ONLY project=%lu labels=36 axes=16 samples=150 sample_us=10000 cpu_mhz=%u\n",cfg::Version,(unsigned long)EI_CLASSIFIER_PROJECT_ID,unsigned(getCpuFrequencyMhz()));
 Serial.printf("event=STATUS_SENSOR imu_ok=%u address=0x%02X who=0x%02X valid=%u capture_pending=%u buffered_rows=%u acquisition_faults=%lu missed_ticks=%lu oled=%u\n",unsigned(imuOK),unsigned(imuAddress),unsigned(imuWho),unsigned(sample.valid),unsigned(manualMode!=ManualMode::None),unsigned(rows),(unsigned long)faults,(unsigned long)sample.missed,unsigned(oledOK));
 Serial.printf("event=STATUS_AUDIO enabled=%u command_ready=%u reported_total_files=%d volume=%u busy=%u initialising=%u mapped_tracks=35 file_count_not_a_play_gate=1\n",unsigned(audio.enabled()),unsigned(audio.ready()),audio.files(),unsigned(audio.volume()),unsigned(audio.busy()),unsigned(audio.initialisingNow()));
 Serial.println("event=STATUS_CONTROL button=BOOT_GPIO0 double_press=CAPTURE hold_ms=4000 sleep_after_release=1 EN=RESET no_score_margin_stability_or_repeat_gate=1");
 Serial.println("event=LIMIT winner_may_be_wrong=1 no_trained_idle=1 UART_commands_not_audible_onset=1 deep_sleep_not_whole_system_poweroff=1");
}
void printHelp() {
 Serial.println("\nIMU36 MANUAL DEMO. Existing model/feature construction retained.");
 Serial.println(" BOOT twice: one NEW capture, one argmax, mapped OLED + MP3.");
 Serial.println(" BOOT held >=4s: release to enter deep sleep. BOOT wakes. EN resets.");
 Serial.println(" Audio enabled at startup, volume 25/30. Existing mp3/0001..0035 required.");
 Serial.println(" No automatic recognition, confidence threshold, stability vote or repeat latch.");
 Serial.println(" Commands for isolated bench use only: p status; r capture+play; x cancel/stop;");
 Serial.println(" d fresh CSV; t/k saved report-only replay; audio on/off/init; volume N;");
 Serial.println(" out LABEL; repeat; scores; v; clear; sleep; h.");
 Serial.println(" Never send simultaneous USB commands with DFPlayer connected; retain isolation.");
 Serial.println(" Do not hold BOOT while applying power or pressing EN (download-mode strap).");
}
void executeCommand(char* line) {
 if(!strcmp(line,"p")){printStatus();return;}
 if(!strcmp(line,"h")||!strcmp(line,"?")){printHelp();return;}
 if(!strcmp(line,"a")){Serial.println("event=CONTROL action=AUTO_DISABLED use_double_BOOT_or_r=1");return;}
 if(!strcmp(line,"x")){cancelCapture("SERIAL");return;}
 if(!strcmp(line,"r")){requestManual(ManualMode::Inference);return;}
 if(!strcmp(line,"d")){requestManual(ManualMode::Csv);return;}
 if(!strcmp(line,"t")||!strcmp(line,"k")){replaySaved(!strcmp(line,"k"));return;}
 if(!strcmp(line,"scores")){scoresVerbose=!scoresVerbose;return;}
 if(!strcmp(line,"v")){valuesVerbose=!valuesVerbose;return;}
 if(!strcmp(line,"audio on")||!strcmp(line,"audio off")){audio.enable(!strcmp(line,"audio on"),millis());uiDirty=true;return;}
 if(!strcmp(line,"audio init")){cancelCapture("AUDIO_REINIT");audio.begin(millis(),true);setUi("Audio starting...","Manual demo / wait");return;}
 if(!strcmp(line,"sleep")){sleepPending=true;cancelCapture("SLEEP");setUi("Sleep requested","Release BOOT to sleep");return;}
 if(!strncmp(line,"volume ",7)) {
  char* end=nullptr;const long value=strtol(line+7,&end,10);
  if(end==line+7||*end||value<0||value>cfg::MaxVolume||!audio.setVolume(unsigned(value)))Serial.println("event=COMMAND_ERROR reason=VOLUME_RANGE_0_TO_30");
  return;
 }
 if(!strncmp(line,"out ",4)) {
  const int index=tokenIndex(line+4);
  if(index<0){Serial.println("event=COMMAND_ERROR reason=UNKNOWN_SOURCE_LABEL");return;}
  cancelCapture("MANUAL_MAPPING",false);emitToken(index,"MANUAL_MAPPING");return;
 }
 if(!strcmp(line,"repeat")) {
  if(lastOutputIndex<0){Serial.println("event=COMMAND_ERROR reason=NO_PREVIOUS_OUTPUT");return;}
  emitToken(lastOutputIndex,"MANUAL_REPEAT");return;
 }
 if(!strcmp(line,"clear")){lastOutputIndex=-1;cancelCapture("CLEAR");return;}
 Serial.println("event=COMMAND_ERROR reason=UNKNOWN_COMMAND");
}
void processSerial() {
 static char line[80];static size_t length=0;static bool overflow=false;
 while(Serial.available()) {
  const char c=char(Serial.read());
  if(c=='\r'||c=='\n') {
   if(overflow){Serial.println("event=COMMAND_ERROR reason=LINE_TOO_LONG");overflow=false;length=0;continue;}
   while(length&&line[length-1]==' ')--length;
   line[length]='\0';
   if(length)executeCommand(line);
   length=0;
  } else if(c>=32&&c<=126) {
   if(length+1<sizeof line)line[length++]=c;else overflow=true;
  }
 }
}
// Enter only with BOOT released: ext0 is level-sensitive and a held button
// would otherwise wake the ESP32 immediately. External supply rails stay on.
void enterDeepSleep() {
 if(digitalRead(cfg::Button)==LOW)return;
 sleepPending=true;manualMode=ManualMode::None;resetWindow();
 if(sampleTimer)esp_timer_stop(sampleTimer);
 acquisitionParked.store(false);parkAcquisition.store(true);
 if(acquisitionHandle) {
  xTaskNotifyGive(acquisitionHandle);
  const uint32_t until=millis();
  while(!acquisitionParked.load()&&uint32_t(millis()-until)<500)delay(1);
  if(!acquisitionParked.load()) {
   parkAcquisition.store(false);sleepPending=false;
   if(sampleTimer)esp_timer_start_periodic(sampleTimer,cfg::SampleUs);
   Serial.println("event=SLEEP_ABORT reason=ACQUISITION_NOT_QUIESCENT");setUi("Sleep cancelled","Sampling task busy");return;
  }
 }
 // Best-effort module stop + standby, spaced by the driver's 100ms UART gap.
 audio.requestStandby(millis());const uint32_t drainAt=millis();
 while(!audio.standbySent()&&uint32_t(millis()-drainAt)<350){audio.tick(millis());delay(1);}
 dfSerial.flush();
 // The acquisition task has acknowledged parking; it cannot own/use I2C now.
 xSemaphoreTake(busMutex,portMAX_DELAY);
 if(imuOK){Wire.beginTransmission(imuAddress);Wire.write(uint8_t(0x6B));Wire.write(uint8_t(0x41));const uint8_t status=Wire.endTransmission();Serial.printf("event=SLEEP_IMU sleep_register_write_status=%u\n",unsigned(status));}
 if(oledOK){oled.ssd1306_command(SSD1306_DISPLAYOFF);oled.ssd1306_command(SSD1306_CHARGEPUMP);oled.ssd1306_command(0x10);}
 xSemaphoreGive(busMutex);
 Serial.println("event=SLEEP ESP32_DEEP_SLEEP external_rails_still_powered=1 wake=BOOT_GPIO0_LOW release_button_now=1");
 Serial.flush();dfSerial.end();Wire.end();
 pinMode(cfg::DfTx,INPUT);pinMode(cfg::DfRx,INPUT); // avoid driving a separately powered/off module
 const gpio_num_t wakePin=static_cast<gpio_num_t>(cfg::Button);
 rtc_gpio_init(wakePin);rtc_gpio_set_direction(wakePin,RTC_GPIO_MODE_INPUT_ONLY);
 rtc_gpio_pullup_en(wakePin);rtc_gpio_pulldown_dis(wakePin);
 esp_sleep_disable_wakeup_source(ESP_SLEEP_WAKEUP_ALL);
 const esp_err_t wakeError=esp_sleep_enable_ext0_wakeup(wakePin,0);
 if(wakeError!=ESP_OK){Serial.begin(cfg::SerialBaud);Serial.println("event=SLEEP_FATAL reason=WAKE_CONFIGURATION restarting=1");ESP.restart();return;}
 uint32_t releasedAt=millis();
 while(uint32_t(millis()-releasedAt)<cfg::DebounceMs){if(rtc_gpio_get_level(wakePin)==0)releasedAt=millis();delay(1);}
 esp_deep_sleep_start(); // normal wake reruns setup, including still-IMU gyro zeroing
}
void processButton() {
 const ButtonEvent event=button.update(millis(),digitalRead(cfg::Button)==LOW);buttonDown=button.down();
 if(event==ButtonEvent::SleepHold) {
  sleepPending=true;cancelCapture("BOOT_LONG_HOLD");setUi("Release BOOT","Entering deep sleep");
 } else if(event==ButtonEvent::DoubleClick)requestManual(ManualMode::Inference);
 // SleepReleased needs no special second action: sleepPending is consumed below.
 if(sleepPending&&!buttonDown&&digitalRead(cfg::Button)==HIGH)enterDeepSleep();
}
void updateDisplay() {
 if(!oledOK)return;
 if(screen.tick()&&displayOutputId) {
  const uint64_t done=nowUs();
  Serial.printf("event=OLED_TRANSFER_DONE output_id=%lu timestamp_us=%llu window_end_to_display_done_us=%llu not_sign_onset_latency=1\n",
   (unsigned long)displayOutputId,(unsigned long long)done,(unsigned long long)(displayWindowEndUs?done-displayWindowEndUs:0));
  displayOutputId=0;
 }
 if(screen.error()){oledOK=false;Serial.println("event=DISPLAY_ERROR sensor_sampling_continues=1");return;}
 if(screen.busy()||!uiDirty)return;
 oled.clearDisplay();oled.setTextSize(1);oled.setTextColor(SSD1306_WHITE);oled.setTextWrap(false);
 oled.setCursor(0,0);oled.printf("MANUAL AUD:%s",audio.enabled()?"ON":"OFF");
 drawYoruba(oled,0,13,ui.text,SSD1306_WHITE);
 oled.setCursor(0,37);
 if(ui.rawIndex>=0){oled.print(Codebook[ui.rawIndex].label);if(ui.rawScore>=0)oled.printf(" %.1f%%",ui.rawScore*100);else oled.print(" / mapped");}
 else oled.print(imuOK?"150 x 16 / 100Hz":"IMU unavailable");
 oled.setCursor(0,52);oled.print(ui.note);
 displayOutputId=ui.outputId;displayWindowEndUs=ui.windowEndUs;ui.outputId=0;ui.windowEndUs=0;
 uiDirty=false;screen.start();
}
void updateSlowValues() {
 if(!valuesVerbose||uint32_t(millis()-lastValueLogMs)<500)return;
 lastValueLogMs=millis();Snapshot s;
 portENTER_CRITICAL(&dataMux);s=latest;portEXIT_CRITICAL(&dataMux);
 Serial.printf("event=LIVE_VALUES valid=%u timestamp_us=%llu missed=%lu",unsigned(s.valid),(unsigned long long)s.atUs,(unsigned long)s.missed);
 for(size_t j=0;j<cfg::Axes;++j)Serial.printf(" %s=%.6f",AxisNames[j],s.axes[j]);
 Serial.println();
}


void monitorAcquisitionHealth() {
 static uint32_t checked=0;const uint32_t now=millis();if(uint32_t(now-checked)<1000)return;checked=now;
 if(manualMode==ManualMode::None)return;
 Snapshot sample;portENTER_CRITICAL(&dataMux);sample=latest;portEXIT_CRITICAL(&dataMux);
 if(!sample.atUs||!sample.valid||nowUs()-sample.atUs>500000) {
  manualMode=ManualMode::None;resetWindow();setUi("Sensor data fault","Double BOOT to retry");
  Serial.println("event=ACQUISITION_FAULT reason=STALE_OR_INVALID_SENSOR no_audio_requested=1");
 }
}

void setup() {
 Serial.begin(cfg::SerialBaud);delay(400);
 Serial.printf("\nevent=BOOT version=%s validation=NOT_YET_PHYSICAL mode=MANUAL_ONLY audio_default=ON volume=25\n",cfg::Version);
 if(!configureAxisMap(EI_CLASSIFIER_FUSION_AXES_STRING,axisMap)) {
  Serial.println("event=FATAL reason=MODEL_AXIS_MISMATCH");while(true)delay(1000);
 }
 for(size_t j=0;j<cfg::Labels;++j)if(strcmp(ei_classifier_inferencing_categories[j],Codebook[j].label)!=0) {
  Serial.println("event=FATAL reason=MODEL_LABEL_ORDER_MISMATCH");while(true)delay(1000);
 }
 rtc_gpio_deinit(static_cast<gpio_num_t>(cfg::Button));
 pinMode(cfg::Button,INPUT_PULLUP);busMutex=xSemaphoreCreateMutex();
 if(!busMutex){Serial.println("event=FATAL reason=I2C_MUTEX_ALLOCATION");while(true)delay(1000);}
 Wire.begin(cfg::Sda,cfg::Scl,cfg::I2cHz);Wire.setTimeOut(20);
 for(uint8_t a=0x3C;a<=0x3D;++a){Wire.beginTransmission(a);if(Wire.endTransmission()==0){oledAddress=a;break;}}
 if(oledAddress)oledOK=oled.begin(SSD1306_SWITCHCAPVCC,oledAddress,false,false);
 screen.attach(oledAddress,busMutex);
 if(oledOK) {
  // Full transfer is allowed only here, before acquisition starts.
  oled.clearDisplay();oled.setTextSize(1);oled.setTextColor(SSD1306_WHITE);oled.setCursor(0,0);
  oled.println("IMU36 MANUAL DEMO");oled.println("Keep IMU still");oled.println("Gyro zeroing...");oled.println("Audio ON / volume25");oled.display();
 }
 for(uint8_t a=0x68;a<=0x69;++a) {
  if(imu.begin(a,&Wire,100)){imuAddress=a;imuWho=imu.deviceId();imuOK=true;break;}
  Serial.printf("event=IMU_PROBE address=0x%02X who=0x%02X status=%s\n",unsigned(a),unsigned(imu.deviceId()),imu.lastError());
 }
 if(imuOK) {
  double sums[3]{};unsigned valid=0;sensors_event_t a{},g{},t{};
  for(unsigned k=0;k<200;++k) {
   if(imu.getEvent(&a,&g,&t)&&isfinite(g.gyro.x)&&isfinite(g.gyro.y)&&isfinite(g.gyro.z)) {
    sums[0]+=g.gyro.x;sums[1]+=g.gyro.y;sums[2]+=g.gyro.z;++valid;
   }
   delay(10);
  }
  if(valid<50)imuOK=false;
  if(valid)for(unsigned j=0;j<3;++j)gyroBias[j]=float(sums[j]/valid);
  if(imuOK&&!motion.beginFromGravity(a.acceleration.x,a.acceleration.y,a.acceleration.z))imuOK=false;
  Serial.printf("event=GYRO_ZERO valid_rows=%u bias_rad_s=%.8f,%.8f,%.8f still_startup_required=1\n",valid,gyroBias[0],gyroBias[1],gyroBias[2]);
 }
 dfSerial.begin(9600,SERIAL_8N1,cfg::DfRx,cfg::DfTx);audio.begin(millis(),true); // reset also wakes the module after its standby command
 if(imuOK) {
  if(xTaskCreatePinnedToCore(acquisitionTask,"Glove100Hz",6144,nullptr,3,&acquisitionHandle,0)!=pdPASS) {
   Serial.println("event=FATAL reason=ACQUISITION_TASK_ALLOCATION");while(true)delay(1000);
  }
  esp_timer_create_args_t args{};args.callback=timerNotify;args.name="Glove100Hz";
  if(esp_timer_create(&args,&sampleTimer)!=ESP_OK||esp_timer_start_periodic(sampleTimer,cfg::SampleUs)!=ESP_OK) {
   Serial.println("event=FATAL reason=SAMPLE_TIMER_CREATION");while(true)delay(1000);
  }
 }
 printHelp();printStatus();
 button.begin(millis(),digitalRead(cfg::Button)==LOW);
 setUi(imuOK?"Audio starting...":"IMU unavailable",imuOK?"Wait for Manual ready":"Check sensor supply");
}
void loop() {
 processButton();processSerial();audio.tick(millis());
 if(!startupReadyShown&&audio.ready()){startupReadyShown=true;setUi(imuOK?"Manual ready":"IMU unavailable",imuOK?"BOOT twice: capture":"Check sensor supply");}
 pollWindows();audio.tick(millis());monitorAcquisitionHealth();updateDisplay();updateSlowValues();
 delay(1);
}
