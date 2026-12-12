# REST API Документация

* **Базовый префикс:** `/api`
* **Формат:** `application/json`
* **Авторизация:** `Bearer <access_token>`

> **Модель данных и учетных записей:** Персональные карточки студентов (`students`), преподавателей (`teachers`), группы (`groups`), предметы (`subjects`) и расписание (`pairs`) предзагружаются в БД сторонне. Пользователь при регистрации вводит только корпоративную почту (`login`) и задает пароль.

---

## Содержание
1. [Единый формат возврата ошибок](#единый-формат-возврата-ошибок)
2. [Общие и справочные эндпоинты](#1-общие-и-справочные-эндпоинты)
3. [Авторизация и управление аккаунтом](#2-авторизация-и-управление-аккаунтом)
4. [Функционал студента](#3-функционал-студента)
5. [Функционал преподавателя](#4-функционал-преподавателя)
6. [Функционал администрации НГУ](#5-функционал-администрации-нгу)

---

## Единый формат возврата ошибок

При любой ошибке сервер возвращает JSON-объект единой структуры:

```json
{
  "error": "ValidationError",
  "message": "Ошибка валидации входных данных",
  "details": [
    {
      "field": "grades[0].grade",
      "issue": "Значение оценки должно быть от 2 до 5"
    }
  ]
}
```

| HTTP Код | Код `error` | Описание |
|---|---|---|
| `400` | `BadRequest` | Некорректный синтаксис JSON или неверные query-параметры |
| `401` | `Unauthorized` | Токен отсутствует, истек, отозван или неверные логин/пароль |
| `403` | `Forbidden` | Недостаточно прав (чужая ведомость или несоответствующая роль) |
| `404` | `NotFound` | Запись (почта, пара, студент, группа) не найдена |
| `409` | `Conflict` | Аккаунт уже активирован ранее |
| `422` | `ValidationError` | Данные не прошли проверку Pydantic-схемы |
| `500` | `InternalServerError` | Внутренняя ошибка сервера или пула БД |

---

## 1. Общие и справочные эндпоинты

### `GET /api/current-semester`
* **Доступ:** Публичный
* **Описание:** Возвращает название и год текущего учебного семестра.
* **Ответ `200 OK`:**
```json
{ "name": "Осенний семестр", "year": 2026 }
```

### `GET /api/attestation-schedule`
* **Доступ:** Публичный
* **Описание:** Возвращает расписание контрольных недель (`test_week_num`) на текущий семестр.
* **Ответ `200 OK`:**
```json
[
  { "week": 1, "dates": "6-12 октября" },
  { "week": 2, "dates": "16-22 ноября" }
]
```

---

## 2. Авторизация и управление аккаунтом

### `POST /api/auth/register`
* **Доступ:** Публичный
* **Описание:** Запрос на активацию предзагруженного аккаунта по корпоративной почте (`login`) и установку пароля. На указанную почту отправляется код подтверждения; учетная запись пока не активируется. Для завершения регистрации необходимо подтвердить e-mail через `POST /api/auth/verify`.
* **Тело запроса:**
```json
{
  "login": "ivanov.i@g.nsu.ru",
  "password": "MyStrongPassword123"
}
```
* **Ответ `200 OK`:**
```json
{ "message": "Требуется верификация e-mail" }
```
* **Возможные ошибки:**
```json
// 404 Not Found
{ "error": "NotFound", "message": "Пользователь с указанной почтой не найден в списках НГУ" }

// 409 Conflict
{ "error": "Conflict", "message": "Аккаунт для этой почты уже активирован. Используйте вход в систему" }

// 422 ValidationError
{ "error": "ValidationError", "message": "Пароль должен содержать минимум 8 символов" }
```

### `POST /api/auth/verify`
* **Доступ:** Публичный
* **Описание:** Подтверждение кода из письма, отправленного при регистрации. Активирует аккаунт, сохраняет `password_hash` и возвращает пару токенов.
* **Тело запроса:**
```json
{
  "login": "ivanov.i@g.nsu.ru",
  "verify_code": "482910"
}
```
* **Ответ `201 Created`:**
```json
{
  "message": "Аккаунт успешно активирован",
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "refresh_token": "dGhpc2lzcmVmcmVzaA...",
  "role": "student"
}
```
* **Возможные ошибки:**
```json
// 400 BadRequest
{ "error": "BadRequest", "message": "Неверный или просроченный код подтверждения" }

// 404 Not Found
{ "error": "NotFound", "message": "Пользователь с указанной почтой не найден в списках НГУ" }

// 409 Conflict
{ "error": "Conflict", "message": "Аккаунт для этой почты уже активирован. Используйте вход в систему" }
```

### `POST /api/auth/login`
* **Доступ:** Публичный
* **Описание:** Вход по активированной корпоративной почте и паролю.
* **Тело запроса:**
```json
{
  "login": "ivanov.i@g.nsu.ru",
  "password": "MyStrongPassword123"
}
```
* **Ответ `200 OK`:**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "refresh_token": "dGhpc2lzcmVmcmVzaA...",
  "role": "student"
}
```
* **Возможные ошибки:**
```json
// 401 Unauthorized
{ "error": "Unauthorized", "message": "Неверный логин или пароль" }

// 403 Forbidden
{ "error": "Forbidden", "message": "Аккаунт еще не активирован. Пройдите регистрацию и подтвердите e-mail" }
```

### `POST /api/auth/refresh`
* **Доступ:** Авторизованные
* **Описание:** Обновление истекшего `access_token` по действующему `refresh_token`.
* **Тело запроса:**
```json
{ "refresh_token": "dGhpc2lzcmVmcmVzaA..." }
```
* **Ответ `200 OK`:**
```json
{ "access_token": "eyJhbGciOiJIUzI1NiIs..." }
```
* **Возможные ошибки:**
```json
// 401 Unauthorized
{ "error": "Unauthorized", "message": "Refresh-токен недействителен, истек или был отозван" }
```

### `POST /api/auth/logout`
* **Доступ:** Авторизованные
* **Описание:** Выход из системы: отзыв refresh-токена и добавление текущего access-токена в черный список.
* **Тело запроса:**
```json
{ "refresh_token": "dGhpc2lzcmVmcmVzaA..." }
```
* **Ответ `200 OK`:**
```json
{ "message": "Выход выполнен успешно" }
```

### `POST /api/auth/change-password`
* **Доступ:** Авторизованные
* **Описание:** Смена пароля в личном кабинете (проверка старого пароля → сохранение нового `password_hash`).
* **Тело запроса:**
```json
{
  "old_password": "MyStrongPassword123",
  "new_password": "NewStrongPassword456"
}
```
* **Ответ `200 OK`:**
```json
{ "message": "Пароль успешно изменен" }
```
* **Возможные ошибки:**
```json
// 401 Unauthorized
{ "error": "Unauthorized", "message": "Неверный текущий пароль" }

// 422 ValidationError
{ "error": "ValidationError", "message": "Новый пароль должен отличаться от старого и содержать минимум 8 символов" }
```

### `POST /api/auth/reset-password`
* **Доступ:** Публичный
* **Описание:** Сброс забытого пароля через отправку кода/ссылки подтверждения на корпоративную почту `login`.
* **Тело запроса (шаг 1: запрос письма):**
```json
{ "login": "ivanov.i@g.nsu.ru" }
```
* **Тело запроса (шаг 2: подтверждение сброса):**
```json
{
  "login": "ivanov.i@g.nsu.ru",
  "reset_code": "482910",
  "new_password": "RecoveredPassword789"
}
```
* **Ответ `200 OK`:**
```json
{ "message": "Пароль успешно восстановлен" }
```
* **Возможные ошибки:**
```json
// 404 Not Found
{ "error": "NotFound", "message": "Пользователь с такой почтой не найден" }

// 400 BadRequest
{ "error": "BadRequest", "message": "Неверный или просроченный код подтверждения" }
```

### `GET /api/me`
* **Доступ:** Авторизованные
* **Описание:** Возвращает профиль пользователя из таблиц `users` и `students` / `teachers`.
* **Ответ `200 OK` (студент):**
```json
{
  "id": 12,
  "first_name": "Иван",
  "last_name": "Иванов",
  "middle_name": "Иванович",
  "login": "ivanov.i@g.nsu.ru",
  "role": "student",
  "student_info": {
    "record_book_num": "23201",
    "actual_group_id": 5,
    "group_name": "23201",
    "faculty": "ФИТ",
    "ed_start_year": 2023,
    "ed_end_year": 2027,
    "dorm": true,
    "admission_type": "общий конкурс"
  }
}
```
* **Возможные ошибки:**
```json
// 401 Unauthorized
{ "error": "Unauthorized", "message": "Токен авторизации отсутствует или недействителен" }
```

---

## 3. Функционал студента

### `GET /api/students/me/weeks`
* **Доступ:** `Student`
* **Описание:** Возвращает список доступных контрольных недель (`year` и `test_week_num`) в периоде обучения студента для заполнения выпадающего меню.
* **Ответ `200 OK`:**
```json
[
  { "year": 2026, "test_week_num": 1, "label": "2026 — 1-я контрольная неделя (6–12 окт)" },
  { "year": 2026, "test_week_num": 2, "label": "2026 — 2-я контрольная неделя (16–22 ноя)" }
]
```

### `GET /api/students/me/subjects`
* **Доступ:** `Student`
* **Описание:** Список всех предметов студента в текущем семестре (по `actual_group_id` и таблице `pairs`) с ФИО преподавателя и типом занятий.
* **Ответ `200 OK`:**
```json
[
  {
    "pair_id": 101,
    "subject_id": 8,
    "subject_name": "Математический анализ",
    "category": "Обязательный",
    "type": "Лекция / Семинар",
    "hours_per_week": 4,
    "teacher_name": "Петров Петр Петрович"
  }
]
```

### `GET /api/students/me/grades?year=2026&test_week_num=1`
* **Доступ:** `Student`
* **Описание:** Возвращает оценки студента по всем предметам группы за выбранную контрольную неделю (`grade: null`, если оценка еще не выставлена).
* **Ответ `200 OK`:**
```json
{
  "year": 2026,
  "test_week_num": 1,
  "group_name": "23201",
  "grades": [
    {
      "subject_id": 8,
      "subject_name": "Математический анализ",
      "category": "Обязательный",
      "teacher_name": "Петров Петр Петрович",
      "grade": 5
    },
    {
      "subject_id": 12,
      "subject_name": "Дискретная математика",
      "category": "Обязательный",
      "teacher_name": "Сидорова Анна Ивановна",
      "grade": null
    }
  ]
}
```
* **Возможные ошибки:**
```json
// 400 BadRequest
{
  "error": "BadRequest",
  "message": "Параметр test_week_num должен быть положительным целым числом"
}
```

### `GET /api/students/me/scholarships`
* **Доступ:** `Student`
* **Описание:** Расчет ожидаемого размера следующей стипендии и детализация по категориям выплат.
* **Ответ `200 OK`:**
```json
{
  "total_expected_amount": 6500.0,
  "items": [
    {
      "category": "Государственная академическая стипендия (ГАС)",
      "status": "assigned",
      "amount": 3500.0,
      "reason": "Все оценки за контрольную неделю >= 4"
    },
    {
      "category": "Государственная социальная стипендия (ГСС)",
      "status": "assigned",
      "amount": 3000.0,
      "reason": "Льготная категория поступления (admission_type)"
    }
  ]
}
```

---

## 4. Функционал преподавателя

### `GET /api/teachers/me/weeks`
* **Доступ:** `Teacher`
* **Описание:** Список контрольных недель с признаком `is_editable` (открыта ли неделя для выставления оценок сейчас).
* **Ответ `200 OK`:**
```json
[
  {
    "year": 2026,
    "test_week_num": 1,
    "dates": "6-12 октября",
    "is_editable": true
  },
  {
    "year": 2026,
    "test_week_num": 2,
    "dates": "16-22 ноября",
    "is_editable": false
  }
]
```

### `GET /api/teachers/me/pairs`
* **Доступ:** `Teacher`
* **Описание:** Список связок «группа — предмет» (`pairs`), закрепленных за преподавателем.
* **Ответ `200 OK`:**
```json
[
  {
    "pair_id": 101,
    "group_id": 5,
    "group_name": "23201",
    "faculty": "ФИТ",
    "subject_id": 8,
    "subject_name": "Математический анализ",
    "type": "Лекция / Семинар"
  }
]
```

### `GET /api/teachers/pairs/{pair_id}/grades?year=2026&test_week_num=1`
* **Доступ:** `Teacher`
* **Описание:** Получить список студентов группы и текущие оценки за выбранную контрольную неделю.
* **Ответ `200 OK`:**
```json
{
  "pair_id": 101,
  "group_name": "23201",
  "subject_name": "Математический анализ",
  "year": 2026,
  "test_week_num": 1,
  "students": [
    {
      "student_id": 12,
      "record_book_num": "23201",
      "full_name": "Иванов Иван Иванович",
      "grade": 5
    },
    {
      "student_id": 13,
      "record_book_num": "23202",
      "full_name": "Смирнова Анна Сергеевна",
      "grade": null
    }
  ]
}
```
* **Возможные ошибки:**
```json
// 403 Forbidden
{
  "error": "Forbidden",
  "message": "У вас нет доступа к ведомости данной группы и предмета"
}

// 404 NotFound
{
  "error": "NotFound",
  "message": "Учебная пара (pair_id) не найдена"
}
```

### `POST /api/teachers/pairs/{pair_id}/grades`
* **Доступ:** `Teacher`
* **Описание:** Массовое выставление или обновление оценок всей группе за контрольную неделю.
* **Тело запроса:**
```json
{
  "year": 2026,
  "test_week_num": 1,
  "grades": [
    { "student_id": 12, "grade": "5" },
    { "student_id": 13, "grade": "4" }
  ]
}
```
* **Ответ `200 OK`:**
```json
{
  "status": "success",
  "updated_count": 2
}
```
* **Возможные ошибки:**
```json
// 422 ValidationError
{
  "error": "ValidationError",
  "message": "Ошибка валидации выставленных оценок",
  "details": [
    {
      "field": "grades[1].grade",
      "issue": "Значение оценки должно быть от 2 до 5"
    }
  ]
}
```

### `PATCH /api/teachers/pairs/{pair_id}/grades/{student_id}`
* **Доступ:** `Teacher`
* **Описание:** Точечное обновление оценки одного студента (удобно для автосохранения ячейки при потере фокуса `onBlur`).
* **Тело запроса:**
```json
{
  "year": 2026,
  "test_week_num": 1,
  "grade": 5
}
```
* **Ответ `200 OK`:**
```json
{
  "student_id": 12,
  "subject_id": 8,
  "year": 2026,
  "test_week_num": 1,
  "grade": 5
}
```
* **Возможные ошибки:**
```json
// 404 NotFound
{
  "error": "NotFound",
  "message": "Студент не числится в группе по данной паре"
}
```

### `GET /api/teachers/pairs/{pair_id}/export?year=2026&test_week_num=1`
* **Доступ:** `Teacher`
* **Описание:** Скачивание ведомости по своей группе и предмету в формате Excel (`.xlsx`).
* **Ответ `200 OK`:**
```http
Content-Type: application/vnd.openxmlformats-officedocument.spreadsheetml.sheet
Content-Disposition: attachment; filename="vedomost_23201_week1.xlsx"
```

---

## 5. Функционал администрации НГУ

### `GET /api/admin/attestation-results?year=2026&test_week_num=1`
* **Доступ:** `Admin`
* **Описание:** Сводные результаты контрольной недели с фильтрами по `faculty`, `ed_start_year` (курс) и `group_id`.
* **Ответ `200 OK`:**
```json
{
  "year": 2026,
  "test_week_num": 1,
  "results": [
    {
      "faculty": "ФИТ",
      "ed_start_year": 2023,
      "group_name": "23201",
      "subject_name": "Математический анализ",
      "teacher_name": "Петров П. П.",
      "student_name": "Иванов Иван Иванович",
      "record_book_num": "23201",
      "grade": 5
    }
  ]
}
```

### `GET /api/admin/reports/export?year=2026&test_week_num=1&faculty=ФИТ`
* **Доступ:** `Admin`
* **Описание:** Выгрузка сводной ведомости в формате Excel (`.xlsx`) по факультету и курсу, направлению или конкретной группе.
* **Ответ `200 OK`:**
```http
Content-Type: application/vnd.openxmlformats-officedocument.spreadsheetml.sheet
Content-Disposition: attachment; filename="vedomost_FIT_2026_week1.xlsx"
```
* **Возможные ошибки:**
```json
// 404 NotFound
{
  "error": "NotFound",
  "message": "По выбранным фильтрам данные за контрольную неделю отсутствуют"
}
```
