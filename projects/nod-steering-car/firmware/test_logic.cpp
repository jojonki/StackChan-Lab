// パソコンで: c++ -std=c++17 test_logic.cpp -o /tmp/t && /tmp/t
#include "src/logic.h"
#include <cassert>
#include <cstdio>
#include <cmath>
// 公式部品 esp-now の espnow_data_t と同じ並び。見出しの長さの確かめ用
struct Head { uint16_t magic; uint8_t channel : 4; bool a : 1; bool b : 1; bool c : 1; uint16_t : 4; bool d : 1; bool e : 1; bool f : 1; uint16_t n : 5; uint8_t ttl : 5; int8_t rssi : 8; } __attribute__((packed));
struct Data { uint8_t type : 4; uint8_t version : 2; uint8_t : 2; uint8_t size; Head head; uint8_t dest[6], src[6]; } __attribute__((packed));
static_assert(sizeof(Data) == ESPNOW_HEAD, "esp-now の見出しの長さ");
static int packet(uint8_t* b, int16_t yaw, int16_t pitch, uint8_t btn = 0, uint8_t id = 0) {
    memset(b, 0, 64); b[1] = 8; int16_t sp = 600; uint8_t* p = b + ESPNOW_HEAD;
    p[0] = id; memcpy(p + 1, &yaw, 2); memcpy(p + 3, &pitch, 2); memcpy(p + 5, &sp, 2); p[7] = btn; return ESPNOW_HEAD + 8;
}
int main() {
    uint8_t b[64]; Stick s;
    int n = packet(b, 0, 450); assert(parseRemote(b, n, s) && s.throttle == 0 && s.steer == 0);
    n = packet(b, -1280, 900, 1); assert(parseRemote(b, n, s) && s.throttle == 1 && s.steer == 1 && s.button);
    n = packet(b, 1280, 0); assert(parseRemote(b, n, s) && s.throttle == -1 && s.steer == -1 && !s.button);
    n = packet(b, 40, 460); assert(parseRemote(b, n, s) && s.throttle == 0 && s.steer == 0);
    assert(!parseRemote(b, 10, s)); b[1] = 9; assert(!parseRemote(b, n, s));
    int d = 0, t = 0; while (d < 1000) { d = nextDuty(d, 1, 100, 20); t += 20; } assert(d == 1000 && t >= 300 && t <= 400);
    t = 0; while (d) { d = nextDuty(d, 0, 100, 20); t += 20; } assert(t <= 220);
    while (d > -800) { int e = nextDuty(d, -1, 80, 20); assert(e < d); d = e; } assert(nextDuty(d, -1, 80, 20) == -800);
    assert(pitchFor(0, 0) == 300 && pitchFor(1, 0) == 550 && pitchFor(-1, 0) == 50 && pitchFor(1, 50) == 550);
    assert(pitchRaw(620, 300) == 716);
    puts("logic OK");
}
