WITH requests AS (
    SELECT provider, operation, count(*) AS requests,
           avg((outcome='generated')::int) AS pipeline_success_rate,
           avg((outcome='fallback')::int) AS fallback_rate
    FROM llm_requests GROUP BY provider, operation
), attempts AS (
    SELECT provider, operation, count(*) AS calls, avg(received::int) AS provider_success_rate,
           avg((c.outcome='valid')::int) FILTER (WHERE attempt=1) AS first_pass_validity,
           avg(latency_ms) AS avg_ms,
           percentile_cont(0.5) WITHIN GROUP (ORDER BY latency_ms) AS p50_ms,
           percentile_cont(0.95) WITHIN GROUP (ORDER BY latency_ms) AS p95_ms,
           avg(input_tokens) AS avg_input_tokens, avg(output_tokens) AS avg_output_tokens,
           avg(total_tokens) AS avg_total_tokens
    FROM llm_calls c JOIN llm_requests r ON r.id=c.request_id
    GROUP BY provider, operation
)
SELECT r.*, coalesce(a.calls,0) AS provider_call_count, provider_success_rate, first_pass_validity,
       avg_ms,p50_ms,p95_ms,avg_input_tokens,avg_output_tokens,avg_total_tokens
FROM requests r LEFT JOIN attempts a USING(provider,operation) ORDER BY provider,operation;
