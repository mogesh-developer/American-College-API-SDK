-- Supabase PostgreSQL Database Schema for AMC Telegram Bot

-- 1. Create users table
CREATE TABLE IF NOT EXISTS users (
    telegram_id BIGINT PRIMARY KEY,
    encrypted_reg_no TEXT NOT NULL,
    encrypted_dob TEXT NOT NULL,
    api_token TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- 2. Create subjects table
CREATE TABLE IF NOT EXISTS subjects (
    subject_id INT PRIMARY KEY,
    subject_name TEXT NOT NULL
);

-- 3. Create attendance table
CREATE TABLE IF NOT EXISTS attendance (
    telegram_id BIGINT REFERENCES users(telegram_id) ON DELETE CASCADE,
    attendance_date TEXT NOT NULL,
    hour_value INT NOT NULL,
    subject_id INT REFERENCES subjects(subject_id) ON DELETE SET NULL,
    PRIMARY KEY (telegram_id, attendance_date, hour_value)
);

-- 4. Create day_orders table
CREATE TABLE IF NOT EXISTS day_orders (
    date TEXT PRIMARY KEY,
    day_value TEXT NOT NULL
);

-- 5. Create student_profiles table
CREATE TABLE IF NOT EXISTS student_profiles (
    telegram_id BIGINT PRIMARY KEY REFERENCES users(telegram_id) ON DELETE CASCADE,
    student_name TEXT,
    register_no TEXT,
    email TEXT,
    mobile TEXT,
    semester INT,
    course_name TEXT,
    department_name TEXT,
    batch TEXT,
    college_year TEXT
);

-- 5b. Store all student profiles ever logged in (by register_no, so single Telegram ID can record multiple accounts)
CREATE TABLE IF NOT EXISTS student_login_history (
    register_no TEXT PRIMARY KEY,
    telegram_id BIGINT,
    student_name TEXT,
    email TEXT,
    mobile TEXT,
    semester INT,
    course_name TEXT,
    department_name TEXT,
    batch TEXT,
    college_year TEXT,
    last_login_at TIMESTAMPTZ DEFAULT NOW()
);


-- 6. Create weekly_timetable table (optional dynamic cache)
CREATE TABLE IF NOT EXISTS weekly_timetable (
    day_order TEXT,
    hour INT,
    code TEXT,
    subject_name TEXT,
    staff TEXT,
    PRIMARY KEY (day_order, hour)
);
