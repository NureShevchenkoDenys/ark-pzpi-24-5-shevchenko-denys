// Точка входу прошивки ESP32.
#include <Arduino.h>

#include <memory>

#include "../core/bench_client.h"
#include "../core/settings_console.h"
#include "esp32_platform.h"

namespace {

constexpr unsigned long kSerialSpeed = 115200;
constexpr std::size_t kMaxCommandLength = 200;

Esp32Hardware hardware;
Esp32Storage storage;
Esp32Gateway gateway;
SerialLogger logger;
std::unique_ptr<coolbench::SettingsConsole> console;
std::unique_ptr<coolbench::BenchClient> client;
std::string commandLine;

void executeCommand() {
    const auto reply = console->execute(commandLine);
    commandLine.clear();
    Serial.println(reply.text.c_str());
    if (reply.action == coolbench::ConsoleAction::Restart) {
        ESP.restart();
    }
    if (reply.action == coolbench::ConsoleAction::SettingsChanged) {
        gateway.configure(console->settings());
        client->applySettings(console->settings());
    }
}

void readConsole() {
    while (Serial.available() > 0) {
        const char symbol = static_cast<char>(Serial.read());
        if (symbol == '\n') {
            executeCommand();
        } else if (symbol != '\r' && commandLine.size() < kMaxCommandLength) {
            commandLine += symbol;
        }
    }
}

}  // namespace

void setup() {
    Serial.begin(kSerialSpeed);
    hardware.begin();
    console.reset(new coolbench::SettingsConsole(storage));
    gateway.configure(console->settings());
    client.reset(
        new coolbench::BenchClient(hardware, gateway, logger, console->settings()));
    Serial.println("CoolBench: введіть help для переліку команд");
}

void loop() {
    readConsole();
    client->step(millis());
    delay(10);
}
