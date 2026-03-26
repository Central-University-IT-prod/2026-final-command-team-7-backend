ERROR_CATALOG: dict[int, tuple[str, str, str]] = {
    400: ("BAD_REQUEST", "Некорректный запрос", "Параметры запроса или тело запроса содержат ошибку."),
    401: ("UNAUTHORIZED", "Не авторизован", "Отсутствует или недействителен токен доступа."),
    403: ("FORBIDDEN", "Доступ запрещен", "Недостаточно прав или пользователь заблокирован/неактивен."),
    404: ("NOT_FOUND", "Ресурс не найден", "Запрошенный объект не существует."),
    409: ("CONFLICT", "Конфликт состояния", "Операция конфликтует с текущим состоянием данных."),
    422: ("VALIDATION_FAILED", "Ошибка валидации", "Тело или параметры запроса не прошли валидацию."),
    500: ("INTERNAL_SERVER_ERROR", "Внутренняя ошибка сервера", "Непредвиденная ошибка на стороне сервера."),
    503: ("SERVICE_UNAVAILABLE", "Сервис недоступен", "Временная недоступность зависимостей сервиса."),
}


def error_responses(*status_codes: int) -> dict[int, dict]:
    responses: dict[int, dict] = {}
    for status_code in status_codes:
        code, message, description = ERROR_CATALOG[status_code]
        responses[status_code] = {
            "description": description,
            "content": {
                "application/json": {
                    "example": {
                        "traceId": "b3f6f2e2-16d8-4ff0-8a96-2b8bd2db9f80",
                        "timestamp": "2026-03-16T18:04:22.123456+00:00",
                        "path": "/api/example",
                        "error": {
                            "code": code,
                            "message": message,
                        },
                    }
                }
            },
        }
    return responses

