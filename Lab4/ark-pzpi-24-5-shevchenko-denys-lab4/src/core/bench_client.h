// Основна бізнес-логіка IoT-клієнта.
#pragma once

#include <cstdint>

#include "cooling_controller.h"
#include "energy_meter.h"
#include "measurement_buffer.h"
#include "ports.h"
#include "signal_filter.h"

namespace coolbench {

class BenchClient {
public:
    enum class State { Idle, Running, Finishing };

    BenchClient(StandHardware& hardware, ServerGateway& gateway, Logger& logger,
                const DeviceSettings& settings);

    // Виконує один крок автомата станів; викликається в головному циклі.
    void step(uint32_t nowMs);

    void applySettings(const DeviceSettings& settings) { settings_ = settings; }
    State state() const { return state_; }
    float energyWattHours() const { return energy_.wattHours(); }
    std::size_t bufferedCount() const { return buffer_.size(); }

private:
    void pollAssignment(uint32_t nowMs);
    void startRun(uint32_t nowMs);
    void controlFan(uint32_t nowMs);
    SensorReading readCalibrated();
    void handleSensorFailure();
    void storeMeasurement(const SensorReading& reading, float elapsedSeconds);
    void transmit(uint32_t nowMs);
    void completeRun(uint32_t nowMs);
    void leaveRun();

    StandHardware& hardware_;
    ServerGateway& gateway_;
    Logger& logger_;
    DeviceSettings settings_;

    CoolingController controller_;
    EnergyMeter energy_;
    MeasurementBuffer buffer_;
    SignalFilter temperatureFilter_;
    SignalFilter humidityFilter_;
    SignalFilter currentFilter_{0.6F};

    Assignment assignment_;
    State state_ = State::Idle;
    uint32_t runStartMs_ = 0;
    float resumedSeconds_ = 0.0F;
    uint32_t lastPollMs_ = 0;
    uint32_t lastSampleMs_ = 0;
    uint32_t lastTransmitMs_ = 0;
    uint32_t nextSequence_ = 0;
    float duty_ = 0.0F;
    int failedReads_ = 0;
    bool isAborted_ = false;
    bool hasPolled_ = false;
};

}  // namespace coolbench
