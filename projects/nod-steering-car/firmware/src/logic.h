// 機械に触らない計算だけ。パソコンでも試験できる(test_logic.cpp)。
#pragma once
#include <cstdint>
#include <cstring>
#include <cstdlib>
#include <algorithm>

struct Stick { float throttle = 0, steer = 0; bool button = false; };  // -1〜1。前と右が正

// 純正リモコンの電波。公式部品 esp-now の見出し(種類・版 1、長さ 1、設定 6、宛先 6、送り主 6)のあとに 8 バイト: [宛先 ID][左右 i16][上下 i16][速度 i16][ボタン]
// 左右 ±1280(スティックの X が大きいほど小さい)、上下 0〜900(中央 450)。
constexpr int ESPNOW_HEAD = 20, REMOTE_LEN = 8;
inline float shape(float v) {  // 中央の遊びと、端の頭打ち
    v = std::clamp(v, -1.0f, 1.0f);
    const float a = v < 0 ? -v : v;
    if (a < 0.10f) return 0;
    return (v < 0 ? -1 : 1) * std::min(1.0f, (a - 0.10f) / 0.85f);
}
inline bool parseRemote(const uint8_t* data, int len, Stick& out) {
    if (len < ESPNOW_HEAD + REMOTE_LEN || data[1] != REMOTE_LEN) return false;
    const uint8_t* p = data + ESPNOW_HEAD;
    int16_t yaw, pitch, speed;
    memcpy(&yaw, p + 1, 2); memcpy(&pitch, p + 3, 2); memcpy(&speed, p + 5, 2);
    if (speed != 600 || abs(yaw) > 2000 || pitch < -400 || pitch > 1300 || p[7] > 1) return false;
    out.steer = shape(-yaw / 1280.0f);
    out.throttle = shape((pitch - 450) / 450.0f);
    out.button = p[7];
    return true;
}

// アクセル: 急に変えず、動き出しに要る力を足す。返り値は出力 -1000〜1000
constexpr int DUTY_MIN = 220;
inline int nextDuty(int duty, float throttle, int limitPercent, int dtMs) {
    const int top = 10 * limitPercent;
    int target = 0;
    if (throttle != 0) target = (throttle > 0 ? 1 : -1) * int(DUTY_MIN + (top - DUTY_MIN) * (throttle < 0 ? -throttle : throttle));
    const int step = std::max(1, (target == 0 ? 5 : 3) * dtMs);  // 全開まで約 0.35 秒、止まるのは約 0.2 秒
    return duty + std::clamp(target - duty, -step, step);
}

// ハンドル: 頭の角度 [0.1 度]。design.py の NEUTRAL と SWING と同じ
constexpr int PITCH_NEUTRAL = 300, PITCH_SWING = 250, PITCH_LOW = 50, PITCH_HIGH = 550;
inline int pitchFor(float steer, int trim) { return std::clamp(PITCH_NEUTRAL + trim + int(steer * PITCH_SWING), PITCH_LOW, PITCH_HIGH); }
inline int pitchRaw(int zero, int tenth) { return zero + tenth * 16 / 50; }  // 1 目盛り = 0.3125 度
