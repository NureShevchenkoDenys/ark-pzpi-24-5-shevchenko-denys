// Реалізація інтерфейсів клієнта для мікроконтролера ESP32.
#pragma once

#include <Arduino.h>
#include <DHT.h>
#include <Preferences.h>

#include "../core/ports.h"

class Esp32Hardware : public coolbench::StandHardware {
public:
    void begin();
    coolbench::SensorReading read() override;
    void setFanDuty(float percent) override;

private:
    float readCurrent(bool& isValid);
    uint32_t readFanRpm();

    DHT climateSensor_{4, DHT22};
    float temperature_ = NAN;
    float humidity_ = NAN;
    uint32_t lastClimateMs_ = 0;
    uint32_t lastTachometerMs_ = 0;
    uint32_t fanRpm_ = 0;
};

class Esp32Storage : public coolbench::SettingsStorage {
public:
    coolbench::DeviceSettings load() override;
    void save(const coolbench::DeviceSettings& settings) override;
    void clear() override;

private:
    Preferences preferences_;
};

class Esp32Gateway : public coolbench::ServerGateway {
public:
    void configure(const coolbench::DeviceSettings& settings);
    bool fetchAssignment(coolbench::Assignment& assignment) override;
    coolbench::SendResult sendMeasurements(
        uint32_t runId, const std::vector<coolbench::Measurement>& batch) override;
    coolbench::SendResult finishRun(uint32_t runId, bool isAborted) override;

private:
    // Повертає HTTP-статус або від'ємне число, якщо зв'язку немає.
    int request(const char* method, const std::string& path, const std::string& body,
                std::string& response);

    coolbench::DeviceSettings settings_;
};

class SerialLogger : public coolbench::Logger {
public:
    void info(const std::string& message) override { Serial.println(message.c_str()); }
};
