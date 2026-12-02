#pragma once
#include <stdint.h>
#include <stddef.h>

// Manual demonstration controls. EN remains the hardware reset input.
namespace cfg {
constexpr int Sda=21, Scl=22, Button=14, DfRx=16, DfTx=17;
constexpr uint32_t I2cHz=100000, SampleUs=10000;
constexpr size_t Axes=16, Samples=150, Values=Axes*Samples, Labels=36;
constexpr size_t Hop=1; // no rolling classification: one explicitly armed window
constexpr uint8_t SettleFrames=15;
constexpr bool AudioAtBoot=true;
// User-requested startup volume: 25 out of the DFPlayer's 0..30 range.
// Volume is not a measured watt/power limiter for the 16-ohm, 0.5-W speaker.
constexpr uint8_t InitialVolume=30, MaxVolume=30;
constexpr uint32_t DebounceMs=35, DoubleClickGapMs=450, TapMaxMs=650, SleepHoldMs=4000;
constexpr uint64_t ManualTimeoutUs=6000000;
constexpr uint32_t PlaybackTimeoutMs=12000, PendingPlayTimeoutMs=1000;
constexpr uint32_t SerialBaud=115200;
constexpr const char* Version="IMU36-manual-demo-1.0.0";
}
