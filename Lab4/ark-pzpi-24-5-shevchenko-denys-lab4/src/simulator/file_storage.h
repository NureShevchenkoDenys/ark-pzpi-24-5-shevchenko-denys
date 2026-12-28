// Зберігання налаштувань симулятора у текстовому файлі.
#pragma once

#include <cstdio>
#include <fstream>
#include <string>

#include "../core/ports.h"

class FileStorage : public coolbench::SettingsStorage {
public:
    explicit FileStorage(std::string path) : path_(std::move(path)) {}

    coolbench::DeviceSettings load() override {
        coolbench::DeviceSettings settings;
        std::ifstream file(path_);
        std::string numbers;
        if (std::getline(file, settings.wifiName) &&
            std::getline(file, settings.wifiPassword) &&
            std::getline(file, settings.serverUrl) &&
            std::getline(file, settings.deviceKey)) {
            file >> settings.temperatureOffset >> settings.humidityOffset >>
                settings.currentScale >> settings.samplePeriodMs;
        }
        // Пошкоджений файл рівнозначний відсутності налаштувань.
        return file.fail() ? coolbench::DeviceSettings{} : settings;
    }

    void save(const coolbench::DeviceSettings& settings) override {
        std::ofstream file(path_, std::ios::trunc);
        file << settings.wifiName << '\n'
             << settings.wifiPassword << '\n'
             << settings.serverUrl << '\n'
             << settings.deviceKey << '\n'
             << settings.temperatureOffset << ' ' << settings.humidityOffset << ' '
             << settings.currentScale << ' ' << settings.samplePeriodMs << '\n';
    }

    void clear() override { std::remove(path_.c_str()); }

private:
    std::string path_;
};
