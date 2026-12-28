#include "esp32_platform.h"

#include <HTTPClient.h>
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <Wire.h>

#include "../core/protocol.h"
#include "server_certificate.h"

using coolbench::DeviceSettings;
using coolbench::SendResult;

namespace {

constexpr int kFanPwmPin = 18;
constexpr int kTachometerPin = 19;
constexpr int kPwmChannel = 0;
constexpr int kPwmFrequencyHz = 25000;
constexpr int kPwmResolutionBits = 8;
constexpr float kMaxPwmValue = 255.0F;

constexpr uint32_t kClimatePeriodMs = 2000;
constexpr uint32_t kTachometerPeriodMs = 1000;
constexpr uint32_t kPulsesPerRevolution = 2;
constexpr uint32_t kMsPerMinute = 60000;

constexpr uint8_t kCurrentSensorAddress = 0x40;
constexpr uint8_t kShuntVoltageRegister = 0x01;
// INA219: крок 10 мкВ на шунті 0,1 Ом відповідає 0,1 мА.
constexpr float kAmperesPerStep = 0.0001F;

constexpr int kHttpTimeoutMs = 4000;
const char* const kPreferencesNamespace = "coolbench";
const char* const kApiPrefix = "/api/v1/device";

volatile uint32_t tachometerPulses = 0;

void IRAM_ATTR countTachometerPulse() {
    tachometerPulses = tachometerPulses + 1;
}

SendResult toSendResult(int status) {
    if (coolbench::isAcceptedStatus(status)) {
        return SendResult::Accepted;
    }
    return coolbench::isRejectedStatus(status) ? SendResult::Rejected
                                               : SendResult::Unavailable;
}

}  // namespace

void Esp32Hardware::begin() {
    Wire.begin();
    climateSensor_.begin();
    pinMode(kTachometerPin, INPUT_PULLUP);
    attachInterrupt(digitalPinToInterrupt(kTachometerPin), countTachometerPulse, FALLING);
    ledcSetup(kPwmChannel, kPwmFrequencyHz, kPwmResolutionBits);
    ledcAttachPin(kFanPwmPin, kPwmChannel);
    setFanDuty(0.0F);
}

coolbench::SensorReading Esp32Hardware::read() {
    const uint32_t now = millis();
    // DHT22 оновлює показники не частіше ніж раз на дві секунди.
    if (std::isnan(temperature_) || now - lastClimateMs_ >= kClimatePeriodMs) {
        lastClimateMs_ = now;
        temperature_ = climateSensor_.readTemperature();
        humidity_ = climateSensor_.readHumidity();
    }
    coolbench::SensorReading reading;
    bool isCurrentValid = false;
    reading.temperature = temperature_;
    reading.humidity = humidity_;
    reading.current = readCurrent(isCurrentValid);
    reading.fanRpm = readFanRpm();
    reading.isValid =
        isCurrentValid && !std::isnan(temperature_) && !std::isnan(humidity_);
    return reading;
}

void Esp32Hardware::setFanDuty(float percent) {
    const float value = percent / 100.0F * kMaxPwmValue;
    ledcWrite(kPwmChannel, static_cast<uint32_t>(lroundf(value)));
}

float Esp32Hardware::readCurrent(bool& isValid) {
    Wire.beginTransmission(kCurrentSensorAddress);
    Wire.write(kShuntVoltageRegister);
    isValid = Wire.endTransmission() == 0 &&
              Wire.requestFrom(static_cast<int>(kCurrentSensorAddress), 2) == 2;
    if (!isValid) {
        return 0.0F;
    }
    const int high = Wire.read();
    const int low = Wire.read();
    const auto raw = static_cast<int16_t>((high << 8) | low);
    return static_cast<float>(raw) * kAmperesPerStep;
}

uint32_t Esp32Hardware::readFanRpm() {
    const uint32_t now = millis();
    const uint32_t interval = now - lastTachometerMs_;
    if (interval >= kTachometerPeriodMs) {
        // Лічильник змінюється в перериванні, тому його читання є атомарним.
        noInterrupts();
        const uint32_t pulses = tachometerPulses;
        tachometerPulses = 0;
        interrupts();
        lastTachometerMs_ = now;
        fanRpm_ = pulses * kMsPerMinute / (kPulsesPerRevolution * interval);
    }
    return fanRpm_;
}

