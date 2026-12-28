#include "windows_gateway.h"

#include <windows.h>
#include <winhttp.h>

#include <memory>

#include "../core/protocol.h"

using coolbench::SendResult;

namespace {

constexpr int kTimeoutMs = 4000;
const char* const kApiPrefix = "/api/v1/device";

struct HandleCloser {
    void operator()(void* handle) const { WinHttpCloseHandle(handle); }
};
using Handle = std::unique_ptr<void, HandleCloser>;

std::wstring widen(const std::string& text) {
    const int size = static_cast<int>(text.size());
    const int length = MultiByteToWideChar(CP_UTF8, 0, text.c_str(), size, nullptr, 0);
    std::wstring result(static_cast<std::size_t>(length), L'\0');
    MultiByteToWideChar(CP_UTF8, 0, text.c_str(), size, result.data(), length);
    return result;
}

std::string readBody(HINTERNET request) {
    std::string body;
    char chunk[2048];
    DWORD received = 0;
    while (WinHttpReadData(request, chunk, sizeof(chunk), &received) && received > 0) {
        body.append(chunk, received);
    }
    return body;
}

SendResult toSendResult(int status) {
    if (coolbench::isAcceptedStatus(status)) {
        return SendResult::Accepted;
    }
    return coolbench::isRejectedStatus(status) ? SendResult::Rejected
                                               : SendResult::Unavailable;
}

}  // namespace

bool WindowsGateway::fetchAssignment(coolbench::Assignment& assignment) {
    std::string response;
    const int status = request(L"GET", "/assignment", "", response);
    return coolbench::isAcceptedStatus(status) &&
           coolbench::parseAssignment(response, assignment);
}

SendResult WindowsGateway::sendMeasurements(
    uint32_t runId, const std::vector<coolbench::Measurement>& batch) {
    std::string response;
    const std::string path = "/runs/" + std::to_string(runId) + "/measurements";
    return toSendResult(
        request(L"POST", path, coolbench::serializeMeasurements(batch), response));
}

SendResult WindowsGateway::finishRun(uint32_t runId, bool isAborted) {
    std::string response;
    const std::string path = "/runs/" + std::to_string(runId) + "/finish";
    const std::string body = isAborted ? "{\"aborted\":true}" : "{\"aborted\":false}";
    return toSendResult(request(L"POST", path, body, response));
}

int WindowsGateway::request(const wchar_t* method, const std::string& path,
                            const std::string& body, std::string& response) {
    if (isOffline_) {
        return 0;
    }
    const std::wstring url = widen(settings_.serverUrl + kApiPrefix + path);
    wchar_t host[256] = {};
    URL_COMPONENTS parts = {};
    parts.dwStructSize = sizeof(parts);
    parts.lpszHostName = host;
    parts.dwHostNameLength = ARRAYSIZE(host);
    parts.dwUrlPathLength = static_cast<DWORD>(-1);
    if (!WinHttpCrackUrl(url.c_str(), 0, 0, &parts)) {
        return 0;
    }

    const Handle session(WinHttpOpen(L"CoolBench-Simulator", WINHTTP_ACCESS_TYPE_NO_PROXY,
                                     nullptr, nullptr, 0));
    if (!session) {
        return 0;
    }
    WinHttpSetTimeouts(session.get(), kTimeoutMs, kTimeoutMs, kTimeoutMs, kTimeoutMs);
    const Handle connection(WinHttpConnect(session.get(), host, parts.nPort, 0));
    if (!connection) {
        return 0;
    }
    const bool isSecure = parts.nScheme == INTERNET_SCHEME_HTTPS;
    const Handle request(WinHttpOpenRequest(connection.get(), method, parts.lpszUrlPath,
                                            nullptr, nullptr, nullptr,
                                            isSecure ? WINHTTP_FLAG_SECURE : 0));
    if (!request) {
        return 0;
    }
    if (isSecure && allowSelfSigned_) {
        // Дозволено лише невідомий центр сертифікації; ім'я та строк перевіряються.
        DWORD flags = SECURITY_FLAG_IGNORE_UNKNOWN_CA;
        WinHttpSetOption(request.get(), WINHTTP_OPTION_SECURITY_FLAGS, &flags,
                         sizeof(flags));
    }
    const std::wstring headers = L"Content-Type: application/json\r\nX-Device-Key: " +
                                 widen(settings_.deviceKey);
    const auto size = static_cast<DWORD>(body.size());
    void* const data = body.empty() ? nullptr : const_cast<char*>(body.data());
    if (!WinHttpSendRequest(request.get(), headers.c_str(), static_cast<DWORD>(-1), data,
                            size, size, 0) ||
        !WinHttpReceiveResponse(request.get(), nullptr)) {
        return 0;
    }
    DWORD status = 0;
    DWORD statusSize = sizeof(status);
    WinHttpQueryHeaders(request.get(), WINHTTP_QUERY_STATUS_CODE | WINHTTP_QUERY_FLAG_NUMBER,
                        nullptr, &status, &statusSize, nullptr);
    response = readBody(request.get());
    return static_cast<int>(status);
}
