BEGIN;

-- 0. Создаем группы
INSERT INTO "groups" ("name", "faculty")
SELECT name::text, 'FIT'
FROM generate_series(26240, 26253, 1) AS name;

-- 1. Вставляем 10 предметов 1 курса ФИТ
INSERT INTO "subjects" ("name", "category") VALUES
('Математический анализ', 'Математика'),
('Линейная алгебра и аналитическая геометрия', 'Математика'),
('Дискретная математика и математическая логика', 'Математика'),
('Императивное программирование', 'Информационные технологии'),
('Декларативное программирование', 'Информационные технологии'),
('Архитектура ЭВМ и ассемблер', 'Информационные технологии'),
('Цифровые платформы', 'Информационные технологии'),
('История России', 'Гуманитарные науки'),
('Иностранный язык', 'Гуманитарные науки'),
('Физическая культура и спорт', 'Физическая культура')
ON CONFLICT ("name") DO NOTHING;

-- 2. Генерируем 175 пользователей (150 студентов + 25 преподавателей)
DO $$
DECLARE
    v_last_names_m TEXT[] := ARRAY['Иванов', 'Смирнов', 'Кузнецов', 'Попов', 'Васильев', 'Петров', 'Соколов', 'Михайлов', 'Новиков', 'Фёдоров', 'Морозов', 'Волков', 'Алексеев', 'Лебедев', 'Семёнов', 'Егоров', 'Павлов', 'Козлов', 'Степанов', 'Николаев', 'Орлов', 'Андреев', 'Макаров', 'Никитин', 'Захаров'];
    v_first_names_m TEXT[] := ARRAY['Александр', 'Дмитрий', 'Максим', 'Сергей', 'Андрей', 'Алексей', 'Артём', 'Илья', 'Кирилл', 'Михаил', 'Никита', 'Матвей', 'Роман', 'Егор', 'Арсений', 'Иван', 'Денис', 'Евгений', 'Даниил', 'Тимофей'];
    v_middle_names_m TEXT[] := ARRAY['Александрович', 'Дмитриевич', 'Максимович', 'Сергеевич', 'Андреевич', 'Алексеевич', 'Артёмович', 'Ильич', 'Кириллович', 'Михайлович', 'Никитич', 'Романович', 'Егорович', 'Иванович', 'Денисович', 'Евгеньевич', 'Даниилович', 'Тимофеевич', 'Олегович', 'Павлович'];

    v_last_names_f TEXT[] := ARRAY['Иванова', 'Смирнова', 'Кузнецова', 'Попова', 'Васильева', 'Петрова', 'Соколова', 'Михайлова', 'Новикова', 'Фёдорова', 'Морозова', 'Волкова', 'Алексеева', 'Лебедева', 'Семёнова', 'Егорова', 'Павлова', 'Козлова', 'Степанова', 'Николаева'];
    v_first_names_f TEXT[] := ARRAY['Анастасия', 'Мария', 'Дарья', 'Анна', 'Елизавета', 'Полина', 'Виктория', 'Екатерина', 'Софья', 'Александра', 'Ксения', 'Арина', 'Вероника', 'Алиса', 'Валерия', 'Маргарита', 'Юлия', 'Ульяна', 'Варвара', 'Татьяна'];
    v_middle_names_f TEXT[] := ARRAY['Александровна', 'Дмитриевна', 'Максимовна', 'Сергеевна', 'Андреевна', 'Алексеевна', 'Артёмовна', 'Ильинична', 'Кирилловна', 'Михайловна', 'Романовна', 'Егоровна', 'Ивановна', 'Денисовна', 'Евгеньевна', 'Данииловна', 'Олеговна', 'Павловна', 'Николаевна', 'Владимировна'];

    -- Расширенный пул специальностей для равномерного покрытия всех 10 предметов (включая лекторов)
    v_specialities TEXT[] := ARRAY[
        'Математический анализ, дифференциальные уравнения',
        'Алгебра, математическая логика',
        'Дискретная математика, теория графов',
        'Системное программирование, архитектура ЭВМ',
        'Языки программирования, компиляторы',
        'Операционные системы, параллельные вычисления',
        'Отечественная история',
        'Английский язык для IT-специалистов',
        'Физическое воспитание и спорт'
    ];

    v_group_ids INT[];
    v_user_id INT;
    v_is_female BOOLEAN;
    v_first_name TEXT;
    v_last_name TEXT;
    v_middle_name TEXT;
    v_fio TEXT;
    v_base_login TEXT;
    v_domain TEXT;
    v_login TEXT;
    v_suffix INT;
    v_birthdate DATE;
    v_passport_hash TEXT;
    v_group_id INT;
    v_admission TEXT;
    v_rand FLOAT;
    v_role TEXT;
    v_work_start SMALLINT;
    v_spec TEXT;
    i INT;
