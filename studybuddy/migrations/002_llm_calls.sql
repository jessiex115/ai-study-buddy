CREATE TABLE llm_requests (
    id uuid PRIMARY KEY,
    learner_id text REFERENCES learners ON DELETE SET NULL,
    operation text NOT NULL CHECK (operation IN ('probe','assessment','report')),
    provider text NOT NULL CHECK (provider IN ('mock','gemini')),
    model text NOT NULL,
    prompt_version text NOT NULL,
    occurred_at timestamptz NOT NULL DEFAULT now(),
    outcome text NOT NULL CHECK (outcome IN ('generated','fallback','failed')),
    category text NOT NULL
);
CREATE TABLE llm_calls (
    request_id uuid NOT NULL REFERENCES llm_requests ON DELETE CASCADE,
    attempt integer NOT NULL CHECK (attempt BETWEEN 1 AND 3),
    latency_ms double precision NOT NULL CHECK (latency_ms >= 0),
    received boolean NOT NULL,
    outcome text NOT NULL,
    input_tokens integer CHECK (input_tokens >= 0),
    output_tokens integer CHECK (output_tokens >= 0),
    total_tokens integer CHECK (total_tokens >= 0),
    PRIMARY KEY (request_id, attempt)
);
