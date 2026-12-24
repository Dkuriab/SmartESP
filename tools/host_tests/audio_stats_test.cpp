// Тесты статистики звука (прошивка 0.9.0): окна AudioStats и событие audio_stats.

#include <ArduinoJson.h>
#include <cmath>
#include <cstring>
#include <string>

#include "audio_stats/AudioStats.h"
#include "server_link/Protocol.h"
#include "test.h"

namespace {

constexpr size_t BLOCK = 512;

// Подаёт блок: микрофон и образец — постоянные значения, очищенный — тоже.
void feedBlock(AudioStats& stats, int16_t micValue, int16_t refValue, int16_t cleanValue) {
  int16_t mic[BLOCK];
  int16_t ref[BLOCK];
  int16_t clean[BLOCK];
  for (size_t i = 0; i < BLOCK; i++) {
    mic[i] = (i % 2) ? micValue : static_cast<int16_t>(-micValue);
    ref[i] = refValue;
    clean[i] = cleanValue;
  }
  stats.addInput(mic, ref, BLOCK);
  stats.addClean(clean, BLOCK);
}

bool near(float a, float b, float eps = 0.05f) {
  return std::fabs(a - b) < eps;
}

}  // namespace

TEST(audio_stats_silent_without_playback) {
  AudioStats stats;
  stats.begin({});
  ClientEvent event{};
  for (uint32_t t = 0; t < 5000; t += 32) {
    feedBlock(stats, 1000, 0, 100);
    stats.loop(t);
    CHECK(!stats.pollStatus(event));
  }
}

TEST(audio_stats_window_levels) {
  AudioStats stats;
  stats.begin({.wakeCutoff = 0.9f});
  stats.setEchoDelay(25);
  stats.setPlaying(true);
  ClientEvent event{};
  stats.loop(0);  // начало окна
  for (int i = 0; i < 4; i++) feedBlock(stats, 3277, 32767, 328);  // −20 дБFS; образец в обрезке; −40 дБFS
  stats.addWakeScore(0.2f, 0.5f);
  stats.addWakeScore(0.1f, 0.7f);
  stats.loop(999);
  CHECK(!stats.pollStatus(event));
  stats.loop(1000);
  CHECK(stats.pollStatus(event));
  CHECK(event.type == ClientEventType::AudioStats);
  const AudioStatsReport& r = event.audio;
  CHECK_EQ(r.samples, 4 * BLOCK);
  CHECK(near(r.micRms, -20.0f));
  CHECK(near(r.micPeak, -20.0f));
  CHECK_EQ(r.micClipped, 0u);
  CHECK(near(r.refRms, 0.0f));
  CHECK_EQ(r.refClipped, 4 * BLOCK);
  CHECK(near(r.cleanRms, -40.0f));
  CHECK(near(r.wakeMax, 0.2f, 1e-6f));
  CHECK(near(r.wakeRawMax, 0.7f, 1e-6f));
  CHECK(near(r.wakeCutoff, 0.9f, 1e-6f));
  CHECK_EQ(r.delayMs, 25);
  CHECK(r.playing);
  CHECK(!stats.pollStatus(event));  // одно событие на окно
}

TEST(audio_stats_tail_after_playback) {
  AudioStats stats;
  stats.begin({});
  ClientEvent event{};
  stats.setPlaying(true);
  stats.loop(0);
  stats.loop(1000);
  CHECK(stats.pollStatus(event));
  CHECK(event.audio.playing);
  stats.setPlaying(false);  // динамик затих в 1000 мс
  int tail = 0;
  for (uint32_t t = 1100; t <= 8000; t += 100) {
    stats.loop(t);
    if (stats.pollStatus(event)) {
      CHECK(!event.audio.playing);
      CHECK_EQ(event.audio.samples, 0u);
      CHECK(event.audio.micRms == -100.0f);
      tail++;
    }
  }
  CHECK_EQ(tail, 3);  // ещё 3 с после звука, потом тишина
}

TEST(audio_stats_music_seen_by_reference) {
  AudioStats stats;
  stats.begin({});
  ClientEvent event{};
  stats.setPlaying(false);  // audio_out молчит, но в образце музыка
  feedBlock(stats, 500, 3000, 50);
  stats.loop(0);
  feedBlock(stats, 500, 3000, 50);
  stats.loop(1000);
  CHECK(stats.pollStatus(event));
  CHECK(event.audio.playing);
  CHECK_EQ(event.audio.samples, 2 * BLOCK);
}

TEST(audio_stats_mic_clipping_and_peak) {
  AudioStats stats;
  stats.begin({});
  ClientEvent event{};
  stats.setPlaying(true);
  stats.loop(0);
  feedBlock(stats, -32768, 0, 0);  // все отсчёты −32768 (минус от −32768 в int16 — снова −32768)
  stats.loop(1000);
  CHECK(stats.pollStatus(event));
  CHECK_EQ(event.audio.micClipped, BLOCK);
  CHECK(near(event.audio.micPeak, 0.0f));
  CHECK(event.audio.cleanRms == -100.0f);
}

TEST(encode_audio_stats) {
  ClientEvent event{};
  event.type = ClientEventType::AudioStats;
  event.turn = 7;
  event.audio = AudioStatsReport{16000, -31.24f, -4.06f, 12, -18.0f, 0, -45.25f, 0.0314f, 0.12f, 0.9f, 20, true};
  char out[320];
  const size_t length = encodeClientEvent(event, out, sizeof(out));
  CHECK(length > 0);
  JsonDocument doc;
  CHECK(!deserializeJson(doc, out, length));
  CHECK_EQ(std::string(doc["type"] | ""), "audio_stats");
  CHECK(!doc["turn"].is<uint32_t>());
  CHECK(doc["playing"] == true);
  CHECK_EQ(doc["samples"].as<uint32_t>(), 16000u);
  CHECK(near(doc["mic_rms"].as<float>(), -31.2f, 1e-3f));
  CHECK(near(doc["mic_peak"].as<float>(), -4.1f, 1e-3f));
  CHECK_EQ(doc["mic_clip"].as<uint32_t>(), 12u);
  CHECK(near(doc["ref_rms"].as<float>(), -18.0f, 1e-3f));
  CHECK_EQ(doc["ref_clip"].as<uint32_t>(), 0u);
  CHECK(near(doc["clean_rms"].as<float>(), -45.3f, 1e-3f));
  CHECK(near(doc["wake_max"].as<float>(), 0.031f, 1e-4f));
  CHECK(near(doc["wake_raw"].as<float>(), 0.12f, 1e-4f));
  CHECK(near(doc["cutoff"].as<float>(), 0.9f, 1e-4f));
  CHECK_EQ(doc["delay_ms"].as<uint32_t>(), 20u);
}

TEST(encode_audio_stats_worst_case_fits_link_buffer) {
  ClientEvent event{};
  event.type = ClientEventType::AudioStats;
  event.audio = AudioStatsReport{4294967295u, -100.0f, -100.0f, 4294967295u, -100.0f, 4294967295u,
                                 -100.0f, 0.999f, 0.999f, 0.999f, 65535, false};
  char out[320];  // JSON_BUFFER в ServerLink.cpp
  CHECK(encodeClientEvent(event, out, sizeof(out)) > 0);
}
