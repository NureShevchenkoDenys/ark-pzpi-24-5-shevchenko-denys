// Модульні тести бізнес-логіки IoT-клієнта, що виконуються на комп'ютері.
#include <cmath>
#include <functional>
#include <iostream>
#include <string>
#include <vector>

#include "../src/core/bench_client.h"
#include "../src/core/protocol.h"
#include "../src/core/settings_console.h"

using namespace coolbench;

namespace {

int failureCount = 0;

void check(bool condition, const std::string& description) {
    if (!condition) {
        ++failureCount;
        std::cout << "  ПОМИЛКА: " << description << std::endl;
    }
}

void checkNear(double actual, double expected, double tolerance,
               const std::string& description) {
    check(std::fabs(actual - expected) <= tolerance,
          description + ": " + std::to_string(actual) + " замість " +
              std::to_string(expected));
}

struct FakeHardware : StandHardware {
    SensorReading next{40.0F, 45.0F, 0.2F, 1500, true};
    float duty = -1.0F;
    SensorReading read() override { return next; }
    void setFanDuty(float percent) override { duty = percent; }
};

struct FakeGateway : ServerGateway {
    Assignment assignment;
    SendResult result = SendResult::Accepted;
    std::vector<Measurement> received;
    int finishCount = 0;
    bool wasAborted = false;

    bool fetchAssignment(Assignment& target) override {
        target = assignment;
        assignment.hasRun = false;
        return true;
    }
    SendResult sendMeasurements(uint32_t, const std::vector<Measurement>& batch) override {
        if (result == SendResult::Accepted) {
            received.insert(received.end(), batch.begin(), batch.end());
        }
        return result;
    }
    SendResult finishRun(uint32_t, bool isAborted) override {
        ++finishCount;
        wasAborted = isAborted;
        return SendResult::Accepted;
    }
};

struct FakeStorage : SettingsStorage {
    DeviceSettings stored;
    DeviceSettings load() override { return stored; }
    void save(const DeviceSettings& settings) override { stored = settings; }
    void clear() override { stored = DeviceSettings{}; }
};

struct SilentLogger : Logger {
    void info(const std::string&) override {}
};

// Готовий клієнт із випробуванням тривалістю одну хвилину.
struct ClientFixture {
    FakeHardware hardware;
    FakeGateway gateway;
    SilentLogger logger;
    BenchClient client{hardware, gateway, logger, DeviceSettings{}};
    uint32_t nowMs = 0;

    ClientFixture() {
        gateway.assignment.hasRun = true;
        gateway.assignment.runId = 7;
        gateway.assignment.durationSeconds = 60;
        gateway.assignment.profile.fixedDuty = 70.0F;
    }

