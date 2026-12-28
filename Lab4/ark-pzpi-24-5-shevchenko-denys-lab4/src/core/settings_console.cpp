#include "settings_console.h"

#include <cmath>
#include <cstdlib>
#include <sstream>

namespace coolbench {

namespace {

constexpr float kMaxOffset = 10.0F;
constexpr float kMinScale = 0.5F;
constexpr float kMaxScale = 2.0F;
constexpr float kMinPeriodMs = 200.0F;
constexpr float kMaxPeriodMs = 5000.0F;

const char* const kHelp =
    "help | show | set <параметр> <значення> | reset | restart\n"
    "Параметри: wifi_name, wifi_password, server_url, device_key,\n"
    "temperature_offset, humidity_offset, current_scale, sample_period_ms";

// Перетворює весь рядок на число в заданих межах.
bool parseNumber(const std::string& text, float low, float high, float& result) {
    char* end = nullptr;
    const float value = std::strtof(text.c_str(), &end);
    const bool isComplete = !text.empty() && *end == '\0';
    if (!isComplete || !std::isfinite(value) || value < low || value > high) {
        return false;
    }
    result = value;
    return true;
}

bool isServerUrl(const std::string& value) {
    return value.rfind("https://", 0) == 0 || value.rfind("http://", 0) == 0;
}

std::string mask(const std::string& secret) {
    return secret.empty() ? "(не задано)" : "********";
}

}  // namespace

SettingsConsole::SettingsConsole(SettingsStorage& storage)
    : storage_(storage), settings_(storage.load()) {}

ConsoleReply SettingsConsole::execute(const std::string& line) {
    std::istringstream input(line);
    std::string command;
    input >> command;
    if (command == "show") {
        return {describe()};
    }
    if (command == "set") {
        std::string name;
        std::string value;
        input >> name;
        // Назва мережі та пароль можуть містити пробіли.
        std::getline(input >> std::ws, value);
        return assign(name, value);
    }
    if (command == "reset") {
        storage_.clear();
        settings_ = DeviceSettings{};
        return {"Відновлено заводські налаштування", ConsoleAction::SettingsChanged};
    }
    if (command == "restart") {
        return {"Перезавантаження", ConsoleAction::Restart};
    }
    return {kHelp};
}

ConsoleReply SettingsConsole::assign(const std::string& name, const std::string& value) {
    bool isValid = !value.empty();
    float number = 0.0F;
    if (name == "wifi_name" && isValid) {
        settings_.wifiName = value;
    } else if (name == "wifi_password" && isValid) {
        settings_.wifiPassword = value;
    } else if (name == "server_url" && isServerUrl(value)) {
        settings_.serverUrl = value;
    } else if (name == "device_key" && isValid) {
        settings_.deviceKey = value;
    } else if (name == "temperature_offset" &&
               parseNumber(value, -kMaxOffset, kMaxOffset, number)) {
        settings_.temperatureOffset = number;
    } else if (name == "humidity_offset" &&
               parseNumber(value, -kMaxOffset, kMaxOffset, number)) {
        settings_.humidityOffset = number;
    } else if (name == "current_scale" &&
               parseNumber(value, kMinScale, kMaxScale, number)) {
        settings_.currentScale = number;
    } else if (name == "sample_period_ms" &&
               parseNumber(value, kMinPeriodMs, kMaxPeriodMs, number)) {
        settings_.samplePeriodMs = static_cast<uint32_t>(number);
    } else {
        isValid = false;
    }
    if (!isValid) {
        return {"Невідомий параметр або неприпустиме значення"};
    }
    storage_.save(settings_);
    return {"Збережено: " + name, ConsoleAction::SettingsChanged};
}

std::string SettingsConsole::describe() const {
    std::ostringstream output;
    output << "wifi_name = " << settings_.wifiName << '\n'
           << "wifi_password = " << mask(settings_.wifiPassword) << '\n'
           << "server_url = " << settings_.serverUrl << '\n'
           << "device_key = " << mask(settings_.deviceKey) << '\n'
           << "temperature_offset = " << settings_.temperatureOffset << '\n'
           << "humidity_offset = " << settings_.humidityOffset << '\n'
           << "current_scale = " << settings_.currentScale << '\n'
           << "sample_period_ms = " << settings_.samplePeriodMs;
    return output.str();
}

}  // namespace coolbench
