// SmartESP — связка модулей. Здесь нет логики: только создание модулей,
// вызовы begin()/loop() и передача данных между модулями.
// Правила — CLAUDE.md, устройство — docs/superpowers/specs/2026-11-15-firmware-design.md.

#include "src/common/Types.h"
#include "src/audio_out/AudioOut.h"
#include "src/audio_in/AudioIn.h"
#include "src/voice_frontend/VoiceFrontend.h"
#include "src/wake_word/WakeWord.h"
#include "src/wake_word/ModelData.h"
#include "src/net_settings/NetSettings.h"
#include "src/wifi_link/WifiLink.h"
#include "src/core_finder/CoreFinder.h"
#include "src/server_link/ServerLink.h"
#include "src/session/Session.h"
#include "src/updater/Updater.h"
#include "src/stream_player/StreamPlayer.h"
#include "src/echo_calibrator/EchoCalibrator.h"
#include "src/audio_stats/AudioStats.h"

constexpr const char* FW_VERSION = "0.8.0";
constexpr size_t AUDIO_BLOCK = 512;  // 32 мс

AudioOut audioOut;
AudioIn audioIn;
VoiceFrontend voiceFrontend;
WakeWord wakeWord;
NetSettings netSettings;
WifiLink wifiLink;
CoreFinder coreFinder;
ServerLink serverLink;
Session session;
Updater updater;
StreamPlayer streamPlayer;
EchoCalibrator echoCalibrator;
AudioStats audioStats;

int16_t micBlock[AUDIO_BLOCK];
int16_t refBlock[AUDIO_BLOCK];
int16_t audioBlock[AUDIO_BLOCK];

WifiCredentials wifiNetwork;  // сеть: сохранённая → wifi_link; подключившаяся → net_settings
char coreId[33];              // id своего ядра: net_settings ↔ core_finder

// Сеть, к которой колонка подключилась, → флеш; найденное ядро → модули связи с ядром;
// ядро, с которым установилась связь, → флеш (в следующий раз — оно).
void passNetwork() {
  while (wifiLink.pollJoined(wifiNetwork)) {
    netSettings.saveWifi(wifiNetwork);
  }
  coreFinder.setWifiConnected(wifiLink.isConnected());
  coreFinder.setServerConnected(serverLink.isConnected());
  CoreAddress core;
  while (coreFinder.pollFound(core)) {
    serverLink.setServer(core.host, core.port, core.path);
    updater.setServer(core.host, core.port);
    streamPlayer.setServer(core.host, core.port);
  }
  while (coreFinder.pollRemember(coreId, sizeof(coreId))) {
    netSettings.saveCoreId(coreId);
  }
}

// Свои звуки сигналов (сохранённые и присланные ядром) → динамик и hello.
void passSounds() {
  StoredSound sound;
  while (updater.pollSound(sound)) {
    serverLink.setSoundHash(sound.tone, sound.sha256);
    audioOut.setSound(sound.tone, sound.pcm, sound.samples);
  }
}

void setup() {
  Serial.begin(115200);
  Serial.printf("SmartESP %s\n", FW_VERSION);

  // Музыка (поток с ядра) смешивается с голосом в задаче динамика (48 кГц).
  audioOut.setMusicSource(
      [](int16_t* dst, size_t samples, uint32_t& rate) { return streamPlayer.read(dst, samples, rate); });
  // Сдвиг образца эха — сохранённый калибровкой (или по умолчанию для 48 кГц).
  echoCalibrator.begin({});
  audioOut.begin({.bclkPin = 7, .lrcPin = 6, .dinPin = 8, .refDelayMs = echoCalibrator.delayMs()});
  // Образец динамика берёт сам audio_in — сразу после чтения микрофона.
  audioIn.begin({.sckPin = 5, .wsPin = 4, .sdPin = 9},
                [](int16_t* dst, size_t samples) { return audioOut.readReference(dst, samples); });
  voiceFrontend.begin({.vadSilenceMs = 500});
  // Модель слова: присланная обновлением (если есть и запускается), иначе — встроенная.
  updater.begin();
  StoredModel stored{};
  const bool fromUpdate =
      updater.loadModel(stored) && wakeWord.begin({.model = stored.data,
                                                   .modelSize = stored.size,
                                                   .arenaSize = stored.arena,
                                                   .cutoff = stored.cutoff,
                                                   .window = stored.window});
  if (!fromUpdate) {
    updater.forgetModel();
    wakeWord.begin({.model = WAKE_MODEL_DATA,
                    .modelSize = WAKE_MODEL_SIZE,
                    .arenaSize = WAKE_MODEL_ARENA_SIZE,
                    .cutoff = WAKE_MODEL_CUTOFF,
                    .window = WAKE_MODEL_WINDOW});
  }
  audioStats.begin({.wakeCutoff = wakeWord.cutoff()});
  passSounds();  // до первого hello: в нём хэши сохранённых звуков
  // Сеть и ядро — без зашитых адресов: Wi-Fi из флеша (или с телефона), ядро — поиском mDNS.
  netSettings.begin();
  netSettings.loadWifi(wifiNetwork);
  netSettings.loadCoreId(coreId, sizeof(coreId));
  wifiLink.begin({}, wifiNetwork);
  coreFinder.begin({.hostname = wifiLink.hostname(), .preferredId = coreId});
  serverLink.begin(FW_VERSION);
  streamPlayer.begin({});
  session.begin({});
}

