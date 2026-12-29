#pragma once

// audio_stats — диагностика эхоподавления: сводка звука за каждую ~1 с, пока динамик играет
// (ответ, сигнал, музыка), и ещё tailMs после. Уровни сырого микрофона и образца (то, что
// подано в AFE), очищенного звука AFE, наибольшая вероятность слова пробуждения и сдвиг образца.
// Отчёт — событие audio_stats для ядра (pollStatus).
//
// Всё вызывается из loop(): звук приходит теми же кусками, что идут в voice_frontend и
// wake_word, поэтому общих с задачами данных нет. Счёт — сложения и сравнения на отсчёт, без
// выделения памяти; логарифмы — раз в окно. Без Arduino — тестируется на ноутбуке.

#include <stddef.h>
#include <stdint.h>

#include "../common/Types.h"

struct AudioStatsConfig {
  uint32_t periodMs = 1000;       // длина окна
  uint32_t tailMs = 3000;         // сколько ещё слать после того, как динамик затих
  int16_t refActiveLevel = 16;    // образец громче (≈ −66 дБFS) — динамик звучит
  float wakeCutoff = 1.0f;        // порог слова пробуждения (для отчёта)
};

class AudioStats {
 public:
  // Запоминает настройки и сбрасывает счёт.
  void begin(const AudioStatsConfig& config);

  // Пары «микрофон + образец» (16 кГц) — те же, что уходят в voice_frontend.feed().
  void addInput(const int16_t* mic, const int16_t* ref, size_t samples);

  // Очищенный звук AFE (16 кГц) — тот же, что уходит в wake_word.feed().
  void addClean(const int16_t* pcm, size_t samples);

  // Наибольшие вероятности слова с прошлого вызова (0..1): средняя по окну модели и одиночная.
  void addWakeScore(float mean, float raw);

  // Играет ли динамик ответ или сигнал (audio_out.isPlaying()). Музыку модуль видит сам — по
  // образцу. Вызывать каждый loop().
  void setPlaying(bool playing);

  // Сдвиг образца эха сейчас, мс (для отчёта).
  void setEchoDelay(uint32_t ms);

  // Вызывать из loop(): начало и конец окон, готовый отчёт.
  void loop(uint32_t nowMs);

  // Следующее событие audio_stats для сервера (не больше одного на окно).
  bool pollStatus(ClientEvent& event);

 private:
  void clear();
  void finishWindow();

  AudioStatsConfig config_{};
  bool playing_ = false;
  bool refHeard_ = false;   // образец был не тихим с прошлого loop()
  bool reporting_ = false;  // идут окна (динамик играл не раньше tailMs назад)
  bool windowPlaying_ = false;
  uint32_t windowStartMs_ = 0;
  uint32_t lastActiveMs_ = 0;
  uint16_t delayMs_ = 0;

  // Счёт текущего окна.
  uint64_t micSquares_ = 0;
  uint64_t refSquares_ = 0;
  uint64_t cleanSquares_ = 0;
  uint32_t samples_ = 0;
  uint32_t cleanSamples_ = 0;
  int32_t micPeak_ = 0;
  uint32_t micClipped_ = 0;
  uint32_t refClipped_ = 0;
  float wakeMax_ = 0.0f;
  float wakeRawMax_ = 0.0f;

  ClientEvent pending_{};
  bool hasPending_ = false;
};
