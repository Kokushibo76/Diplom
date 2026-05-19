-- SQL: Hiring Pipeline Bridge between consideration_vacancies and employees
-- Apply this script to set up the hiring funnel system

-- =====================================================
-- 1. PIPELINE STAGES (Reference table)
-- =====================================================
CREATE TABLE IF NOT EXISTS pipeline_stages (
    id SERIAL PRIMARY KEY,
    name VARCHAR(50) NOT NULL UNIQUE,
    sort_order INTEGER NOT NULL
);

-- Insert default stages
INSERT INTO pipeline_stages (id, name, sort_order) VALUES
(1, 'Новый', 1),
(2, 'На рассмотрении', 2),
(3, 'Собеседование', 3),
(4, 'Нанят', 4),
(5, 'Отклонен', 5)
ON CONFLICT (id) DO NOTHING;

-- =====================================================
-- 2. HIRING PIPELINE (Main tracking table)
-- =====================================================
CREATE TABLE IF NOT EXISTS hiring_pipeline (
    id SERIAL PRIMARY KEY,
    vacancy_id INTEGER REFERENCES consideration_vacancies(id) ON DELETE CASCADE,
    manager_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    stage_id INTEGER REFERENCES pipeline_stages(id) NOT NULL DEFAULT 1,
    employee_id INTEGER UNIQUE REFERENCES employees(id) ON DELETE SET NULL,
    comments TEXT,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_hiring_pipeline_manager ON hiring_pipeline(manager_id);
CREATE INDEX IF NOT EXISTS idx_hiring_pipeline_stage ON hiring_pipeline(stage_id);
CREATE INDEX IF NOT EXISTS idx_hiring_pipeline_employee ON hiring_pipeline(employee_id);
CREATE INDEX IF NOT EXISTS idx_hiring_pipeline_updated ON hiring_pipeline(updated_at);

-- =====================================================
-- 3. VIEW: HIRING FUNNEL (For analytics)
-- =====================================================
DROP VIEW IF EXISTS view_hiring_funnel;

CREATE VIEW view_hiring_funnel AS
SELECT
    hp.id AS pipeline_id,
    hp.vacancy_id,
    hp.manager_id,
    hp.stage_id,
    hp.employee_id,
    hp.comments,
    hp.updated_at,
    -- Candidate info from consideration_vacancies
    cv.first_name AS candidate_first_name,
    cv.last_name AS candidate_last_name,
    cv.middle_name AS candidate_middle_name,
    CONCAT(cv.last_name, ' ', cv.first_name, ' ', COALESCE(cv.middle_name, '')) AS candidate_full_name,
    cv.title AS vacancy_title,
    cv.city AS candidate_city,
    cv.age AS candidate_age,
    cv.gender AS candidate_gender,
    cv.education AS candidate_education,
    cv.total_experience AS candidate_experience,
    cv.employment_form AS candidate_employment_form,
    cv.work_format AS candidate_work_format,
    cv.created_at AS candidate_created_at,
    -- Stage info
    ps.name AS stage_name,
    ps.sort_order AS stage_order,
    -- Manager info
    u.last_name AS manager_last_name,
    u.first_name AS manager_first_name,
    CONCAT(u.last_name, ' ', u.first_name) AS manager_full_name,
    u.email AS manager_email,
    -- Employee info (if hired)
    e.id AS employee_id_ref,
    e.hire_date AS employee_hire_date,
    d.name AS employee_department,
    es.name AS employee_status
FROM hiring_pipeline hp
JOIN consideration_vacancies cv ON hp.vacancy_id = cv.id
JOIN pipeline_stages ps ON hp.stage_id = ps.id
LEFT JOIN users u ON hp.manager_id = u.id
LEFT JOIN employees e ON hp.employee_id = e.id
LEFT JOIN department d ON e.department_id = d.id
LEFT JOIN employee_statuses es ON e.status_id = es.id
ORDER BY ps.sort_order, hp.updated_at DESC;

-- =====================================================
-- 4. ROW LEVEL SECURITY (Optional - for PostgreSQL RLS)
-- Uncomment if using PostgreSQL RLS feature
-- =====================================================

-- Enable RLS on hiring_pipeline
-- ALTER TABLE hiring_pipeline ENABLE ROW LEVEL SECURITY;

-- Policy: Managers can only see their own records
-- CREATE POLICY manager_select_own ON hiring_pipeline
--     FOR SELECT
--     TO PUBLIC
--     USING (manager_id = current_setting('app.current_user_id')::int);

-- Policy: Managers can only update their own records
-- CREATE POLICY manager_update_own ON hiring_pipeline
--     FOR UPDATE
--     TO PUBLIC
--     USING (manager_id = current_setting('app.current_user_id')::int);

-- Policy: Supervisors can see all records
-- CREATE POLICY supervisor_select_all ON hiring_pipeline
--     FOR SELECT
--     TO PUBLIC
--     USING (
--         EXISTS (
--             SELECT 1 FROM users u
--             JOIN roles r ON u.role_id = r.id
--             WHERE u.id = current_setting('app.current_user_id')::int
--             AND r.name IN ('admin', 'supervisor', 'director')
--         )
--     );

-- =====================================================
-- 5. EXAMPLE QUERIES
-- =====================================================

-- Get funnel by stages for specific manager
-- SELECT 
--     stage_name,
--     COUNT(*) as candidates_count
-- FROM view_hiring_funnel
-- WHERE manager_id = 1
-- GROUP BY stage_name, stage_order
-- ORDER BY stage_order;

-- Get all hired candidates with employee info
-- SELECT *
-- FROM view_hiring_funnel
-- WHERE stage_id = 4;

-- Move candidate to next stage (example)
-- UPDATE hiring_pipeline 
-- SET stage_id = 3, 
--     comments = 'Прошел собеседование',
--     updated_at = CURRENT_TIMESTAMP
-- WHERE id = 1;

-- =====================================================
-- END OF SCRIPT
-- =====================================================
