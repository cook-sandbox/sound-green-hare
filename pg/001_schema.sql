-- The application's schema.
--
-- Cook applies every pg/*.sql in filename order, before the container is
-- deployed, so the app boots into a database that already has its tables. Keep
-- it re-runnable: a build may be redeployed, and a half-applied migration on
-- something that disappears within 24 hours is not worth a migration framework.

CREATE TABLE IF NOT EXISTS todos (
    id          SERIAL PRIMARY KEY,
    title       TEXT NOT NULL,
    done        BOOLEAN NOT NULL DEFAULT FALSE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- A handful of realistic rows so there is something to see on first load.
INSERT INTO todos (title, done) VALUES
    ('Write the todo app', TRUE),
    ('Publish it on Aiven', FALSE),
    ('Water the plants', FALSE)
ON CONFLICT DO NOTHING;