void loop() {
  wifiLink.loop();  // server_link обслуживает сеть в своей задаче, core_finder ищет ядро в своей
  passNetwork();

  session.setConnected(serverLink.isConnected());
  // Сначала «играет ли», потом счётчик: так итоговое played полное (см. AudioOut.h).
  const bool playing = audioOut.isPlaying();
  session.setPlayedBytes(audioOut.playedBytes());
  session.setPlaybackActive(playing);
  session.loop(millis());

  // Музыка: глохнет, пока сценарий не в покое; без связи с ядром — стоп.
  streamPlayer.setConnected(serverLink.isConnected());
  streamPlayer.setVoiceActive(session.state() != SessionState::Idle);
  streamPlayer.loop(millis());

  size_t n;

  // Микрофон + образец → обработка звука, запись калибровки эха и статистика звука.
  while ((n = audioIn.read(micBlock, refBlock, AUDIO_BLOCK)) > 0) {
    voiceFrontend.feed(micBlock, refBlock, n);
    echoCalibrator.feed(micBlock, refBlock, n);
    audioStats.addInput(micBlock, refBlock, n);
  }

  // Очищенный звук → поиск слова и статистика; слово (с громкостью) → сценарий.
  while ((n = voiceFrontend.readForWake(audioBlock, AUDIO_BLOCK)) > 0) {
    wakeWord.feed(audioBlock, n);
    audioStats.addClean(audioBlock, n);
  }
  if (wakeWord.poll()) {
    session.onVoiceEvent(VoiceEvent{VoiceEventType::WakeWord, voiceFrontend.level()});
  }

  // Начало и конец речи → сценарий.
  VoiceEvent voiceEvent;
  while (voiceFrontend.pollEvent(voiceEvent)) {
    session.onVoiceEvent(voiceEvent);
  }

  // Очищенный звук вопроса → сервер.
  while ((n = voiceFrontend.readClean(audioBlock, AUDIO_BLOCK)) > 0) {
    serverLink.sendAudio(audioBlock, n);
  }

  // Звук ответа → динамик; тестовый шум калибровки → динамик.
  while ((n = serverLink.readAudio(audioBlock, AUDIO_BLOCK)) > 0) {
    audioOut.write(audioBlock, n);
  }
  while ((n = echoCalibrator.readSignal(audioBlock, AUDIO_BLOCK)) > 0) {
    audioOut.write(audioBlock, n);
  }

  // Команды сервера → сценарий; обновление по воздуху → updater; поток звука → stream_player.
  ServerCommand command;
  while (serverLink.pollCommand(command)) {
    switch (command.type) {
      case ServerCommandType::Update: updater.start(command.update); break;
      case ServerCommandType::StreamStart: streamPlayer.start(command.stream); break;
      case ServerCommandType::StreamStop: streamPlayer.stop(command.turn); break;
      case ServerCommandType::StreamVolume: streamPlayer.setVolume(command.volume); break;
      case ServerCommandType::EchoCalibrate: echoCalibrator.start(); break;
      case ServerCommandType::EchoDelay: echoCalibrator.setDelay(command.delayMs); break;
      default: session.onServerCommand(command); break;
    }
  }

  // Ход и итог обновления → сервер; после прошивки или модели updater перезагрузит колонку,
  // новый звук сразу уходит в audio_out.
  ClientEvent updateEvent;
  while (updater.pollStatus(updateEvent)) {
    serverLink.sendEvent(updateEvent);
  }
  updater.loop(millis());
  passSounds();

  // Состояние потока звука → сервер.
  ClientEvent streamEvent;
  while (streamPlayer.pollStatus(streamEvent)) {
    serverLink.sendEvent(streamEvent);
  }

  // Калибровка эха: новый сдвиг образца → динамик, итог → сервер.
  echoCalibrator.setConnected(serverLink.isConnected());
  echoCalibrator.loop(millis());
  uint32_t refDelayMs;
  while (echoCalibrator.pollDelay(refDelayMs)) {
    audioOut.setRefDelay(refDelayMs);
  }
  ClientEvent echoEvent;
  while (echoCalibrator.pollStatus(echoEvent)) {
    serverLink.sendEvent(echoEvent);
  }

  // Статистика звука, пока динамик играет (и 3 с после): вероятность слова, сдвиг образца → отчёт → сервер.
  float wakeMean, wakeRaw;
  wakeWord.takePeak(wakeMean, wakeRaw);
  audioStats.addWakeScore(wakeMean, wakeRaw);
  audioStats.setPlaying(playing);
  audioStats.setEchoDelay(echoCalibrator.delayMs());
  audioStats.loop(millis());
  ClientEvent statsEvent;
  while (audioStats.pollStatus(statsEvent)) {
    serverLink.sendEvent(statsEvent);
  }

  // Действия сценария → модули: каждое действие — один вызов одного модуля.
  Action action;
  while (session.pollAction(action)) {
    switch (action.type) {
      case ActionType::StartCapture: voiceFrontend.setCapture(true); break;
      case ActionType::StopCapture: voiceFrontend.setCapture(false); break;
      case ActionType::SendEvent: serverLink.sendEvent(action.event); break;
      case ActionType::StopPlayback: audioOut.stop(); break;
      case ActionType::PlayTone: audioOut.playTone(action.tone); break;
      case ActionType::SetVolume: audioOut.setVolume(action.volume); break;
      case ActionType::SetActiveTurn: serverLink.setActiveTurn(action.turn); break;
    }
  }
}
