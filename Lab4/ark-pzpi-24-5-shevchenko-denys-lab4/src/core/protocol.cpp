#include "protocol.h"

#include <cstdio>
#include <cstdlib>

namespace coolbench {

namespace {

// Знаходить початок значення поля. Імена полів у відповіді сервера унікальні,
// тому повний розбір дерева JSON на пристрої не потрібен.
const char* findValue(const std::string& json, const char* name) {
    const char* const spaces = " \t\r\n";
    const std::string key = std::string("\"") + name + "\"";
    std::size_t position = json.find(key);
    while (position != std::string::npos) {
        const std::size_t end = json.find_first_not_of(spaces, position + key.size());
        // Двокрапка відрізняє назву поля від такого самого рядкового значення.
        if (end != std::string::npos && json[end] == ':') {
            const std::size_t start = json.find_first_not_of(spaces, end + 1);
            return start == std::string::npos ? nullptr : json.c_str() + start;
        }
        position = json.find(key, position + key.size());
    }
    return nullptr;
}

bool readFloat(const std::string& json, const char* name, float& result) {
    const char* start = findValue(json, name);
    if (start == nullptr) {
        return false;
    }
    char* end = nullptr;
    result = std::strtof(start, &end);
    return end != start;
}

bool readUnsigned(const std::string& json, const char* name, uint32_t& result) {
    const char* start = findValue(json, name);
    if (start == nullptr || *start < '0' || *start > '9') {
        return false;
    }
    result = static_cast<uint32_t>(std::strtoul(start, nullptr, 10));
    return true;
}

bool startsWith(const char* text, const std::string& prefix) {
    return std::string(text).compare(0, prefix.size(), prefix) == 0;
}

bool readMode(const std::string& json, ControlMode& mode) {
    const char* start = findValue(json, "mode");
    if (start == nullptr) {
        return false;
    }
    if (startsWith(start, "\"fixed\"")) {
        mode = ControlMode::Fixed;
    } else if (startsWith(start, "\"hysteresis\"")) {
        mode = ControlMode::Hysteresis;
    } else if (startsWith(start, "\"pid\"")) {
        mode = ControlMode::Pid;
    } else {
        return false;
    }
    return true;
}

bool readProfile(const std::string& json, ControlProfile& profile) {
    return readMode(json, profile.mode) &&
           readFloat(json, "target_temperature", profile.targetTemperature) &&
           readFloat(json, "fixed_duty", profile.fixedDuty) &&
           readFloat(json, "hysteresis", profile.hysteresis) &&
           readFloat(json, "kp", profile.kp) && readFloat(json, "ki", profile.ki) &&
           readFloat(json, "kd", profile.kd) &&
           readFloat(json, "min_duty", profile.minDuty) &&
           readFloat(json, "max_duty", profile.maxDuty);
}

}  // namespace

bool parseAssignment(const std::string& json, Assignment& assignment) {
    float interval = 0.0F;
    if (!readFloat(json, "max_temperature", assignment.maxTemperature) ||
        !readFloat(json, "supply_voltage", assignment.supplyVoltage) ||
        !readFloat(json, "report_interval_seconds", interval) || interval < 1.0F) {
        return false;
    }
    assignment.reportIntervalSeconds = static_cast<uint32_t>(interval);

    const char* run = findValue(json, "run");
    if (run == nullptr) {
        return false;
    }
    assignment.hasRun = *run == '{';
    if (!assignment.hasRun) {
        return true;
    }
    return readUnsigned(json, "id", assignment.runId) &&
           readUnsigned(json, "duration_seconds", assignment.durationSeconds) &&
           readUnsigned(json, "next_sequence", assignment.nextSequence) &&
           readProfile(json, assignment.profile);
}

std::string serializeMeasurements(const std::vector<Measurement>& batch) {
    std::string json = "{\"measurements\":[";
    char item[224];
    for (std::size_t index = 0; index < batch.size(); ++index) {
        const Measurement& value = batch[index];
        std::snprintf(item, sizeof(item),
                      "%s{\"sequence\":%lu,\"elapsed_seconds\":%.1f,\"temperature\":%.2f,"
                      "\"humidity\":%.1f,\"current\":%.4f,\"fan_rpm\":%lu,\"duty\":%.1f}",
                      index == 0 ? "" : ",", static_cast<unsigned long>(value.sequence),
                      value.elapsedSeconds, value.temperature, value.humidity,
                      value.current, static_cast<unsigned long>(value.fanRpm), value.duty);
        json += item;
    }
    return json + "]}";
}

bool isAcceptedStatus(int status) {
    return status >= 200 && status < 300;
}

bool isRejectedStatus(int status) {
    // Помилки 4xx не зникнуть після повтору, на відміну від збоїв мережі та 5xx.
    return status >= 400 && status < 500;
}

}  // namespace coolbench
