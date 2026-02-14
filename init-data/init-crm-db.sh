#!/bin/bash

set -e

echo "Waiting for PostgreSQL to start..."
sleep 5

psql -U crm_user -d crm << EOF
-- Создание таблиц
CREATE TABLE IF NOT EXISTS clients (
    user_id VARCHAR(50) PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    phone VARCHAR(20),
    birth_date DATE,
    registration_date DATE NOT NULL,
    country VARCHAR(50),
    city VARCHAR(50)
);

CREATE TABLE IF NOT EXISTS prostheses (
    prosthesis_id VARCHAR(50) PRIMARY KEY,
    user_id VARCHAR(50) NOT NULL REFERENCES clients(user_id),
    model VARCHAR(50) NOT NULL,
    serial_number VARCHAR(50) UNIQUE NOT NULL,
    manufacture_date DATE NOT NULL,
    activation_date DATE,
    warranty_end_date DATE,
    firmware_version VARCHAR(20)
);

TRUNCATE TABLE prostheses CASCADE;
TRUNCATE TABLE clients CASCADE;

INSERT INTO clients (user_id, full_name, email, phone, birth_date, registration_date, country, city) VALUES
('user1', 'Иванов Иван Иванович', 'user1@example.com', '+7 (999) 123-45-67', '1985-03-15', '2024-01-10', 'Россия', 'Москва'),
('user2', 'Петров Петр Петрович', 'user2@example.com', '+7 (999) 234-56-78', '1990-07-22', '2024-02-15', 'Россия', 'Санкт-Петербург');

INSERT INTO prostheses (prosthesis_id, user_id, model, serial_number, manufacture_date, activation_date, warranty_end_date, firmware_version) VALUES
('pros_001', 'user1', 'BionicPRO-X2', 'SN12345-2024-001', '2024-01-05', '2024-01-15', '2027-01-15', '2.3.1'),
('pros_002', 'user1', 'BionicPRO-X1', 'SN12345-2024-002', '2023-11-10', '2023-11-20', '2026-11-20', '1.5.0'),
('pros_003', 'user2', 'BionicPRO-X3', 'SN12345-2024-003', '2024-02-01', '2024-02-10', '2027-02-10', '3.0.2'),
('pros_004', 'user2', 'BionicPRO-X2', 'SN12345-2024-004', '2024-01-12', '2024-01-20', '2027-01-20', '2.3.1');

CREATE INDEX IF NOT EXISTS idx_prostheses_user_id ON prostheses(user_id);

SELECT '=== CRM DATA ===' as info;
SELECT COUNT(*) as clients_count FROM clients;
SELECT COUNT(*) as prostheses_count FROM prostheses;
SELECT user_id, full_name, email FROM clients;
EOF

echo "CRM Database initialization completed"