#include "AudioStats.h"

#include <math.h>

namespace {

constexpr int32_t CLIP_LEVEL = 32000;  // |x| не меньше — считаем отсчёт обрезанным
constexpr float SILENCE_DB = -100.0f;
constexpr float FULL_SCALE = 32768.0f;

// Среднеквадратичный уровень, дБFS; пусто или тишина — SILENCE_DB.
float rmsDb(uint64_t squares, uint32_t samples) {
  if (samples == 0 || squares == 0) {
    return SILENCE_DB;
  }
  const double meanSquare = static_cast<double>(squares) / samples;
  const float db = static_cast<float>(10.0 * log10(meanSquare / (FULL_SCALE * FULL_SCALE)));
  return db < SILENCE_DB ? SILENCE_DB : db;
}

float peakDb(int32_t peak) {
  if (peak <= 0) {
    return SILENCE_DB;
  }
  const float db = 20.0f * log10f(peak / FULL_SCALE);
  return db < SILENCE_DB ? SILENCE_DB : db;
}

}  // namespace

void AudioStats::begin(const AudioStatsConfig& config) {
  config_ = config;
  reporting_ = false;
  hasPending_ = false;
  clear();
}

void AudioStats::addInput(const int16_t* mic, const int16_t* ref, size_t samples) {
  int32_t refPeak = 0;
  for (size_t i = 0; i < samples; i++) {
    const int32_t m = mic[i];
    const int32_t r = ref[i];
    micSquares_ += static_cast<uint32_t>(m * m);
    refSquares_ += static_cast<uint32_t>(r * r);
    const int32_t micAbs = m < 0 ? -m : m;
    const int32_t refAbs = r < 0 ? -r : r;
    if (micAbs > micPeak_) micPeak_ = micAbs;
    if (refAbs > refPeak) refPeak = refAbs;
    micClipped_ += micAbs >= CLIP_LEVEL;
    refClipped_ += refAbs >= CLIP_LEVEL;
  }
  samples_ += samples;
  if (refPeak >= config_.refActiveLevel) {
    refHeard_ = true;
  }
}

void AudioStats::addClean(const int16_t* pcm, size_t samples) {
  for (size_t i = 0; i < samples; i++) {
    const int32_t x = pcm[i];
    cleanSquares_ += static_cast<uint32_t>(x * x);
  }
  cleanSamples_ += samples;
}

void AudioStats::addWakeScore(float mean, float raw) {
  if (mean > wakeMax_) wakeMax_ = mean;
  if (raw > wakeRawMax_) wakeRawMax_ = raw;
}

void AudioStats::setPlaying(bool playing) {
  playing_ = playing;
}

void AudioStats::setEchoDelay(uint32_t ms) {
  delayMs_ = static_cast<uint16_t>(ms > 0xFFFF ? 0xFFFF : ms);
}

void AudioStats::loop(uint32_t nowMs) {
  const bool active = playing_ || refHeard_;
  refHeard_ = false;
  if (!reporting_) {
    if (!active) {
      clear();  // покой: окна не идут, копить нечего
      return;
    }
    reporting_ = true;  // накопленное с прошлого loop() — уже в первом окне
    windowStartMs_ = nowMs;
  }
  if (active) {
    lastActiveMs_ = nowMs;
    windowPlaying_ = true;
  }
  if (nowMs - windowStartMs_ < config_.periodMs) {
    return;
  }
  finishWindow();
  windowStartMs_ = nowMs;
  if (!active && nowMs - lastActiveMs_ >= config_.tailMs) {
    reporting_ = false;  // хвост после звука прошёл
  }
}

bool AudioStats::pollStatus(ClientEvent& event) {
  if (!hasPending_) {
    return false;
  }
  hasPending_ = false;
  event = pending_;
  return true;
}

void AudioStats::finishWindow() {
  AudioStatsReport& r = pending_.audio;
  pending_.type = ClientEventType::AudioStats;
  pending_.turn = 0;
  r.samples = samples_;
  r.micRms = rmsDb(micSquares_, samples_);
  r.micPeak = peakDb(micPeak_);
  r.micClipped = micClipped_;
  r.refRms = rmsDb(refSquares_, samples_);
  r.refClipped = refClipped_;
  r.cleanRms = rmsDb(cleanSquares_, cleanSamples_);
  r.wakeMax = wakeMax_;
  r.wakeRawMax = wakeRawMax_;
  r.wakeCutoff = config_.wakeCutoff;
  r.delayMs = delayMs_;
  r.playing = windowPlaying_;
  hasPending_ = true;  // не забрали прошлый — его место занимает свежий
  clear();
}

void AudioStats::clear() {
  micSquares_ = refSquares_ = cleanSquares_ = 0;
  samples_ = cleanSamples_ = 0;
  micPeak_ = 0;
  micClipped_ = refClipped_ = 0;
  wakeMax_ = wakeRawMax_ = 0.0f;
  windowPlaying_ = false;
}
