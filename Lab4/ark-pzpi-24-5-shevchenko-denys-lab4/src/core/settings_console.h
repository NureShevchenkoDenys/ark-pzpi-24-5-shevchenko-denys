// Текстові команди налаштування IoT-клієнта через послідовний порт.
#pragma once

#include <string>

#include "ports.h"
#include "settings.h"

namespace coolbench {

// Дія, яку головна програма має виконати після команди.
enum class ConsoleAction { None, SettingsChanged, Restart };

struct ConsoleReply {
    std::string text;
    ConsoleAction action = ConsoleAction::None;
};

class SettingsConsole {
public:
    explicit SettingsConsole(SettingsStorage& storage);

    // Виконує команди help, show, set, reset та restart.
    ConsoleReply execute(const std::string& line);

    const DeviceSettings& settings() const { return settings_; }

private:
    ConsoleReply assign(const std::string& name, const std::string& value);
    std::string describe() const;

    SettingsStorage& storage_;
    DeviceSettings settings_;
};

}  // namespace coolbench