BEGIN
    SELECT array_agg(id ORDER BY name)
    INTO v_group_ids
    FROM "groups"
    WHERE "name" BETWEEN '26240' AND '26253';

    IF v_group_ids IS NULL OR array_length(v_group_ids, 1) = 0 THEN
        RAISE EXCEPTION 'Группы 26240–26253 не найдены в таблице groups';
    END IF;

    -- 2.1. Создаём 150 студентов
    FOR i IN 1..150 LOOP
        v_is_female := (random() < 0.35);
        IF v_is_female THEN
            v_last_name := v_last_names_f[1 + floor(random() * array_length(v_last_names_f, 1))::int];
            v_first_name := v_first_names_f[1 + floor(random() * array_length(v_first_names_f, 1))::int];
            v_middle_name := v_middle_names_f[1 + floor(random() * array_length(v_middle_names_f, 1))::int];
        ELSE
            v_last_name := v_last_names_m[1 + floor(random() * array_length(v_last_names_m, 1))::int];
            v_first_name := v_first_names_m[1 + floor(random() * array_length(v_first_names_m, 1))::int];
            v_middle_name := v_middle_names_m[1 + floor(random() * array_length(v_middle_names_m, 1))::int];
        END IF;

        v_fio := v_last_name || ' ' || v_first_name || ' ' || v_middle_name;

        v_base_login := lower(left(v_first_name, 1) || '.' || v_last_name);
        v_base_login := replace(v_base_login, 'ё', 'e');
        v_base_login := replace(v_base_login, 'ж', 'zh');
        v_base_login := replace(v_base_login, 'х', 'kh');
        v_base_login := replace(v_base_login, 'ц', 'ts');
        v_base_login := replace(v_base_login, 'ч', 'ch');
        v_base_login := replace(v_base_login, 'ш', 'sh');
        v_base_login := replace(v_base_login, 'щ', 'shch');
        v_base_login := replace(v_base_login, 'ю', 'yu');
        v_base_login := replace(v_base_login, 'я', 'ya');
        v_base_login := replace(v_base_login, 'ъ', '');
        v_base_login := replace(v_base_login, 'ь', '');
        v_base_login := translate(v_base_login, 'абвгдезийклмнопрстуфыэ', 'abvgdeziyklmnoprstufye');

        v_domain := '@g.nsu.ru';
        v_login := v_base_login || v_domain;
        v_suffix := 2;
        WHILE EXISTS (SELECT 1 FROM "users" WHERE "login" = v_login) LOOP
            v_login := v_base_login || v_suffix::text || v_domain;
            v_suffix := v_suffix + 1;
        END LOOP;

        v_birthdate := DATE '2007-06-01' + (floor(random() * 480))::int;
        v_passport_hash := md5(random()::text || clock_timestamp()::text || i::text);

        INSERT INTO "users" ("name", "birthdate", "passport_data", "login", "password_hash")
        VALUES (v_fio, v_birthdate, v_passport_hash, v_login, NULL)
        RETURNING "id" INTO v_user_id;

        v_group_id := v_group_ids[1 + ((i - 1) % array_length(v_group_ids, 1))];

        v_rand := random();
        IF v_rand < 0.85 THEN
            v_admission := NULL;
        ELSIF v_rand < 0.90 THEN
            v_admission := 'БВИ';
        ELSIF v_rand < 0.94 THEN
            v_admission := 'целевая квота';
        ELSIF v_rand < 0.97 THEN
            v_admission := 'особая квота';
        ELSE
            v_admission := 'отдельная квота';
        END IF;

        INSERT INTO "students" (
            "student_id", "ed_start_year", "ed_end_year", "actual_group_id",
            "dorm", "ege_scores", "admission_type", "record_book_num"
        ) VALUES (
            v_user_id, 2026, NULL, v_group_id,
            (random() < 0.65), 210 + floor(random() * 91)::smallint, v_admission, 262000 + i
        );
    END LOOP;

    -- 2.2. Создаём 25 преподавателей (гарантируем наличие лекторов по каждой специальности)
    FOR i IN 1..25 LOOP
        v_is_female := (random() < 0.30);
        IF v_is_female THEN
            v_last_name := v_last_names_f[1 + floor(random() * array_length(v_last_names_f, 1))::int];
            v_first_name := v_first_names_f[1 + floor(random() * array_length(v_first_names_f, 1))::int];
            v_middle_name := v_middle_names_f[1 + floor(random() * array_length(v_middle_names_f, 1))::int];
        ELSE
            v_last_name := v_last_names_m[1 + floor(random() * array_length(v_last_names_m, 1))::int];
            v_first_name := v_first_names_m[1 + floor(random() * array_length(v_first_names_m, 1))::int];
            v_middle_name := v_middle_names_m[1 + floor(random() * array_length(v_middle_names_m, 1))::int];
        END IF;

        v_fio := v_last_name || ' ' || v_first_name || ' ' || v_middle_name;

        v_base_login := lower(left(v_first_name, 1) || '.' || v_last_name);
        v_base_login := replace(v_base_login, 'ё', 'e');
        v_base_login := replace(v_base_login, 'ж', 'zh');
        v_base_login := replace(v_base_login, 'х', 'kh');
        v_base_login := replace(v_base_login, 'ц', 'ts');
        v_base_login := replace(v_base_login, 'ч', 'ch');
        v_base_login := replace(v_base_login, 'ш', 'sh');
        v_base_login := replace(v_base_login, 'щ', 'shch');
        v_base_login := replace(v_base_login, 'ю', 'yu');
        v_base_login := replace(v_base_login, 'я', 'ya');
        v_base_login := replace(v_base_login, 'ъ', '');
        v_base_login := replace(v_base_login, 'ь', '');
        v_base_login := translate(v_base_login, 'абвгдезийклмнопрстуфыэ', 'abvgdeziyklmnoprstufye');

        v_domain := '@nsu.ru';
        v_login := v_base_login || v_domain;
        v_suffix := 2;
        WHILE EXISTS (SELECT 1 FROM "users" WHERE "login" = v_login) LOOP
            v_login := v_base_login || v_suffix::text || v_domain;
            v_suffix := v_suffix + 1;
        END LOOP;

        v_birthdate := DATE '1958-01-01' + (floor(random() * 16000))::int;
        v_passport_hash := md5('teacher_' || random()::text || i::text);

        INSERT INTO "users" ("name", "birthdate", "passport_data", "login", "password_hash")
        VALUES (v_fio, v_birthdate, v_passport_hash, v_login, NULL)
        RETURNING "id" INTO v_user_id;

        v_spec := v_specialities[1 + ((i - 1) % array_length(v_specialities, 1))];
        v_rand := random();

        -- Первые 9 преподавателей (по одному на каждую специальность) гарантированно могут вести лекции
        IF i = 1 THEN
            v_role := 'декан';
            v_work_start := 1995 + floor(random() * 10)::smallint;
        ELSIF i = 2 THEN
            v_role := 'заместитель декана';
            v_work_start := 2005 + floor(random() * 10)::smallint;
        ELSIF i <= 4 THEN
            v_role := 'заведующий кафедрой';
            v_work_start := 1998 + floor(random() * 12)::smallint;
        ELSIF i <= 9 THEN
            v_role := 'доцент';
            v_work_start := 2002 + floor(random() * 15)::smallint;
        ELSIF v_rand < 0.30 THEN
            v_role := 'ассистент';
            v_work_start := 2022 + floor(random() * 5)::smallint;
        ELSIF v_rand < 0.65 THEN
            v_role := 'преподаватель';
            v_work_start := 2016 + floor(random() * 10)::smallint;
        ELSIF v_rand < 0.85 THEN
            v_role := 'старший преподаватель';
            v_work_start := 2010 + floor(random() * 12)::smallint;
        ELSE
            v_role := 'доцент';
            v_work_start := 2002 + floor(random() * 15)::smallint;
        END IF;

        INSERT INTO "teachers" (
            "teacher_id", "work_start_year", "work_end_year", "speciality", "role"
        ) VALUES (
            v_user_id, v_work_start, NULL, v_spec, v_role
        );
    END LOOP;
