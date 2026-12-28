// Зв'язок симулятора із сервером засобами WinHTTP.
#pragma once

#include <atomic>
#include <string>

#include "../core/ports.h"

class WindowsGateway : public coolbench::ServerGateway {
public:
    explicit WindowsGateway(bool allowSelfSigned) : allowSelfSigned_(allowSelfSigned) {}

    void configure(const coolbench::DeviceSettings& settings) { settings_ = settings; }
    void setOffline(bool isOffline) { isOffline_ = isOffline; }

    bool fetchAssignment(coolbench::Assignment& assignment) override;
    coolbench::SendResult sendMeasurements(
        uint32_t runId, const std::vector<coolbench::Measurement>& batch) override;
    coolbench::SendResult finishRun(uint32_t runId, bool isAborted) override;

private:
    // Повертає HTTP-статус або нуль, якщо сервер недоступний.
    int request(const wchar_t* method, const std::string& path, const std::string& body,
                std::string& response);

    coolbench::DeviceSettings settings_;
    bool allowSelfSigned_;
    bool isOffline_ = false;
};
