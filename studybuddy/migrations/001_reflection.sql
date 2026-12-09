CREATE TABLE learners (id text PRIMARY KEY);
INSERT INTO learners VALUES ('demo-a'), ('demo-b');
CREATE TABLE reflection_entries (
    learner_id text REFERENCES learners ON DELETE CASCADE,
    id uuid NOT NULL,
    task text NOT NULL CHECK (length(trim(task)) BETWEEN 1 AND 2000),
    tool text NOT NULL CHECK (length(trim(tool)) BETWEEN 1 AND 200),
    usage text NOT NULL CHECK (length(trim(usage)) BETWEEN 1 AND 4000),
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (learner_id, id)
);
CREATE TABLE habit_assessments (
    learner_id text REFERENCES learners ON DELETE CASCADE,
    id uuid NOT NULL,
    source text NOT NULL,
    version text NOT NULL,
    questions jsonb NOT NULL CHECK (jsonb_array_length(questions) = 8),
    answers jsonb NOT NULL CHECK (jsonb_typeof(answers) = 'object'),
    score integer NOT NULL CHECK (score BETWEEN 0 AND 24),
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (learner_id, id)
);
CREATE TABLE learning_events (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    learner_id text NOT NULL REFERENCES learners ON DELETE CASCADE,
    operation_id uuid NOT NULL,
    event_type text NOT NULL CHECK (event_type IN
        ('journal_entry_created','assessment_started','assessment_submitted','report_viewed')),
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (learner_id, operation_id, event_type)
);
