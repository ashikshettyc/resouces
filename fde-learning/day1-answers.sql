-- FDE track · Week 1 · Day 1 · your answers
-- Write each query under its question. End each one with a semicolon.
-- Run all of them: python practice-db/run.py day1-answers.sql

-- Q1. What departments does the company have?
    SELECT name FROM departments;

-- Q2. Same list, sorted A to Z
    SELECT name FROM departments ORDER BY name ASC;

-- Q3. Who are our JP Lang Trainers?
    SELECT "firstName", designation FROM user_info WHERE designation LIKE 'JP Lang Traine_';

-- Q4. How many high-priority tasks are still active?
SELECT DISTINCT COUNT(priority) FROM tasks WHERE priority = 'high' AND "isDeleted" = false;

-- Q5. Which 5 active tasks are due soonest?
SELECT title, status, "dueDate" FROM tasks WHERE status != 'done' AND "isDeleted" = false AND dueDate IS NOT NULL ORDER BY "dueDate" ASC LIMIT 5;

-- Bonus B1. How many employees per designation?
SELECT designation, count(*) FROM user_info GROUP BY designation ORDER BY count(*) Desc;