    void advance(uint32_t seconds) {
        for (uint32_t index = 0; index < seconds * 10; ++index) {
            nowMs += 100;
            client.step(nowMs);
        }
    }
};

void filterRemovesSpikes() {
    SignalFilter filter;
    for (int index = 0; index < 10; ++index) {
        filter.update(25.0F);
    }
    checkNear(filter.update(85.0F), 25.0, 0.001, "поодинокий викид відкинуто");
}

void energyUsesTrapezoids() {
    EnergyMeter meter;
    meter.update(12.0F, 0.0F, 0.0F);
    meter.update(12.0F, 1.0F, 3600.0F);
    checkNear(meter.wattHours(), 6.0, 0.001, "лінійне зростання струму");
}

void hysteresisKeepsStateInsideBand() {
    ControlProfile profile;
    profile.mode = ControlMode::Hysteresis;
    profile.targetTemperature = 30.0F;
    CoolingController controller;
    controller.configure(profile, 60.0F);
    checkNear(controller.update(30.5F, 1.0F), 0, 0, "вимкнено в межах смуги");
    checkNear(controller.update(31.5F, 1.0F), 100, 0, "увімкнено вище смуги");
    checkNear(controller.update(29.5F, 1.0F), 100, 0, "стан збережено в межах смуги");
    checkNear(controller.update(28.5F, 1.0F), 0, 0, "вимкнено нижче смуги");
}

void pidLimitsIntegral() {
    ControlProfile profile;
    profile.mode = ControlMode::Pid;
    profile.targetTemperature = 30.0F;
    profile.kp = 10.0F;
    profile.ki = 1.0F;
    CoolingController controller;
    controller.configure(profile, 80.0F);
    for (int index = 0; index < 1000; ++index) {
        controller.update(50.0F, 1.0F);
    }
    // Без обмеження інтеграла вихід залишився б рівним 100 %.
    check(controller.update(29.0F, 1.0F) < 100.0F, "вихід швидко виходить з насичення");
}

void overheatForcesFullDuty() {
    ControlProfile profile;
    profile.fixedDuty = 10.0F;
    CoolingController controller;
    controller.configure(profile, 60.0F);
    checkNear(controller.update(60.0F, 1.0F), 100, 0, "захист від перегрівання");
}

void bufferKeepsNewestItems() {
    MeasurementBuffer buffer;
    Measurement item;
    for (uint32_t index = 0; index < MeasurementBuffer::kCapacity + 5; ++index) {
        item.sequence = index;
        buffer.push(item);
    }
    check(buffer.lostCount() == 5, "враховано втрачені вимірювання");
    check(buffer.peek(1).front().sequence == 5, "вилучено найдавніші вимірювання");
    buffer.discard(10);
    check(buffer.size() == MeasurementBuffer::kCapacity - 10, "підтверджене вилучено");
}

void clientCompletesRun() {
    ClientFixture fixture;
    fixture.advance(80);
    check(fixture.gateway.received.size() == 13, "передано вимірювання кожні 5 с");
    check(fixture.gateway.finishCount == 1 && !fixture.gateway.wasAborted,
          "випробування завершено один раз");
    check(fixture.client.state() == BenchClient::State::Idle, "клієнт вільний");
    checkNear(fixture.hardware.duty, 0, 0, "вентилятор вимкнено");
}

void clientBuffersWhileOffline() {
    ClientFixture fixture;
    fixture.gateway.result = SendResult::Unavailable;
    fixture.advance(40);
    check(fixture.gateway.received.empty(), "без зв'язку нічого не передано");
    check(fixture.client.bufferedCount() >= 7, "дані збережено в буфері");
    fixture.gateway.result = SendResult::Accepted;
    fixture.advance(40);
    bool isContinuous = fixture.gateway.received.size() == 13;
    for (std::size_t index = 0; index < fixture.gateway.received.size(); ++index) {
        isContinuous = isContinuous && fixture.gateway.received[index].sequence == index;
    }
    check(isContinuous, "після відновлення зв'язку пропусків немає");
}

void clientAbortsOnSensorFailure() {
    ClientFixture fixture;
    fixture.advance(20);
    fixture.hardware.next.isValid = false;
    fixture.advance(1);
    checkNear(fixture.hardware.duty, 100, 0, "безпечний режим обдуву");
    fixture.advance(20);
    check(fixture.gateway.wasAborted, "випробування перервано");
}

void clientResumesAfterRestart() {
    ClientFixture fixture;
    fixture.gateway.assignment.nextSequence = 6;
    fixture.advance(50);
    check(!fixture.gateway.received.empty() &&
              fixture.gateway.received.front().sequence == 6,
          "нумерацію продовжено");
    check(fixture.gateway.finishCount == 1, "ураховано час до перезавантаження");
}

void consoleValidatesSettings() {
    FakeStorage storage;
    SettingsConsole console(storage);
    console.execute("set wifi_name Лабораторія 1");
    console.execute("set wifi_password secret");
    console.execute("set temperature_offset -0.5");
    check(storage.stored.wifiName == "Лабораторія 1", "назва з пробілом");
    checkNear(storage.stored.temperatureOffset, -0.5, 0.001, "зсув температури");
    check(console.execute("set temperature_offset 99").action == ConsoleAction::None,
          "завеликий зсув відхилено");
    check(console.execute("set server_url ftp://host").action == ConsoleAction::None,
          "хибну адресу відхилено");
    check(console.execute("show").text.find("secret") == std::string::npos,
          "пароль приховано");
    check(console.execute("restart").action == ConsoleAction::Restart, "перезапуск");
    console.execute("reset");
    check(storage.stored.wifiName.empty(), "заводські налаштування");
}

void protocolParsesAssignment() {
    const std::string json =
        "{\"max_temperature\":60.0,\"supply_voltage\":12.0,"
        "\"report_interval_seconds\":5.0,\"run\":{\"id\":3,\"duration_seconds\":600,"
        "\"next_sequence\":2,\"mode\":\"pid\",\"target_temperature\":35.0,"
        "\"fixed_duty\":100.0,\"hysteresis\":1.0,\"kp\":12.0,\"ki\":0.15,\"kd\":5.0,"
        "\"min_duty\":15.0,\"max_duty\":100.0}}";
    Assignment assignment;
    check(parseAssignment(json, assignment), "завдання розібрано");
    check(assignment.runId == 3 && assignment.nextSequence == 2, "номери завдання");
    check(assignment.profile.mode == ControlMode::Pid, "режим регулятора");
    checkNear(assignment.profile.ki, 0.15, 0.0001, "інтегральний коефіцієнт");
    // Значення режиму збігається з назвою поля "hysteresis".
    std::string ambiguous = json;
    ambiguous.replace(ambiguous.find("\"pid\""), 5, "\"hysteresis\"");
    check(parseAssignment(ambiguous, assignment), "однакові назва та значення");
    checkNear(assignment.profile.hysteresis, 1.0, 0.0001, "ширина гістерезису");
    check(!parseAssignment("{\"error\":1}", assignment), "хибну відповідь відхилено");
}

}  // namespace

int main() {
    const std::vector<std::pair<std::string, std::function<void()>>> tests = {
        {"фільтр вилучає викиди", filterRemovesSpikes},
        {"енергія за методом трапецій", energyUsesTrapezoids},
        {"гістерезис", hysteresisKeepsStateInsideBand},
        {"обмеження інтеграла ПІД-регулятора", pidLimitsIntegral},
        {"захист від перегрівання", overheatForcesFullDuty},
        {"переповнення буфера", bufferKeepsNewestItems},
        {"повне випробування", clientCompletesRun},
        {"робота без зв'язку", clientBuffersWhileOffline},
        {"відмова датчика", clientAbortsOnSensorFailure},
        {"продовження після перезавантаження", clientResumesAfterRestart},
        {"консоль налаштувань", consoleValidatesSettings},
        {"розбір завдання", protocolParsesAssignment},
    };
    for (const auto& [name, test] : tests) {
        const int before = failureCount;
        test();
        std::cout << (failureCount == before ? "[ OK ] " : "[FAIL] ") << name << std::endl;
    }
    std::cout << "Тестів: " << tests.size() << ", помилок: " << failureCount << std::endl;
    return failureCount == 0 ? 0 : 1;
}