END $$;

-- 3. Генерируем расписание (pairs) строго с учетом профильной специальности преподавателя
INSERT INTO "pairs" ("group_id", "teacher_id", "type", "subject_id", "hours_per_week", "actual_from", "actual_to")
SELECT
    g.id AS group_id,
    (
        SELECT t.teacher_id
        FROM "teachers" t
        WHERE (
            (p.pair_type = 'лекция' AND t.role IN ('доцент', 'профессор', 'заведующий кафедрой', 'декан', 'заместитель декана'))
            OR
            (p.pair_type = 'семинар' AND t.role IN ('ассистент', 'преподаватель', 'старший преподаватель', 'доцент'))
        )
        AND (
            (s.name = 'Математический анализ' AND t.speciality IN ('Математический анализ, дифференциальные уравнения', 'Алгебра, математическая логика'))
            OR (s.name = 'Линейная алгебра и аналитическая геометрия' AND t.speciality IN ('Алгебра, математическая логика', 'Математический анализ, дифференциальные уравнения'))
            OR (s.name = 'Дискретная математика и математическая логика' AND t.speciality IN ('Дискретная математика, теория графов', 'Алгебра, математическая логика'))
            OR (s.name = 'Императивное программирование' AND t.speciality IN ('Языки программирования, компиляторы', 'Системное программирование, архитектура ЭВМ'))
            OR (s.name = 'Декларативное программирование' AND t.speciality IN ('Языки программирования, компиляторы', 'Дискретная математика, теория графов'))
            OR (s.name = 'Архитектура ЭВМ и ассемблер' AND t.speciality IN ('Системное программирование, архитектура ЭВМ', 'Операционные системы, параллельные вычисления'))
            OR (s.name = 'Цифровые платформы' AND t.speciality IN ('Операционные системы, параллельные вычисления', 'Системное программирование, архитектура ЭВМ'))
            OR (s.name = 'История России' AND t.speciality = 'Отечественная история')
            OR (s.name = 'Иностранный язык' AND t.speciality = 'Английский язык для IT-специалистов')
            OR (s.name = 'Физическая культура и спорт' AND t.speciality = 'Физическое воспитание и спорт')
        )
        ORDER BY md5(g.id::text || s.id::text || p.pair_type || t.teacher_id::text)
        LIMIT 1
    ) AS teacher_id,
    p.pair_type AS type,
    s.id AS subject_id,
    (CASE WHEN random() < 0.6 THEN 2 ELSE 4 END)::smallint AS hours_per_week,
    DATE '2026-09-01' AS actual_from,
    NULL AS actual_to
