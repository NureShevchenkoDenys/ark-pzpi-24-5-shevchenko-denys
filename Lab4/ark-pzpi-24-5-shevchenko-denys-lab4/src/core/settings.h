// Структури даних IoT-клієнта, незалежні від апаратної платформи.
#pragma once

#include <cstdint>
#include <string>

namespace coolbench {

// Спосіб керування вентилятором.
enum class ControlMode { Fixed, Hysteresis, Pid };

// Локальні налаштування пристрою, що зберігаються в енергонезалежній пам'яті.
struct DeviceSettings {
    std::string wifiName;
    std::string wifiPassword;
    std::string serverUrl;
    std::string deviceKey;
    float temperatureOffset = 0.0F;
    float humidityOffset = 0.0F;
    float currentScale = 1.0F;
    uint32_t samplePeriodMs = 1000;
};

// Параметри погодженого профілю охолодження, отримані від сервера.
struct ControlProfile {
    ControlMode mode = ControlMode::Fixed;
    float targetTemperature = 30.0F;
    float fixedDuty = 100.0F;
    float hysteresis = 1.0F;
    float kp = 0.0F;
    float ki = 0.0F;
    float kd = 0.0F;
    float minDuty = 0.0F;
    float maxDuty = 100.0F;
};

// Завдання на випробування.
struct Assignment {
    bool hasRun = false;
    uint32_t runId = 0;
    uint32_t durationSeconds = 0;
    uint32_t nextSequence = 0;
    float maxTemperature = 60.0F;
    float supplyVoltage = 12.0F;
    uint32_t reportIntervalSeconds = 5;
    ControlProfile profile;
};

// Показники датчиків за один цикл опитування.
struct SensorReading {
    float temperature = 0.0F;
    float humidity = 0.0F;
    float current = 0.0F;
    uint32_t fanRpm = 0;
    bool isValid = false;
};

// Вимірювання, підготовлене до передавання на сервер.
struct Measurement {
    uint32_t sequence = 0;
    float elapsedSeconds = 0.0F;
    float temperature = 0.0F;
    float humidity = 0.0F;
    float current = 0.0F;
    uint32_t fanRpm = 0;
    float duty = 0.0F;
};

}  // namespace coolbench
