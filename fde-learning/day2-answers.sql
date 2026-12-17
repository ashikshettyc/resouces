-- FDE track · Week 1 · Day 2 · your answers
-- Run all of them: python practice-db/run.py day2-answers.sql

-- Q1. Map the schema (comments only)
-- (a) employee -> department: user_info."departmentId" links to departments.id
-- (b) task -> assignee: tasks."assigneeId" links to user_info.id
-- (c) employee -> manager: user_info."managerId" links to user_info."firstName"


-- Q2. Every current employee with their department name
SELECT "firstName","lastName", name FROM user_info INNER JOIN departments ON user_info.departmentId = departments.id WHERE user_info."isDeleted" = false

-- Q3. Which current employees have no department?
-- SELECT "firstName","lastName" FROM user_info INNER JOIN departments ON user_info.departmentId = departments.id WHERE user_info."isDeleted" = true;
SELECT "firstName","lastName" FROM user_info LEFT JOIN departments ON user_info.departmentId = departments.id WHERE user_info."isDeleted" = false AND departments.id IS NULL;
-- Q4. Open work with owners
SELECT "firstName", title, "dueDate" FROM user_info INNER JOIN tasks ON user_info.id = tasks."assigneeId" WHERE tasks."isDeleted" = false AND tasks."dueDate" IS NOT NULL ORDER BY tasks."createdAt" desc ;

-- Q5. Who reports to whom?
SELECT e."firstName" as employees, m."firstName" as manager FROM user_info AS e INNER JOIN user_info AS m ON m.id = e."managerId" WHERE e."isDeleted" = false;

-- Q6. Headcount per department, including empty ones
SELECT name, COUNT(departments.id) FROM departments LEFT JOIN user_info ON  departments.id =  user_info."departmentId";

-- Bonus B1. Active tasks still assigned to people who have left

