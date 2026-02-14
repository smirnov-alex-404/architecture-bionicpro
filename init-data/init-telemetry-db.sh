#!/bin/bash

set -e

echo " Waiting for PostgreSQL to start..."
sleep 5

psql -U telemetry_user -d telemetry << EOF
-- Создание таблицы телеметрии
CREATE TABLE IF NOT EXISTS telemetry_events (
    event_id SERIAL PRIMARY KEY,
    prosthesis_id VARCHAR(50) NOT NULL,
    user_id VARCHAR(50) NOT NULL,
    event_type VARCHAR(50) NOT NULL,
    signal_strength FLOAT,
    battery_level INTEGER,
    timestamp TIMESTAMP NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

TRUNCATE TABLE telemetry_events RESTART IDENTITY;

DO \$\$
DECLARE
    users TEXT[] := ARRAY['user1', 'user2'];
    prostheses_for_user1 TEXT[] := ARRAY['pros_001', 'pros_002'];
    prostheses_for_user2 TEXT[] := ARRAY['pros_003', 'pros_004'];
    event_types TEXT[] := ARRAY['grip', 'release', 'rotate', 'flex', 'extend'];
    i INTEGER;
    j INTEGER;
    random_date TIMESTAMP;
    random_user TEXT;
    random_prosthesis TEXT;
    random_type TEXT;
    random_signal FLOAT;
    random_battery INTEGER;
BEGIN
    -- Для user1 (500 событий)
    FOR i IN 1..500 LOOP
        random_date := NOW() - (random() * INTERVAL '60 days');
        random_user := 'user1';
        random_prosthesis := prostheses_for_user1[1 + floor(random() * array_length(prostheses_for_user1, 1))];
        random_type := event_types[1 + floor(random() * array_length(event_types, 1))];
        random_signal := 0.5 + random() * 0.5;
        random_battery := 20 + floor(random() * 81);

        INSERT INTO telemetry_events (prosthesis_id, user_id, event_type, signal_strength, battery_level, timestamp)
        VALUES (random_prosthesis, random_user, random_type, random_signal, random_battery, random_date);
    END LOOP;

    -- Для user2 (500 событий)
    FOR i IN 1..500 LOOP
        random_date := NOW() - (random() * INTERVAL '60 days');
        random_user := 'user2';
        random_prosthesis := prostheses_for_user2[1 + floor(random() * array_length(prostheses_for_user2, 1))];
        random_type := event_types[1 + floor(random() * array_length(event_types, 1))];
        random_signal := 0.5 + random() * 0.5;
        random_battery := 20 + floor(random() * 81);

        INSERT INTO telemetry_events (prosthesis_id, user_id, event_type, signal_strength, battery_level, timestamp)
        VALUES (random_prosthesis, random_user, random_type, random_signal, random_battery, random_date);
    END LOOP;
END \$\$;

CREATE INDEX IF NOT EXISTS idx_telemetry_user_id ON telemetry_events(user_id);
CREATE INDEX IF NOT EXISTS idx_telemetry_prosthesis_id ON telemetry_events(prosthesis_id);
CREATE INDEX IF NOT EXISTS idx_telemetry_timestamp ON telemetry_events(timestamp);

SELECT '=== TELEMETRY DATA ===' as info;
SELECT COUNT(*) as total_events FROM telemetry_events;
SELECT user_id, COUNT(*) as events FROM telemetry_events GROUP BY user_id;
SELECT event_type, COUNT(*) as count FROM telemetry_events GROUP BY event_type ORDER BY count DESC;
EOF

echo " Telemetry Database initialization completed"