DeviceSettings Esp32Storage::load() {
    DeviceSettings settings;
    preferences_.begin(kPreferencesNamespace, true);
    settings.wifiName = preferences_.getString("wifi_name", "").c_str();
    settings.wifiPassword = preferences_.getString("wifi_pass", "").c_str();
    settings.serverUrl = preferences_.getString("server_url", "").c_str();
    settings.deviceKey = preferences_.getString("device_key", "").c_str();
    settings.temperatureOffset = preferences_.getFloat("temp_offset", 0.0F);
    settings.humidityOffset = preferences_.getFloat("hum_offset", 0.0F);
    settings.currentScale = preferences_.getFloat("cur_scale", 1.0F);
    settings.samplePeriodMs = preferences_.getUInt("sample_ms", settings.samplePeriodMs);
    preferences_.end();
    return settings;
}

void Esp32Storage::save(const DeviceSettings& settings) {
    preferences_.begin(kPreferencesNamespace, false);
    preferences_.putString("wifi_name", settings.wifiName.c_str());
    preferences_.putString("wifi_pass", settings.wifiPassword.c_str());
    preferences_.putString("server_url", settings.serverUrl.c_str());
    preferences_.putString("device_key", settings.deviceKey.c_str());
    preferences_.putFloat("temp_offset", settings.temperatureOffset);
    preferences_.putFloat("hum_offset", settings.humidityOffset);
    preferences_.putFloat("cur_scale", settings.currentScale);
    preferences_.putUInt("sample_ms", settings.samplePeriodMs);
    preferences_.end();
}

void Esp32Storage::clear() {
    preferences_.begin(kPreferencesNamespace, false);
    preferences_.clear();
    preferences_.end();
}

void Esp32Gateway::configure(const DeviceSettings& settings) {
    settings_ = settings;
    WiFi.mode(WIFI_STA);
    WiFi.setAutoReconnect(true);
    if (!settings_.wifiName.empty()) {
        WiFi.begin(settings_.wifiName.c_str(), settings_.wifiPassword.c_str());
    }
}

bool Esp32Gateway::fetchAssignment(coolbench::Assignment& assignment) {
    std::string response;
    const int status = request("GET", "/assignment", "", response);
    return coolbench::isAcceptedStatus(status) &&
           coolbench::parseAssignment(response, assignment);
}

SendResult Esp32Gateway::sendMeasurements(
    uint32_t runId, const std::vector<coolbench::Measurement>& batch) {
    std::string response;
    const std::string path = "/runs/" + std::to_string(runId) + "/measurements";
    return toSendResult(
        request("POST", path, coolbench::serializeMeasurements(batch), response));
}

SendResult Esp32Gateway::finishRun(uint32_t runId, bool isAborted) {
    std::string response;
    const std::string path = "/runs/" + std::to_string(runId) + "/finish";
    const std::string body = isAborted ? "{\"aborted\":true}" : "{\"aborted\":false}";
    return toSendResult(request("POST", path, body, response));
}

int Esp32Gateway::request(const char* method, const std::string& path,
                          const std::string& body, std::string& response) {
    if (WiFi.status() != WL_CONNECTED) {
        return -1;
    }
    const bool isSecure = settings_.serverUrl.rfind("https://", 0) == 0;
    WiFiClientSecure secureClient;
    WiFiClient plainClient;
    secureClient.setCACert(kServerCertificate);

    HTTPClient http;
    http.setTimeout(kHttpTimeoutMs);
    const String url = (settings_.serverUrl + kApiPrefix + path).c_str();
    const bool isStarted =
        isSecure ? http.begin(secureClient, url) : http.begin(plainClient, url);
    if (!isStarted) {
        return -1;
    }
    http.addHeader("Content-Type", "application/json");
    http.addHeader("X-Device-Key", settings_.deviceKey.c_str());
    const int status = http.sendRequest(method, String(body.c_str()));
    if (status > 0) {
        response = http.getString().c_str();
    }
    http.end();
    return status;
}
