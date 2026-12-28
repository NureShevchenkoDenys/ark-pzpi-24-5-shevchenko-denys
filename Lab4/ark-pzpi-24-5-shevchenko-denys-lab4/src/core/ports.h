// Інтерфейси, що відокремлюють логіку клієнта від апаратної платформи.
#pragma once

#include <cstdint>
#include <string>
#include <vector>

#include "settings.h"

namespace coolbench {

// Датчики та вентилятор стенда.
class StandHardware {
public:
    virtual ~StandHardware() = default;
    virtual SensorReading read() = 0;
    virtual void setFanDuty(float percent) = 0;
};

// Результат передавання даних на сервер.
enum class SendResult { Accepted, Rejected, Unavailable };

// Канал зв'язку із серверною частиною.
class ServerGateway {
public:
    virtual ~ServerGateway() = default;
    virtual bool fetchAssignment(Assignment& assignment) = 0;
    virtual SendResult sendMeasurements(uint32_t runId,
                                        const std::vector<Measurement>& batch) = 0;
    virtual SendResult finishRun(uint32_t runId, bool isAborted) = 0;
};

// Енергонезалежне сховище налаштувань.
class SettingsStorage {
public:
    virtual ~SettingsStorage() = default;
    virtual DeviceSettings load() = 0;
    virtual void save(const DeviceSettings& settings) = 0;
    virtual void clear() = 0;
};

// Вивід діагностичних повідомлень.
class Logger {
public:
    virtual ~Logger() = default;
    virtual void info(const std::string& message) = 0;
};

}  // namespace coolbench
