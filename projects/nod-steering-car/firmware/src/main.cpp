// うなずきハンドルのラジコンカー: 純正リモコンのスティックで、スタックチャンを載せた車を運転する。
//   上下 → 首振りサーボ(ID 1)の連続回転 = アクセル    左右 → うなずきサーボ(ID 2)の角度 = ハンドル
// 起動後にリモコンのスティックを動かすと、チャンネルを自動で見つける。画面をさわると調整が出る。
//
// 土台が回り続けるので、首振りを角度で動かす命令(公式ライブラリの goHome など)は使わない。
// サーボの扱いは stackchan-strider (Yeq6X, MIT) を参考にした。
#include <Arduino.h>
#include <M5StackChan.h>
#include <Preferences.h>
#include <WiFi.h>
#include <atomic>
#include <esp_now.h>
#include <esp_wifi.h>
#include <drivers/FTServo_Arduino/src/SCSCL.h>
#include "logic.h"

namespace {
constexpr uint8_t YAW_ID = 1, PITCH_ID = 2;
constexpr uint32_t LOST_MS = 2500;    // 走行中、これだけ合図がなければ止まる(リモコンはスティックが動いたときしか送らない)
constexpr uint32_t STUCK_MS = 900;    // 回そうとしても回らない時間。これを超えたら止める
constexpr uint32_t HOP_MS = 350;

SCSCL bus;
Preferences prefs;
std::atomic<float> throttle{0}, steer{0};
std::atomic<uint32_t> lastPacketMs{0};
std::atomic<bool> stuck{false}, menuOpen{false};
std::atomic<int> trimTenth{0}, limitPercent{80};
std::atomic<bool> flipSteer{false}, flipDrive{false};
std::atomic<int> dutyNow{0};
int pitchZero = 620, channel = 1;

void onReceive(const esp_now_recv_info_t*, const uint8_t* data, int len) {
    Stick s;
    if (!parseRemote(data, len, s)) return;
    throttle = s.throttle; steer = s.steer; lastPacketMs = millis();
}

// サーボと通信するのは、このタスクだけ
void servoTask(void*) {
    int duty = 0, sentPitch = -1, lastPos = -1, pitchBad = 0;
    uint32_t last = millis(), movedMs = last, idleMs = last, restMs = 0;
    bool resting = false;
    for (;;) {
        const uint32_t now = millis();
        const int dt = std::min<uint32_t>(now - last, 60); last = now;
        const bool lost = !lastPacketMs || now - lastPacketMs > LOST_MS;
        float t = lost || menuOpen ? 0 : throttle.load();
        if (stuck) { if (throttle.load() == 0) stuck = false; t = 0; }  // スティックを戻すと解除
        if (flipDrive) t = -t;
        duty = nextDuty(duty, t, limitPercent, dt);
        bus.WritePWM(YAW_ID, int16_t(duty * 1023 / 1000));
        dutyNow = duty;

        // 首振りが止められていないか
        if (abs(duty) > 300 && bus.FeedBack(YAW_ID) >= 0) {
            const int pos = bus.ReadPos(-1);
            if (abs(pos - lastPos) > 3) { lastPos = pos; movedMs = now; }
            else if (now - movedMs > STUCK_MS) { stuck = true; duty = 0; bus.WritePWM(YAW_ID, 0); }
        } else movedMs = now;

        // ハンドル。電波が切れたら、まっすぐに戻す
        const float s = lost ? 0 : (flipSteer ? -steer.load() : steer.load());
        const int raw = pitchRaw(pitchZero, pitchFor(s, trimTenth));
        if (resting && (raw != sentPitch && now - restMs > 500)) resting = false;
        if (!resting) {
            if (raw != sentPitch) { bus.EnableTorque(PITCH_ID, 1); bus.WritePos(PITCH_ID, uint16_t(raw), 0, 500); sentPitch = raw; idleMs = now; pitchBad = 0; }
            else if (now - idleMs > 700 && bus.FeedBack(PITCH_ID) >= 0) {      // 着いたはずなのに 8 度以上ずれたまま = 何かに当たっている
                pitchBad = abs(bus.ReadPos(-1) - raw) > 25 ? pitchBad + 1 : 0;
                if (pitchBad > 15 || (duty == 0 && now - idleMs > 5000)) { bus.EnableTorque(PITCH_ID, 0); resting = true; restMs = now; }
            }
        } else if (duty != 0 && pitchBad == 0) { sentPitch = -1; resting = false; }  // 走り出したら力を入れ直す
        vTaskDelay(pdMS_TO_TICKS(15));
    }
}

void setChannel(int c) { channel = c; esp_wifi_set_channel(c, WIFI_SECOND_CHAN_NONE); }

// ---- 画面
constexpr uint16_t INK = 0xFFFF, BACK = 0x0000, KEY = 0x3A2B;
void drawFace(int mood, float look, bool blink) {  // mood: 0 待ち、1 停止、2 走行、3 引っ掛かり
    static M5Canvas c(&M5.Display);
    static bool ready = false;
    if (!ready) { c.setPsram(true); c.setColorDepth(8); ready = c.createSprite(320, 240); c.setFont(&fonts::lgfxJapanGothic_20); c.setTextDatum(middle_center); }
    if (!ready) return;
    c.fillScreen(BACK);
    const int dx = int(look * 22);
    for (int x : {90, 230}) {
        if (blink) c.fillRect(x + dx - 12, 91, 24, 4, INK);
        else if (mood == 2) for (int k = 0; k < 5; k++) c.drawArc(x + dx, 102, 16 - k, 15 - k, 200, 340, INK);
        else if (mood == 3) { c.fillRect(x - 12, 90, 24, 5, INK); c.fillRect(x - 3, 81, 5, 24, INK); }
        else c.fillCircle(x + dx, 93, 9, INK);
    }
    if (mood == 2) c.fillEllipse(160 + dx, 150, 26, 14, INK); else c.fillRect(120 + dx, 147, 80, 5, INK);
    if (mood == 0) c.drawString("リモコンのスティックを動かしてね", 160, 215);
    if (mood == 3) c.drawString("ひっかかった! スティックを戻してね", 160, 215);
    c.pushSprite(0, 0);
}
void drawMenu() {
    M5.Display.fillScreen(BACK); M5.Display.setFont(&fonts::lgfxJapanGothic_20); M5.Display.setTextDatum(middle_center); M5.Display.setTextColor(INK);
    const String label[6] = {flipSteer ? "左右: 逆" : "左右: 標準", flipDrive ? "前後: 逆" : "前後: 標準", "左へずらす", "右へずらす", "最高速 " + String(limitPercent.load()) + "%", "とじる"};
    for (int i = 0; i < 6; i++) {
        const int x = 8 + (i % 2) * 156, y = 8 + (i / 2) * 68;
        M5.Display.fillRoundRect(x, y, 148, 60, 8, KEY); M5.Display.drawString(label[i], x + 74, y + 30);
    }
    M5.Display.drawString("まっすぐ補正 " + String(trimTenth / 10.0f, 1) + "°   CH " + String(channel) + "   電池 " + String(M5.Power.getBatteryLevel()) + "%", 160, 226);
}
void tapMenu(int x, int y) {
    if (y > 208) return;
    switch ((y / 70) * 2 + (x >= 160)) {
        case 0: flipSteer = !flipSteer; prefs.putBool("fs", flipSteer); break;
        case 1: flipDrive = !flipDrive; prefs.putBool("fd", flipDrive); break;
        case 2: trimTenth = std::max(-80, trimTenth - 10); prefs.putInt("trim", trimTenth); break;
        case 3: trimTenth = std::min(80, trimTenth + 10); prefs.putInt("trim", trimTenth); break;
        case 4: limitPercent = limitPercent >= 100 ? 40 : limitPercent + 20; prefs.putInt("lim", limitPercent); break;
        default: menuOpen = false; return;
    }
    drawMenu();
}
}  // namespace

