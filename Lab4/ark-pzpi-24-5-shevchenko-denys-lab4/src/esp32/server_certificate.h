// Кореневий сертифікат, якому довіряє пристрій під час з'єднання HTTPS.
// Замініть вміст на сертифікат свого сервера (файл instance/server.crt).
#pragma once

static const char kServerCertificate[] = R"PEM(
-----BEGIN CERTIFICATE-----
-----END CERTIFICATE-----
)PEM";
