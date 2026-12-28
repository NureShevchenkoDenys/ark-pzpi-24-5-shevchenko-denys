#include "bench_client.h"

#include <algorithm>
#include <string>

namespace coolbench {

namespace {

constexpr uint32_t kPollIntervalMs = 5000;
constexpr uint32_t kTransmitIntervalMs = 5000;
constexpr std::size_t kBatchSize = 50;
constexpr int kMaxFailedReads = 5;
constexpr float kMsPerSecond = 1000.0F;

}  // namespace

BenchClient::BenchClient(StandHardware& hardware, ServerGateway& gateway, Logger& logger,
                         const DeviceSettings& settings)
    : hardware_(hardware), gateway_(gateway), logger_(logger), settings_(settings) {}

void BenchClient::step(uint32_t nowMs) {
    switch (state_) {
        case State::Idle:
            pollAssignment(nowMs);
            break;
        case State::Running:
            controlFan(nowMs);
            transmit(nowMs);
            break;
        case State::Finishing:
            transmit(nowMs);
            completeRun(nowMs);
            break;
    }
}

void BenchClient::pollAssignment(uint32_t nowMs) {
    // Різниця беззнакових чисел правильна і після переповнення лічильника часу.
    if (hasPolled_ && nowMs - lastPollMs_ < kPollIntervalMs) {
        return;
    }
    hasPolled_ = true;
    lastPollMs_ = nowMs;
    Assignment assignment;
    if (!gateway_.fetchAssignment(assignment)) {
        logger_.info("Сервер недоступний, повторна спроба через 5 с");
        return;
    }
    if (assignment.hasRun) {
        assignment_ = assignment;
        startRun(nowMs);
    }
}

void BenchClient::startRun(uint32_t nowMs) {
    controller_.configure(assignment_.profile, assignment_.maxTemperature);
    energy_.reset();
    buffer_.clear();
    temperatureFilter_.reset();
    humidityFilter_.reset();
    currentFilter_.reset();

    // Після перезавантаження випробування продовжується з останнього запису.
    nextSequence_ = assignment_.nextSequence;
    resumedSeconds_ = static_cast<float>(nextSequence_ * assignment_.reportIntervalSeconds);
    runStartMs_ = nowMs;
    lastSampleMs_ = nowMs - settings_.samplePeriodMs;
    lastTransmitMs_ = nowMs;
    failedReads_ = 0;
    isAborted_ = false;
    state_ = State::Running;
    logger_.info("Розпочато випробування № " + std::to_string(assignment_.runId));
}

void BenchClient::controlFan(uint32_t nowMs) {
    const uint32_t sinceSampleMs = nowMs - lastSampleMs_;
    if (sinceSampleMs < settings_.samplePeriodMs) {
        return;
    }
    lastSampleMs_ = nowMs;
    const SensorReading reading = readCalibrated();
    if (!reading.isValid) {
        handleSensorFailure();
        return;
    }
    failedReads_ = 0;

    const float interval = static_cast<float>(sinceSampleMs) / kMsPerSecond;
    energy_.update(assignment_.supplyVoltage, reading.current, interval);
    duty_ = controller_.update(reading.temperature, interval);
    hardware_.setFanDuty(duty_);

    const float elapsed =
        resumedSeconds_ + static_cast<float>(nowMs - runStartMs_) / kMsPerSecond;
    const auto nextReport =
        static_cast<float>(nextSequence_ * assignment_.reportIntervalSeconds);
    if (elapsed >= nextReport) {
        storeMeasurement(reading, elapsed);
    }
    if (elapsed >= static_cast<float>(assignment_.durationSeconds)) {
        state_ = State::Finishing;
    }
}

SensorReading BenchClient::readCalibrated() {
    SensorReading reading = hardware_.read();
    if (!reading.isValid) {
        return reading;
    }
    reading.temperature =
        temperatureFilter_.update(reading.temperature + settings_.temperatureOffset);
    const float humidity =
        humidityFilter_.update(reading.humidity + settings_.humidityOffset);
    reading.humidity = std::max(0.0F, std::min(humidity, 100.0F));
    reading.current =
        std::max(0.0F, currentFilter_.update(reading.current * settings_.currentScale));
    return reading;
}

void BenchClient::handleSensorFailure() {
    // Без достовірної температури безпечним є лише максимальний обдув.
    duty_ = controller_.failSafeDuty();
    hardware_.setFanDuty(duty_);
    if (++failedReads_ >= kMaxFailedReads) {
        logger_.info("Датчик не відповідає, випробування перервано");
        isAborted_ = true;
        state_ = State::Finishing;
    }
}

void BenchClient::storeMeasurement(const SensorReading& reading, float elapsedSeconds) {
    Measurement measurement;
    measurement.sequence = nextSequence_++;
    measurement.elapsedSeconds = elapsedSeconds;
    measurement.temperature = reading.temperature;
    measurement.humidity = reading.humidity;
    measurement.current = reading.current;
    measurement.fanRpm = reading.fanRpm;
    measurement.duty = duty_;
    buffer_.push(measurement);
}

void BenchClient::transmit(uint32_t nowMs) {
    if (buffer_.size() == 0 || nowMs - lastTransmitMs_ < kTransmitIntervalMs) {
        return;
    }
    lastTransmitMs_ = nowMs;
    const auto batch = buffer_.peek(kBatchSize);
    switch (gateway_.sendMeasurements(assignment_.runId, batch)) {
        case SendResult::Accepted:
            // Дані вилучаються лише після підтвердження сервера.
            buffer_.discard(batch.size());
            break;
        case SendResult::Rejected:
            logger_.info("Сервер закрив випробування");
            leaveRun();
            break;
        case SendResult::Unavailable:
            logger_.info("Немає зв'язку, у буфері " + std::to_string(buffer_.size()));
            break;
    }
}

void BenchClient::completeRun(uint32_t nowMs) {
    if (state_ != State::Finishing || buffer_.size() > 0) {
        return;
    }
    if (hasPolled_ && nowMs - lastPollMs_ < kPollIntervalMs) {
        return;
    }
    lastPollMs_ = nowMs;
    if (gateway_.finishRun(assignment_.runId, isAborted_) != SendResult::Unavailable) {
        logger_.info("Випробування завершено, енергія " +
                     std::to_string(energy_.wattHours()) + " Вт·год");
        leaveRun();
    }
}

void BenchClient::leaveRun() {
    duty_ = 0.0F;
    hardware_.setFanDuty(duty_);
    buffer_.clear();
    state_ = State::Idle;
}

}  // namespace coolbench
