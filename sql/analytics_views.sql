-- SQL: Analytics Views for HR Dashboard
-- Apply this script to create analytics views for the Manager Dashboard

-- =====================================================
-- 1. HIRING FUNNEL STATS VIEW
-- =====================================================
-- Groups candidates by each stage in the pipeline
DROP VIEW IF EXISTS view_hiring_funnel_stats;

CREATE VIEW view_hiring_funnel_stats AS
SELECT
    ps.name AS stage_name,
    ps.sort_order AS stage_order,
    COUNT(*) AS candidates_count
FROM hiring_pipeline hp
JOIN pipeline_stages ps ON hp.stage_id = ps.id
GROUP BY ps.name, ps.sort_order
ORDER BY ps.sort_order;

-- =====================================================
-- 2. MANAGER KPIs VIEW
-- =====================================================
-- Calculates KPIs for each manager:
-- - Total candidates assigned in current month
-- - Hired candidates in current month
-- - Conversion rate (hired / total * 100)
DROP VIEW IF EXISTS view_manager_kpis;

CREATE VIEW view_manager_kpis AS
SELECT
    u.id AS manager_id,
    CONCAT(u.last_name, ' ', u.first_name) AS manager_name,
    u.email AS manager_email,
    COUNT(*) AS total_candidates,
    COUNT(CASE WHEN ps.name = 'Нанят' THEN 1 END) AS hired_candidates,
    ROUND(
        (COUNT(CASE WHEN ps.name = 'Нанят' THEN 1 END)::numeric / 
         NULLIF(COUNT(*), 0)) * 100, 2
    ) AS conversion_rate_percent,
    DATE_TRUNC('month', CURRENT_DATE) AS month
FROM hiring_pipeline hp
JOIN users u ON hp.manager_id = u.id
JOIN pipeline_stages ps ON hp.stage_id = ps.id
WHERE DATE_TRUNC('month', hp.updated_at) = DATE_TRUNC('month', CURRENT_DATE)
GROUP BY u.id, u.last_name, u.first_name, u.email, DATE_TRUNC('month', CURRENT_DATE)
ORDER BY manager_name;

-- =====================================================
-- 3. HIRING SPEED VIEW
-- =====================================================
-- Calculates average time spent at each stage
-- This is a complex query that tracks stage transitions
DROP VIEW IF EXISTS view_hiring_speed;

CREATE VIEW view_hiring_speed AS
WITH stage_transitions AS (
    -- Get the latest stage for each candidate
    SELECT
        hp.vacancy_id,
        hp.stage_id,
        hp.updated_at AS current_stage_time,
        LAG(hp.updated_at) OVER (
            PARTITION BY hp.vacancy_id
            ORDER BY hp.updated_at
        ) AS previous_stage_time,
        LAG(hp.stage_id) OVER (
            PARTITION BY hp.vacancy_id
            ORDER BY hp.updated_at
        ) AS previous_stage_id
    FROM hiring_pipeline hp
)
SELECT
    st.stage_id AS current_stage_id,
    ps_current.name AS current_stage_name,
    st.previous_stage_id,
    ps_prev.name AS previous_stage_name,
    ROUND(AVG(EXTRACT(EPOCH FROM (st.current_stage_time - st.previous_stage_time)) / 3600), 2) AS avg_hours_in_stage,
    ROUND(AVG(EXTRACT(EPOCH FROM (st.current_stage_time - st.previous_stage_time)) / 86400), 2) AS avg_days_in_stage,
    COUNT(*) AS transition_count
FROM stage_transitions st
JOIN pipeline_stages ps_current ON st.stage_id = ps_current.id
LEFT JOIN pipeline_stages ps_prev ON st.previous_stage_id = ps_prev.id
WHERE st.previous_stage_time IS NOT NULL
GROUP BY
    st.stage_id,
    ps_current.name,
    ps_current.sort_order,
    st.previous_stage_id,
    ps_prev.name
ORDER BY ps_current.sort_order;

-- =====================================================
-- 4. DASHBOARD SUMMARY VIEW (All metrics in one place)
-- =====================================================
DROP VIEW IF EXISTS view_dashboard_summary;

