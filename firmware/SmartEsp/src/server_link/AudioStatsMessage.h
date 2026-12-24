#pragma once

// Внутренний файл модуля server_link: событие audio_stats (прошивка 0.9.0) — сводка звука за ~1 с,
// пока динамик играет, и 3 с после (диагностика эхоподавления). Номер протокола тот же — 5:
// событие идёт только от колонки, старое ядро неизвестный type пропускает. Без Arduino —
// тестируется на ноутбуке.
//
// {"type":"audio_stats","playing":true,"samples":16000,"mic_rms":-31.2,"mic_peak":-4.1,
//  "mic_clip":0,"ref_rms":-18.0,"ref_clip":0,"clean_rms":-45.3,"wake_max":0.031,"wake_raw":0.12,
//  "cutoff":0.9,"delay_ms":20}
// Уровни — дБFS с одной цифрой после запятой (−100 — тишина), вероятности — три цифры.

#include <ArduinoJson.h>

#include "../common/Types.h"

// audio_stats — поля события (turn убирается).
void encodeAudioStats(const ClientEvent& event, JsonDocument& doc);
