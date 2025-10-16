-- ============================================================================
-- FILE: database/views.sql
-- ============================================================================

-- View: Finance Dashboard Summary
CREATE OR REPLACE VIEW finance_dashboard AS
SELECT 
    COUNT(DISTINCT pf.project_id) as total_projects,
    SUM(pf.revenue) as total_revenue,
    SUM(pf.total_cost) as total_costs,
    SUM(pf.gross_margin) as total_margin,
    AVG(pf.margin_percent) as avg_margin_percent,
    COUNT(CASE WHEN v.approved = false THEN 1 END) as pending_variances,
    SUM(CASE WHEN v.approved = false THEN v.variance_cost ELSE 0 END) as pending_variance_cost
FROM project_financials pf
LEFT JOIN projects p ON pf.project_id = p.id
LEFT JOIN tasks t ON t.project_id = p.id
LEFT JOIN bom_variances v ON v.task_id = t.id;

-- View: Technician Performance Summary
CREATE OR REPLACE VIEW technician_performance_summary AS
SELECT 
    u.id as technician_id,
    u.full_name,
    tk.altitude_level,
    tk.total_score,
    tk.completion_rate,
    tk.on_time_rate,
    tk.ftfr,
    tk.csat_score,
    COUNT(DISTINCT t.id) as active_tasks,
    COUNT(DISTINCT CASE WHEN v.approved = false THEN v.id END) as pending_variances
FROM users u
LEFT JOIN technician_kpis tk ON u.id = tk.technician_id 
    AND tk.period_start >= DATE_TRUNC('month', CURRENT_DATE)
LEFT JOIN tasks t ON t.technician_id = u.id 
    AND t.status != 'completed'
LEFT JOIN bom_variances v ON v.task_id = t.id
WHERE EXISTS (
    SELECT 1 FROM user_roles ur 
    JOIN roles r ON ur.role_id = r.id 
    WHERE ur.user_id = u.id AND r.name = 'technician'
)
GROUP BY u.id, u.full_name, tk.altitude_level, tk.total_score, 
         tk.completion_rate, tk.on_time_rate, tk.ftfr, tk.csat_score;

-- View: Project Profitability Ranking
CREATE OR REPLACE VIEW project_profitability_ranking AS
SELECT 
    p.id,
    p.name,
    p.project_type,
    p.status,
    pf.revenue,
    pf.total_cost,
    pf.gross_margin,
    pf.margin_percent,
    COUNT(DISTINCT t.id) as total_tasks,
    COUNT(DISTINCT CASE WHEN t.status = 'completed' THEN t.id END) as completed_tasks,
    ROUND(
        (COUNT(DISTINCT CASE WHEN t.status = 'completed' THEN t.id END)::numeric / 
         NULLIF(COUNT(DISTINCT t.id), 0) * 100)::numeric, 2
    ) as completion_percent
FROM projects p
LEFT JOIN project_financials pf ON p.id = pf.project_id
LEFT JOIN tasks t ON t.project_id = p.id
GROUP BY p.id, p.name, p.project_type, p.status, 
         pf.revenue, pf.total_cost, pf.gross_margin, pf.margin_percent
ORDER BY pf.margin_percent DESC NULLS LAST;