void setup() {
    M5StackChan.begin();
    M5.Display.setBrightness(120);
    Serial.begin(115200);
    M5StackChan.Motion.setAutoTorqueReleaseEnabled(false);
    M5StackChan.Motion.rotateX(0);      // 首振りを連続回転の停止状態にする。このあと Motion は使わない
    bus.uart_num = UART_NUM_1;          // 通信線の準備は公式ライブラリが済ませている
    Preferences servo;
    if (servo.begin("servo", true)) { pitchZero = servo.getInt("zero_pos_2", pitchZero); servo.end(); }
    prefs.begin("nodcar", false);
    flipSteer = prefs.getBool("fs", false); flipDrive = prefs.getBool("fd", false);
    trimTenth = prefs.getInt("trim", 0); limitPercent = std::clamp(int(prefs.getInt("lim", 80)), 40, 100);

    WiFi.persistent(false);
    WiFi.mode(WIFI_STA);
    esp_wifi_set_ps(WIFI_PS_NONE);
    setChannel(std::clamp(int(prefs.getInt("ch", 1)), 1, 13));
    if (esp_now_init() != ESP_OK || esp_now_register_recv_cb(onReceive) != ESP_OK) Serial.println("[car] ESP-NOW error");
    xTaskCreatePinnedToCore(servoTask, "servo", 6144, nullptr, 5, nullptr, 1);
}

void loop() {
    M5.update();
    const uint32_t now = millis();
    static uint32_t hopMs = now, drawMs = 0, logMs = 0;
    static bool locked = false;
    if (!locked) {
        if (lastPacketMs) { locked = true; prefs.putInt("ch", channel); }
        else if (now - hopMs > HOP_MS) { hopMs = now; setChannel(channel % 13 + 1); }
    }
    const auto touch = M5.Touch.getDetail();
    if (touch.wasPressed()) {
        if (menuOpen) tapMenu(touch.x, touch.y);
        else if (dutyNow == 0) { menuOpen = true; drawMenu(); }
    }
    if (!menuOpen && now - drawMs > 80) {
        drawMs = now;
        const int mood = !locked ? 0 : stuck ? 3 : dutyNow != 0 ? 2 : 1;
        drawFace(mood, now - lastPacketMs > LOST_MS ? 0 : -steer.load(), now % 4000 < 130);
    }
    if (now - logMs > 1000) { logMs = now; Serial.printf("[car] ch=%d locked=%d t=%.2f s=%.2f duty=%d stuck=%d\n", channel, locked, throttle.load(), steer.load(), dutyNow.load(), stuck.load()); }
    delay(10);
}
