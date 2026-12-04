BEGIN;

CREATE TABLE "grades"(
    "id" BIGINT GENERATED ALWAYS AS IDENTITY NOT NULL,
    "student_id" INTEGER NOT NULL,
    "test_week_num" INTEGER NOT NULL,
    "year" SMALLINT NOT NULL,
    "group_id" INTEGER NOT NULL,
    "subject_id" INTEGER NOT NULL,
    "grade" VARCHAR(255) CHECK
        ("grade" IN('2', '3', '4', '5', 'ЗАЧЕТ', 'НЕЗАЧЕТ')) NOT NULL
);
ALTER TABLE
    "grades" ADD CONSTRAINT "grades_unique_key" UNIQUE(
        "student_id",
        "year",
        "test_week_num",
        "subject_id"
    );
ALTER TABLE
    "grades" ADD PRIMARY KEY("id");
CREATE INDEX "grades_group_id_index" ON
    "grades"("group_id");


CREATE TABLE "students"(
    "student_id" INTEGER NOT NULL,
    "ed_start_year" SMALLINT NOT NULL,
    "ed_end_year" SMALLINT NULL,
    "actual_group_id" INTEGER NOT NULL,
    "dorm" BOOLEAN NOT NULL,
    "ege_scores" SMALLINT NOT NULL,
    "admission_type" VARCHAR(255) CHECK
        ("admission_type" IN('особая квота', 'отдельная квота', 'целевая квота', 'БВИ')),
    "record_book_num" INTEGER NOT NULL
);
ALTER TABLE "students" ADD CONSTRAINT "students_check" CHECK ("ed_end_year" >= "ed_start_year");
ALTER TABLE
    "students" ADD PRIMARY KEY("student_id");
CREATE INDEX "students_actual_group_id_index" ON
    "students"("actual_group_id");


CREATE TABLE "teachers"(
    "teacher_id" INTEGER NOT NULL,
    "work_start_year" SMALLINT NOT NULL,
    "work_end_year" SMALLINT NULL,
    "speciality" VARCHAR(255) NOT NULL,
    "role" VARCHAR(255) CHECK
        ("role" IN('ассистент', 'преподаватель', 'старший преподаватель', 'доцент', 'профессор', 'заведующий кафедрой', 'заместитель декана', 'декан', 'проректор', 'ректор', 'сотрудник деканата')) NOT NULL
);
ALTER TABLE "teachers" ADD CONSTRAINT "teachers_check" CHECK ("work_end_year" >= "work_start_year");
ALTER TABLE
    "teachers" ADD PRIMARY KEY("teacher_id");


CREATE TABLE "groups"(
    "id" INT GENERATED ALWAYS AS IDENTITY NOT NULL,
    "name" VARCHAR(255) NOT NULL,
    "faculty" VARCHAR(255) NOT NULL
);
ALTER TABLE
    "groups" ADD PRIMARY KEY("id");


CREATE TABLE "subjects"(
    "id" INT GENERATED ALWAYS AS IDENTITY NOT NULL,
    "name" VARCHAR(255) NOT NULL,
    "category" VARCHAR(255) NOT NULL
);
ALTER TABLE
    "subjects" ADD PRIMARY KEY("id");
ALTER TABLE
    "subjects" ADD CONSTRAINT "subjects_name_unique" UNIQUE("name");


CREATE TABLE "pairs"(
    "id" INT GENERATED ALWAYS AS IDENTITY NOT NULL,
    "group_id" INTEGER NOT NULL,
    "teacher_id" INTEGER NOT NULL,
    "type" VARCHAR(255) CHECK
        ("type" IN('семинар', 'лекция')) NOT NULL,
        "subject_id" INTEGER NOT NULL,
        "hours_per_week" SMALLINT NOT NULL,
        "actual_from" DATE NOT NULL,
        "actual_to" DATE NULL
);
ALTER TABLE "pairs" ADD CONSTRAINT "pairs_check" CHECK ("actual_to" >= "actual_from");
ALTER TABLE
    "pairs" ADD PRIMARY KEY("id");
CREATE INDEX "pairs_group_id_index" ON
    "pairs"("group_id");
CREATE INDEX "pairs_teacher_id_index" ON
    "pairs"("teacher_id");


CREATE TABLE "users"(
    "id" INT GENERATED ALWAYS AS IDENTITY NOT NULL,
    "name" VARCHAR(255) NOT NULL,
    "birthdate" DATE NOT NULL,
    "passport_data" VARCHAR(255) NOT NULL,
    "login" VARCHAR(255) NOT NULL,
    "password_hash" VARCHAR(255)
);
ALTER TABLE
    "users" ADD PRIMARY KEY("id");
ALTER TABLE
    "users" ADD CONSTRAINT "users_login_unique" UNIQUE("login");


ALTER TABLE
    "grades" ADD CONSTRAINT "grades_student_id_foreign" FOREIGN KEY("student_id") REFERENCES "students"("student_id");
ALTER TABLE
    "teachers" ADD CONSTRAINT "teachers_teacher_id_foreign" FOREIGN KEY("teacher_id") REFERENCES "users"("id");
ALTER TABLE
    "students" ADD CONSTRAINT "students_student_id_foreign" FOREIGN KEY("student_id") REFERENCES "users"("id");
ALTER TABLE
    "grades" ADD CONSTRAINT "grades_group_id_foreign" FOREIGN KEY("group_id") REFERENCES "groups"("id");
ALTER TABLE
    "pairs" ADD CONSTRAINT "pairs_group_id_foreign" FOREIGN KEY("group_id") REFERENCES "groups"("id");
ALTER TABLE
    "grades" ADD CONSTRAINT "grades_subject_id_foreign" FOREIGN KEY("subject_id") REFERENCES "subjects"("id");
ALTER TABLE
    "students" ADD CONSTRAINT "students_actual_group_id_foreign" FOREIGN KEY("actual_group_id") REFERENCES "groups"("id");
ALTER TABLE
    "pairs" ADD CONSTRAINT "pairs_subject_id_foreign" FOREIGN KEY("subject_id") REFERENCES "subjects"("id");
ALTER TABLE
    "pairs" ADD CONSTRAINT "pairs_teacher_id_foreign" FOREIGN KEY("teacher_id") REFERENCES "teachers"("teacher_id");

COMMIT;