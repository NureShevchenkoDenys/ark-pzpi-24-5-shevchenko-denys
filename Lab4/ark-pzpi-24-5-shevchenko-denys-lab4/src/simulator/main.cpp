// Програмний симулятор стенда: та сама бізнес-логіка, що й у прошивці ESP32.
#include <windows.h>

#include <chrono>
#include <cstdlib>
#include <iostream>
#include <mutex>
#include <queue>
#include <string>
#include <thread>

#include "../core/bench_client.h"
#include "../core/settings_console.h"
#include "file_storage.h"
#include "thermal_model.h"
#include "windows_gateway.h"

namespace {

constexpr uint32_t kStepMs = 100;
constexpr double kMaxSpeed = 200.0;
constexpr double kInitialTemperature = 50.0;
const char* const kSimulatorHelp =
    "Імітація збоїв: fault sensor|fan|network, repair, quit";

struct Options {
    double speed = 1.0;
    int runCount = 0;
    bool allowSelfSigned = false;
    std::string settingsPath = "device_settings.txt";
};

// Черга команд, які користувач уводить паралельно з роботою стенда.
class CommandQueue {
public:
    void push(std::string line) {
        const std::lock_guard<std::mutex> lock(mutex_);
        lines_.push(std::move(line));
    }

    bool pop(std::string& line) {
        const std::lock_guard<std::mutex> lock(mutex_);
        if (lines_.empty()) {
            return false;
        }
        line = std::move(lines_.front());
        lines_.pop();
        return true;
    }

private:
    std::mutex mutex_;
    std::queue<std::string> lines_;
};

class ConsoleLogger : public coolbench::Logger {
public:
    void info(const std::string& message) override {
        std::cout << "[стенд] " << message << std::endl;
    }
};

bool parseOptions(int argc, char** argv, Options& options) {
    for (int index = 1; index < argc; ++index) {
        const std::string name = argv[index];
        const bool hasValue = index + 1 < argc;
        if (name == "--allow-self-signed") {
            options.allowSelfSigned = true;
        } else if (name == "--speed" && hasValue) {
            options.speed = std::atof(argv[++index]);
        } else if (name == "--runs" && hasValue) {
            options.runCount = std::atoi(argv[++index]);
        } else if (name == "--settings" && hasValue) {
            options.settingsPath = argv[++index];
        } else {
            return false;
        }
    }
    return options.speed > 0.0 && options.speed <= kMaxSpeed;
}

class Simulator {
public:
    explicit Simulator(const Options& options)
        : options_(options),
          storage_(options.settingsPath),
          console_(storage_),
          gateway_(options.allowSelfSigned),
          client_(stand_, gateway_, logger_, console_.settings()) {
        gateway_.configure(console_.settings());
    }

    void run(CommandQueue& commands) {
        const auto realStep =
            std::chrono::duration<double, std::milli>(kStepMs / options_.speed);
        auto nextStep = std::chrono::steady_clock::now();
        while (!isStopped_) {
            std::string line;
            while (commands.pop(line)) {
                execute(line);
            }
            advance();
            nextStep +=
                std::chrono::duration_cast<std::chrono::steady_clock::duration>(realStep);
            std::this_thread::sleep_until(nextStep);
        }
    }

private:
    void advance() {
        using State = coolbench::BenchClient::State;
        const State previous = client_.state();
        nowMs_ += kStepMs;
        stand_.advance(kStepMs / 1000.0);
        client_.step(nowMs_);
        if (previous == State::Idle && client_.state() == State::Running) {
            // Однакова початкова температура робить випробування порівнянними.
            stand_.setInitialTemperature(kInitialTemperature);
        }
        if (previous != State::Idle && client_.state() == State::Idle) {
            ++finishedRuns_;
            isStopped_ = finishedRuns_ == options_.runCount;
        }
    }

    void execute(const std::string& line) {
        if (line == "quit") {
            isStopped_ = true;
        } else if (line == "fault sensor") {
            stand_.setSensorFault(true);
        } else if (line == "fault fan") {
            stand_.setFanBlocked(true);
        } else if (line == "fault network") {
            gateway_.setOffline(true);
        } else if (line == "repair") {
            stand_.setSensorFault(false);
            stand_.setFanBlocked(false);
            gateway_.setOffline(false);
        } else {
            executeSettingsCommand(line);
        }
    }

    void executeSettingsCommand(const std::string& line) {
        const auto reply = console_.execute(line);
        std::cout << reply.text << std::endl;
        if (line == "help") {
            std::cout << kSimulatorHelp << std::endl;
        }
        if (reply.action != coolbench::ConsoleAction::None) {
            gateway_.configure(console_.settings());
            client_.applySettings(console_.settings());
        }
    }

    Options options_;
    FileStorage storage_;
    coolbench::SettingsConsole console_;
    SimulatedStand stand_;
    WindowsGateway gateway_;
    ConsoleLogger logger_;
    coolbench::BenchClient client_;
    uint32_t nowMs_ = 0;
    int finishedRuns_ = 0;
    bool isStopped_ = false;
};

}  // namespace

int main(int argc, char** argv) {
    SetConsoleOutputCP(CP_UTF8);
    Options options;
    if (!parseOptions(argc, argv, options)) {
        std::cerr << "simulator [--speed 1..200] [--runs N] [--settings файл] "
                     "[--allow-self-signed]"
                  << std::endl;
        return EXIT_FAILURE;
    }

    static CommandQueue commands;
    std::thread([] {
        std::string line;
        while (std::getline(std::cin, line)) {
            commands.push(line);
        }
    }).detach();

    Simulator(options).run(commands);
    // Потік читання консолі не має власних ресурсів, тому процес можна завершити.
    std::cout.flush();
    std::_Exit(EXIT_SUCCESS);
}
