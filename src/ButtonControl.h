#pragma once
#include <stdint.h>
#include "Config.h"
namespace glove {
enum class ButtonEvent {None,DoubleClick,SleepHold,SleepReleased};
// Active-low BOOT input. A long second press NEVER becomes a capture first.
// All elapsed arithmetic is unsigned so a millis() rollover is supported.
class ButtonControl {
 bool rawDown=false,stableDown=false,ignoreRelease=false;
 bool firstTap=false,secondPress=false,longHeld=false;
 uint32_t changedAt=0,pressedAt=0,releasedAt=0;
 public:
 void begin(uint32_t now,bool down=false) {
  rawDown=stableDown=down;ignoreRelease=down;firstTap=secondPress=longHeld=false;
  changedAt=pressedAt=releasedAt=now;
 }
 bool down() const{return stableDown;}
 ButtonEvent update(uint32_t now,bool downNow) {
  if(downNow!=rawDown){rawDown=downNow;changedAt=now;}
  if(rawDown!=stableDown&&uint32_t(now-changedAt)>=cfg::DebounceMs) {
   stableDown=rawDown;
   if(stableDown) {
    pressedAt=now;longHeld=false;
    secondPress=firstTap&&uint32_t(now-releasedAt)<=cfg::DoubleClickGapMs;
    if(!secondPress)firstTap=false;
   } else {
    if(ignoreRelease){ignoreRelease=false;firstTap=secondPress=false;return ButtonEvent::None;}
    if(longHeld){longHeld=false;firstTap=secondPress=false;return ButtonEvent::SleepReleased;}
    if(uint32_t(now-pressedAt)>cfg::TapMaxMs){firstTap=secondPress=false;return ButtonEvent::None;}
    if(secondPress){firstTap=secondPress=false;return ButtonEvent::DoubleClick;}
    firstTap=true;releasedAt=now;
   }
  }
  if(stableDown&&rawDown&&!ignoreRelease&&!longHeld&&uint32_t(now-pressedAt)>=cfg::SleepHoldMs) {
   longHeld=true;firstTap=secondPress=false;return ButtonEvent::SleepHold;
  }
  if(!stableDown&&firstTap&&uint32_t(now-releasedAt)>cfg::DoubleClickGapMs)firstTap=false;
  return ButtonEvent::None;
 }
};
}
