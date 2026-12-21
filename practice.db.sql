PRAGMA foreign_keys = OFF;

BEGIN TRANSACTION;

DROP TABLE IF EXISTS assignments;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS users;
DROP TABLE IF EXISTS organisations;
DROP TABLE IF EXISTS statuses_assignment;
DROP TABLE IF EXISTS statuses_order;
DROP TABLE IF EXISTS groups;
DROP TABLE IF EXISTS practice_types;
DROP TABLE IF EXISTS roles;

CREATE TABLE roles (
    id_role INTEGER PRIMARY KEY AUTOINCREMENT,
    name_role TEXT NOT NULL UNIQUE
);

CREATE TABLE practice_types (
    id_type INTEGER PRIMARY KEY AUTOINCREMENT,
    name_type TEXT NOT NULL UNIQUE
);

CREATE TABLE groups (
    id_group INTEGER PRIMARY KEY AUTOINCREMENT,
    name_group TEXT NOT NULL UNIQUE
);

CREATE TABLE statuses_order (
    id_status INTEGER PRIMARY KEY AUTOINCREMENT,
    name_status TEXT NOT NULL UNIQUE
);

CREATE TABLE statuses_assignment (
    id_status INTEGER PRIMARY KEY AUTOINCREMENT,
    name_status TEXT NOT NULL UNIQUE
);

CREATE TABLE organisations (
    id_org INTEGER PRIMARY KEY AUTOINCREMENT,
    name_org TEXT NOT NULL UNIQUE
);

CREATE TABLE users (
    id_user INTEGER PRIMARY KEY AUTOINCREMENT,
    role_id INTEGER NOT NULL REFERENCES roles(id_role),
    fio TEXT NOT NULL,
    login TEXT NOT NULL UNIQUE,
    pass TEXT NOT NULL
);

CREATE TABLE orders (
    id_order INTEGER PRIMARY KEY AUTOINCREMENT,
    order_number TEXT NOT NULL UNIQUE,
    order_date TEXT NOT NULL,
    type_id INTEGER NOT NULL REFERENCES practice_types(id_type),
    group_id INTEGER NOT NULL REFERENCES groups(id_group),
    date_start TEXT NOT NULL,
    date_end TEXT NOT NULL,
    report_date TEXT NOT NULL,
    teacher_id INTEGER NOT NULL REFERENCES users(id_user),
    status_id INTEGER NOT NULL REFERENCES statuses_order(id_status)
);

CREATE TABLE assignments (
    id_assign INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL REFERENCES orders(id_order) ON DELETE RESTRICT,
    student_id INTEGER NOT NULL REFERENCES users(id_user),
    organization_id INTEGER NOT NULL REFERENCES organisations(id_org),
    position TEXT NOT NULL,
    supervisor_id INTEGER NOT NULL REFERENCES users(id_user),
    status_id INTEGER NOT NULL REFERENCES statuses_assignment(id_status),
    date_assigned TEXT NOT NULL
);

INSERT INTO roles (id_role, name_role) VALUES
(1,'Администратор'),
(2,'Куратор'),
(3,'Преподаватель'),
(4,'Авторизованный студент'),
(5,'Гость');

INSERT INTO practice_types (id_type, name_type) VALUES
(1,'Учебная'),
(2,'Производственная'),
(3,'Преддипломная');

INSERT INTO groups (id_group, name_group) VALUES
(1,'ИСП-31'),
(2,'ИСП-32'),
(3,'ИСП-41'),
(4,'ПСО-31'),
(5,'ЭБУ-31');

INSERT INTO statuses_order (id_status, name_status) VALUES
(1,'Активный'),
(2,'Отменён'),
(3,'Завершён');

INSERT INTO statuses_assignment (id_status, name_status) VALUES
(1,'Требуется назначение'),
(2,'Назначен'),
(3,'Проходит'),
(4,'Завершил'),
(5,'Отчислен');

INSERT INTO organisations (id_org, name_org) VALUES
(1,'ООО Ромашка'),
(2,'ПАО Сбербанк'),
(3,'АО Тандер'),
(4,'ООО Яндекс'),
(5,'ООО Вконтакте'),
(6,'ИП Иванов И.И.');

INSERT INTO users (id_user, role_id, fio, login, pass) VALUES
(1,1,'Админов Админ Админович','admin1@edu.ru','pass123'),
(2,1,'Главный Админ Петрович','admin2@edu.ru','pass123'),
(3,3,'Преподов Петр Петрович','teacher1@edu.ru','pass123'),
(4,3,'Учитель Анна Ивановна','teacher2@edu.ru','pass123'),
(5,3,'Знаток Сидор Сидорович','teacher3@edu.ru','pass123'),
(6,2,'Кураторов Семен Семенович','curator1@edu.ru','pass123'),
(7,2,'Заботина Мария Сергеевна','curator2@edu.ru','pass123'),
(8,4,'Студентов Иван Иванович','stud1@edu.ru','pass123'),
(9,4,'Петров Алексей Спиридонович','stud2@edu.ru','pass123'),
(10,4,'Сидорова Елена Владимировна','stud3@edu.ru','pass123'),
(11,4,'Котиков Василий Мурзикович','stud4@edu.ru','pass123'),
(12,4,'Собачкина Анна Гавриловна','stud5@edu.ru','pass123'),
(13,4,'Мышкина Дарья Пиковна','stud6@edu.ru','pass123');

INSERT INTO orders (id_order, order_number, order_date, type_id, group_id, date_start, date_end, report_date, teacher_id, status_id) VALUES
(1,'238/25-У','2025-05-01',1,1,'2025-06-01','2025-06-14','2025-06-20',3,3),
(2,'240/25-П','2025-05-10',2,2,'2025-06-15','2025-06-30','2025-07-05',4,1),
(3,'245/25-ПД','2025-05-15',3,3,'2025-09-01','2025-09-30','2025-10-05',5,1),
(4,'250/25-У','2025-05-20',1,4,'2025-06-10','2025-06-24','2025-06-30',3,2),
(5,'255/25-П','2025-05-25',2,5,'2025-07-01','2025-07-20','2025-07-25',4,1);

INSERT INTO assignments (id_assign, order_id, student_id, organization_id, position, supervisor_id, status_id, date_assigned) VALUES
(1,1,8,1,'Стажер-программист',3,4,'2025-05-15'),
(2,1,9,2,'Младший разработчик',3,4,'2025-05-15'),
(3,2,10,3,'Помощник сисадмина',4,3,'2025-05-11'),
(4,2,11,4,'Frontend-стажер',4,3,'2025-05-11'),
(5,3,12,5,'Backend-разработчик',5,2,'2025-05-16'),
(6,5,13,6,'Аналитик данных',4,1,'2025-05-26'),
(7,2,8,2,'Тестировщик',4,5,'2025-05-11');

COMMIT;

PRAGMA foreign_keys = ON;