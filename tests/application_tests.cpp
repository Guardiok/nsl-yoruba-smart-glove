#include <cassert>
#include <cstdio>
#include <cstring>
#include <vector>
#include "../src/main.cpp"
// ACTUAL application TU; all board/classifier/sleep calls are mocked.
// These checks are not physical timing, recognition, current or audible results.
static unsigned groups=0;
void pass(const char* s){++groups;std::printf("PASS APP %s\n",s);}
void feedOne(){float row[16]{};row[0]=float(fakeTimeUs/10000);row[9]=9.8f;windows.push(row,fakeTimeUs,true);latest.valid=true;latest.atUs=fakeTimeUs;}
void feed(unsigned n){for(unsigned i=0;i<n;++i){fakeTimeUs+=10000;feedOne();audio.tick(millis());}}
unsigned countCommand(uint8_t c){unsigned n=0;for(const auto& p:dfSerial.packets)if(p.size()==10&&p[3]==c)++n;return n;}
void command(const char* c){char b[80];snprintf(b,sizeof b,"%s",c);executeCommand(b);}
void resetForLive(){
 manualMode=ManualMode::None;sleepPending=inferenceBusy=false;lastOutputIndex=-1;fakeCalls=0;outputId=0;inferenceId=0;
 fakeWinner=2;fakeTop=.18f;fakeSecond=.17f;fakeModelError=false;fakeButton=HIGH;buttonDown=false;
 imuOK=true;acquisitionHandle=reinterpret_cast<void*>(1);configureAxisMap(EI_CLASSIFIER_FUSION_AXES_STRING,axisMap);
 fakeDuringInference=feedOne;resetWindow();parkAcquisition=false;acquisitionParked=false;fakeNotifyHook=nullptr;
 audio.begin(millis());const uint64_t at=fakeTimeUs;
 for(unsigned t=0;t<=3000;t+=20){fakeTimeUs=at+uint64_t(t)*1000;audio.tick(millis());}
 dfSerial.packets.clear();Serial.text.clear();
}
void testManualLowScoreAndRepeats(){
 resetForLive();feed(220);pollWindows();assert(fakeCalls==0&&outputId==0); // idle NEVER classifies
 const uint64_t requested=fakeTimeUs;command("r");assert(manualMode==ManualMode::Inference);
 feed(164);pollWindows();assert(fakeCalls==0&&outputId==0);feed(1);pollWindows();audio.tick(millis());
 assert(fakeCalls==1&&outputId==1&&lastOutputIndex==tokenIndex("c"));assert(ui.rawScore==.18f);
 assert(countCommand(0x12)==1&&dfSerial.packets.back()[6]==5);
 assert(std::strstr(Serial.text.c_str(),"decision=MANUAL_ARGMAX"));assert(manualRequestUs==requested);
 feed(300);pollWindows();assert(fakeCalls==1&&outputId==1);
 command("r");feed(165);pollWindows();audio.tick(millis());
 assert(fakeCalls==2&&outputId==2&&countCommand(0x12)==2); // exact same label is intentional repeat
 assert(std::strstr(Serial.text.c_str(),"REPEAT_HELD")==nullptr);
 pass("manual ONLY / fresh single window / .18 score and .01 margin accepted / same-label replays");
}
void testBusyAndFreeze(){
 resetForLive();requestManual(ManualMode::Inference);const uint64_t requested=manualRequestUs;
 feed(100);command("r");assert(manualRequestUs==requested&&windows.size()==85); // no queued second capture
 feed(65);WindowInfo info;float copy[cfg::Values];assert(windows.copy(copy,nullptr,info));const float first=copy[0];
 feed(300);pollWindows();assert(fakeCalls==1&&outputId==1&&inferenceFrame[0]==first);
 assert(std::strstr(Serial.text.c_str(),"CAPTURE_IGNORED"));pass("busy requests ignored; FIRST completed window frozen, not replaced with newer idle data");
}
void testSavedCsvAndSilentV(){
 resetForLive();const unsigned before=countCommand(0x12);command("t");command("k");assert(fakeCalls==4&&outputId==0&&countCommand(0x12)==before);
 command("d");feed(165);pollWindows();assert(fakeCalls==4&&outputId==0);
 fakeWinner=tokenIndex("v");command("r");feed(165);pollWindows();audio.tick(millis());
 assert(outputId==1&&lastOutputIndex==tokenIndex("v")&&countCommand(0x12)==before);
 assert(std::strstr(Serial.text.c_str(),"audio=SILENT_SPACE"));pass("saved/CSV never speak; preserved V is intentionally silent");
}
void testFaultsTimeoutAndCancel(){
 resetForLive();command("r");float row[16]{};fakeTimeUs+=10000;windows.push(row,fakeTimeUs,false);pollWindows();
 assert(manualMode==ManualMode::None&&fakeCalls==0&&outputId==0);feed(300);pollWindows();assert(fakeCalls==0);
 command("r");fakeTimeUs+=cfg::ManualTimeoutUs+1;pollWindows();assert(manualMode==ManualMode::None&&fakeCalls==0);
 command("r");feed(50);command("x");feed(200);pollWindows();assert(fakeCalls==0&&outputId==0);
 command("r");feed(165);fakeModelError=true;pollWindows();assert(fakeCalls==1&&outputId==0&&countCommand(0x12)==0);
 pass("fault/timeout/cancel/classifier error never invent a result or audio");
}
void testControlsAndVolume(){
 resetForLive();assert(audio.enabled()&&audio.volume()==30&&audio.files()==-1);
 command("a");feed(300);pollWindows();assert(fakeCalls==0&&outputId==0);
 command("out c");audio.tick(millis());assert(countCommand(0x12)==1&&dfSerial.packets.back()[6]==5);
 command("out q");audio.tick(millis());fakeTimeUs+=100000;audio.tick(millis());fakeTimeUs+=100000;audio.tick(millis());assert(countCommand(0x12)==2&&dfSerial.packets.back()[6]==8);
 command("volume 31");assert(audio.volume()==30);command("volume 20");assert(audio.volume()==20);
 const std::string text(100,'a');for(char c:text)Serial.rx.push_back(uint8_t(c));Serial.rx.push_back('\n');processSerial();
 assert(std::strstr(Serial.text.c_str(),"LINE_TOO_LONG"));pass("audio defaults ON at30; file-count reply not required; AUTO command disabled; latest mapping replaces audio");
}
void testStartupWait(){
 resetForLive();audio.begin(millis());command("r");assert(manualMode==ManualMode::None&&fakeCalls==0);
 const uint64_t at=fakeTimeUs;for(unsigned t=0;t<=3000;t+=20){fakeTimeUs=at+uint64_t(t)*1000;audio.tick(millis());}
 command("r");assert(manualMode==ManualMode::Inference);
 pass("initial warmup is explicit; first accepted capture does not silently lose speech to startup");
}
void testButtonConnection(){
 resetForLive();button.begin(millis(),false);const uint64_t start=fakeTimeUs;
 for(unsigned t=0;t<600;++t){fakeTimeUs=start+uint64_t(t)*1000;fakeButton=((t>=10&&t<100)||(t>=220&&t<310))?LOW:HIGH;processButton();}
 assert(manualMode==ManualMode::Inference&&outputId==0);
 pass("actual processButton routes exactly one double-click to capture");
}
void testDeepSleepPreparation(){
 resetForLive();manualMode=ManualMode::None;busMutex=reinterpret_cast<void*>(1);oledOK=true;imuAddress=0x68;
 fakeNotifyHook=[](){acquisitionParked=true;};Wire.writes.clear();oled.commands.clear();
 bool slept=false;try{enterDeepSleep();}catch(const FakeDeepSleep&){slept=true;}
 assert(slept&&fakeWakePin==14&&fakeWakeLevel==0&&parkAcquisition&&acquisitionParked);
 assert(countCommand(0x0A)==1&&countCommand(0x12)==0);
 bool imuSleep=false;for(const auto& w:Wire.writes)if(w.size()==2&&w[0]==0x6B&&w[1]==0x41)imuSleep=true;
 assert(imuSleep);assert(oled.commands.size()==3&&oled.commands[0]==SSD1306_DISPLAYOFF);
 assert(!audio.enabled()&&manualMode==ManualMode::None);fakeNotifyHook=nullptr;
 pass("sleep parks sampler before I2C, sends DFPlayer standby, IMU sleep/OLED off, sets external GPIO14-low wake");
}
void testSleepAbortAndHeldButton(){
 resetForLive();busMutex=reinterpret_cast<void*>(1);oled.commands.clear();fakeButton=LOW;
 const unsigned sleeps=fakeSleepCount;enterDeepSleep();assert(fakeSleepCount==int(sleeps));fakeButton=HIGH;
 enterDeepSleep();assert(fakeSleepCount==int(sleeps)&&!parkAcquisition&&!sleepPending&&oled.commands.empty());
 pass("held capture button cannot enter level-triggered sleep; unacknowledged sampler causes safe sleep abort");
}
void testChunkedDisplay(){
 resetForLive();oledOK=true;busMutex=reinterpret_cast<void*>(1);screen.attach(0x3C,busMutex);Wire.writes.clear();
 setUi("Ẹ jọ̀wọ́","Result / audio sent",tokenIndex("please"),.21f);
 const unsigned before=oled.fullDisplayCalls;
 for(unsigned i=0;i<80;++i){fakeTimeUs+=1000;updateDisplay();}
 assert(!screen.busy()&&oled.fullDisplayCalls==before&&oled.bitmapCalls>0);
 assert(Wire.writes.size()==65);for(const auto& w:Wire.writes)assert(w.size()<=17);
 pass("runtime OLED retains bounded 16-byte chunks and Yoruba bitmap text");
}
int main(){testManualLowScoreAndRepeats();testBusyAndFreeze();testSavedCsvAndSilentV();testFaultsTimeoutAndCancel();testControlsAndVolume();testStartupWait();testButtonConnection();testDeepSleepPreparation();testSleepAbortAndHeldButton();testChunkedDisplay();std::printf("ALL %u APPLICATION GROUPS PASSED (board/classifier/sleep MOCKED, NOT physical validation).\n",groups);}
