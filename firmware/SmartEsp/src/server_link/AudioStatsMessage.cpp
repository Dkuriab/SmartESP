#include "AudioStatsMessage.h"

#include <math.h>

namespace {

float tenths(float value) {
  return roundf(value * 10.0f) / 10.0f;
}

float thousandths(float value) {
  return roundf(value * 1000.0f) / 1000.0f;
}

}  // namespace

void encodeAudioStats(const ClientEvent& event, JsonDocument& doc) {
  const AudioStatsReport& r = event.audio;
  doc.remove("turn");
  doc["playing"] = r.playing;
  doc["samples"] = r.samples;
  doc["mic_rms"] = tenths(r.micRms);
  doc["mic_peak"] = tenths(r.micPeak);
  doc["mic_clip"] = r.micClipped;
  doc["ref_rms"] = tenths(r.refRms);
  doc["ref_clip"] = r.refClipped;
  doc["clean_rms"] = tenths(r.cleanRms);
  doc["wake_max"] = thousandths(r.wakeMax);
  doc["wake_raw"] = thousandths(r.wakeRawMax);
  doc["cutoff"] = thousandths(r.wakeCutoff);
  doc["delay_ms"] = r.delayMs;
}
