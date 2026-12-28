// Перетворення повідомлень Web API у формат JSON і назад.
#pragma once

#include <string>
#include <vector>

#include "settings.h"

namespace coolbench {

// Розбирає відповідь на запит завдання; повертає false за хибної структури.
bool parseAssignment(const std::string& json, Assignment& assignment);

std::string serializeMeasurements(const std::vector<Measurement>& batch);

// Перетворює HTTP-статус на рішення щодо подальшої долі даних.
bool isAcceptedStatus(int status);
bool isRejectedStatus(int status);

}  // namespace coolbench
