CREATE SCHEMA IF NOT EXISTS attendance;

CREATE TABLE IF NOT EXISTS public.projects (
    project_id SERIAL PRIMARY KEY,
    project_name VARCHAR(100) NOT NULL,
    domain VARCHAR(100) NOT NULL,
    schema_name VARCHAR(100) NOT NULL,
    primary_table VARCHAR(100) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (domain)
);

INSERT INTO public.projects (project_name, domain, schema_name, primary_table)
VALUES ('Attendance Analytics', 'attendance', 'attendance', 'student_attendance')
ON CONFLICT (domain) DO UPDATE SET
    project_name = EXCLUDED.project_name,
    schema_name = EXCLUDED.schema_name,
    primary_table = EXCLUDED.primary_table;

CREATE TABLE IF NOT EXISTS attendance.student_attendance (
    id SERIAL PRIMARY KEY,
    date DATE NOT NULL,
    day VARCHAR(20),
    timing VARCHAR(20),
    program VARCHAR(50),
    grade VARCHAR(20),
    student_count INT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