CREATE VIEW view_dashboard_summary AS
SELECT
    -- Funnel stats
    (SELECT COUNT(*) FROM hiring_pipeline WHERE stage_id = 1) AS new_candidates,
    (SELECT COUNT(*) FROM hiring_pipeline WHERE stage_id = 2) AS under_review,
    (SELECT COUNT(*) FROM hiring_pipeline WHERE stage_id = 3) AS interview,
    (SELECT COUNT(*) FROM hiring_pipeline WHERE stage_id = 4) AS hired,
    (SELECT COUNT(*) FROM hiring_pipeline WHERE stage_id = 5) AS rejected,
    -- Total in pipeline
    (SELECT COUNT(*) FROM hiring_pipeline) AS total_in_pipeline,
    -- Current month stats
    (SELECT COUNT(*) FROM hiring_pipeline 
     WHERE DATE_TRUNC('month', updated_at) = DATE_TRUNC('month', CURRENT_DATE)) AS this_month_total,
    (SELECT COUNT(*) FROM hiring_pipeline 
     WHERE stage_id = 4 
     AND DATE_TRUNC('month', updated_at) = DATE_TRUNC('month', CURRENT_DATE)) AS this_month_hired,
    -- Overall conversion
    ROUND(
        (SELECT COUNT(*) FROM hiring_pipeline WHERE stage_id = 4)::numeric / 
        NULLIF((SELECT COUNT(*) FROM hiring_pipeline), 0) * 100, 2
    ) AS overall_conversion_rate;

-- =====================================================
-- 5. TIME-BASED ANALYTICS FUNCTION
-- =====================================================
-- This function can be used to get analytics for a specific date range
CREATE OR REPLACE FUNCTION get_analytics_by_date_range(
    start_date DATE DEFAULT NULL,
    end_date DATE DEFAULT NULL
)
RETURNS TABLE (
    stage_name VARCHAR,
    candidates_count BIGINT,
    date_range VARCHAR
) AS $$
BEGIN
    RETURN QUERY
    SELECT
        ps.name AS stage_name,
        COUNT(*) AS candidates_count,
        CASE 
            WHEN start_date IS NULL AND end_date IS NULL THEN 'All time'
            WHEN start_date IS NOT NULL AND end_date IS NOT NULL THEN 
                start_date::VARCHAR || ' to ' || end_date::VARCHAR
            WHEN start_date IS NOT NULL THEN 
                'From ' || start_date::VARCHAR
            WHEN end_date IS NOT NULL THEN 
                'Until ' || end_date::VARCHAR
        END AS date_range
    FROM hiring_pipeline hp
    JOIN pipeline_stages ps ON hp.stage_id = ps.id
    WHERE 
        (start_date IS NULL OR hp.updated_at >= start_date)
        AND (end_date IS NULL OR hp.updated_at <= end_date::timestamp + INTERVAL '1 day')
    GROUP BY ps.name
    ORDER BY ps.name;
END;
$$ LANGUAGE plpgsql;

-- =====================================================
-- 6. MANAGER PERFORMANCE BY DATE RANGE
-- =====================================================
CREATE OR REPLACE FUNCTION get_manager_performance(
    start_date DATE DEFAULT NULL,
    end_date DATE DEFAULT NULL
)
RETURNS TABLE (
    manager_id INTEGER,
    manager_name VARCHAR,
    total_candidates BIGINT,
    hired_candidates BIGINT,
    conversion_rate NUMERIC
) AS $$
BEGIN
    RETURN QUERY
    SELECT
        u.id AS manager_id,
        CONCAT(u.last_name, ' ', u.first_name) AS manager_name,
        COUNT(*) AS total_candidates,
        COUNT(CASE WHEN ps.name = 'Нанят' THEN 1 END) AS hired_candidates,
        ROUND(
            (COUNT(CASE WHEN ps.name = 'Нанят' THEN 1 END)::numeric / 
             NULLIF(COUNT(*), 0)) * 100, 2
        ) AS conversion_rate
    FROM hiring_pipeline hp
    JOIN users u ON hp.manager_id = u.id
    JOIN pipeline_stages ps ON hp.stage_id = ps.id
    WHERE 
        (start_date IS NULL OR hp.updated_at >= start_date)
        AND (end_date IS NULL OR hp.updated_at <= end_date::timestamp + INTERVAL '1 day')
    GROUP BY u.id, u.last_name, u.first_name
    ORDER BY manager_name;
END;
$$ LANGUAGE plpgsql;

-- =====================================================
-- END OF SCRIPT
-- =====================================================
