-- FDE track · Week 1 · Day 2 · your answers
-- Run all of them: python practice-db/run.py day2-answers.sql

-- Q1. Map the schema (comments only)
-- (a) employee -> department: user_info."departmentId" links to departments.id
-- (b) task -> assignee: tasks."assigneeId" links to user_info.id
-- (c) employee -> manager: user_info."managerId" links to user_info."firstName"


-- Q2. Every current employee with their department name
SELECT "firstName", name FROM user_info INNER JOIN departments ON user_info.departmentId = departments.id

-- Q3. Which current employees have no department?


-- Q4. Open work with owners


-- Q5. Who reports to whom?


-- Q6. Headcount per department, including empty ones


-- Bonus B1. Active tasks still assigned to people who have left

