-- 便民服务系统数据库建表脚本（由 tools/export_schema.py 从 ORM 模型生成）
-- 适用：SQLite 3 / MySQL 8.0（需按方言微调自增与布尔类型）

-- 表：notices
CREATE TABLE notices (
	id INTEGER NOT NULL, 
	title VARCHAR(100) NOT NULL, 
	content TEXT NOT NULL, 
	is_published BOOLEAN NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_notices_title_len CHECK (length(title) BETWEEN 1 AND 100)
);
CREATE INDEX ix_notices_title ON notices (title);

-- 表：services
CREATE TABLE services (
	id INTEGER NOT NULL, 
	name VARCHAR(50) NOT NULL, 
	category VARCHAR(20) NOT NULL, 
	description TEXT NOT NULL, 
	capacity_per_slot INTEGER NOT NULL, 
	duration_minutes INTEGER NOT NULL, 
	is_active BOOLEAN NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_services_capacity_positive CHECK (capacity_per_slot > 0), 
	CONSTRAINT ck_services_duration_positive CHECK (duration_minutes > 0)
);
CREATE INDEX ix_services_category ON services (category);
CREATE UNIQUE INDEX ix_services_name ON services (name);

-- 表：users
CREATE TABLE users (
	id INTEGER NOT NULL, 
	username VARCHAR(20) NOT NULL, 
	email VARCHAR(120) NOT NULL, 
	phone VARCHAR(11) NOT NULL, 
	password_hash VARCHAR(255) NOT NULL, 
	is_active BOOLEAN NOT NULL, 
	is_admin BOOLEAN NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_users_username_len CHECK (length(username) BETWEEN 3 AND 20), 
	CONSTRAINT ck_users_phone_len CHECK (length(phone) = 11)
);
CREATE UNIQUE INDEX ix_users_email ON users (email);
CREATE UNIQUE INDEX ix_users_username ON users (username);

-- 表：appointments
CREATE TABLE appointments (
	id INTEGER NOT NULL, 
	user_id INTEGER NOT NULL, 
	service_id INTEGER NOT NULL, 
	slot_start DATETIME NOT NULL, 
	status VARCHAR(12) NOT NULL, 
	remark VARCHAR(200) NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_appointments_status CHECK (status IN ('pending', 'confirmed', 'cancelled', 'completed')), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE, 
	FOREIGN KEY(service_id) REFERENCES services (id)
);
CREATE INDEX ix_appointments_service_id ON appointments (service_id);
CREATE INDEX ix_appointments_slot ON appointments (service_id, slot_start, status);
CREATE INDEX ix_appointments_user_id ON appointments (user_id);

-- 表：reviews
CREATE TABLE reviews (
	id INTEGER NOT NULL, 
	appointment_id INTEGER NOT NULL, 
	rating INTEGER NOT NULL, 
	content VARCHAR(200) NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_reviews_rating CHECK (rating BETWEEN 1 AND 5), 
	CONSTRAINT ck_reviews_content_len CHECK (length(content) <= 200), 
	FOREIGN KEY(appointment_id) REFERENCES appointments (id) ON DELETE CASCADE
);
CREATE UNIQUE INDEX ix_reviews_appointment_id ON reviews (appointment_id);