FROM "groups" g
CROSS JOIN "subjects" s
CROSS JOIN (VALUES ('лекция'), ('семинар')) AS p(pair_type)
WHERE g.name BETWEEN '26240' AND '26253'
  AND NOT (s.name IN ('Физическая культура и спорт', 'Иностранный язык', 'История России') AND p.pair_type = 'лекция');

-- 4. Генерируем оценки (grades) по новой схеме (через pair_id)
-- Берем по одной паре на каждый предмет группы (приоритет у семинара, так как контрольные недели обычно выставляют семинаристы)
INSERT INTO "grades" ("student_id", "test_week_num", "year", "pair_id", "grade")
SELECT
    st.student_id,
    w.week_num AS test_week_num,
    2026::smallint AS year,
    gp.pair_id,
    CASE
        WHEN gp.category IN ('Гуманитарные науки', 'Физическая культура') THEN
            CASE WHEN r.rnd < 0.92 THEN 'ЗАЧЕТ' ELSE 'НЕЗАЧЕТ' END
        ELSE
            CASE
                WHEN r.rnd < 0.08 THEN '2'
                WHEN r.rnd < 0.30 THEN '3'
                WHEN r.rnd < 0.72 THEN '4'
                ELSE '5'
            END
    END AS grade
FROM "students" st
JOIN "groups" g ON g.id = st.actual_group_id
JOIN (
    SELECT DISTINCT ON (p.group_id, p.subject_id)
        p.id AS pair_id,
        p.group_id,
        s.category
    FROM "pairs" p
    JOIN "subjects" s ON s.id = p.subject_id
    ORDER BY p.group_id, p.subject_id, (p.type = 'семинар') DESC, p.id
) gp ON gp.group_id = st.actual_group_id
CROSS JOIN (VALUES (1), (2)) AS w(week_num)
CROSS JOIN LATERAL (SELECT random() AS rnd) AS r
WHERE g.name BETWEEN '26240' AND '26253'
  AND st.ed_start_year = 2026
ON CONFLICT ("student_id", "year", "test_week_num", "pair_id") DO NOTHING;


UPDATE users SET name = 'Долгов Кирилл Юрьевич', login = 'k.dolgov1@g.nsu.ru' WHERE id = 1;
UPDATE users SET name = 'Грецких Игорь Романович', login = 'i.gretskikh@g.nsu.ru' WHERE id = 155;

COMMIT;