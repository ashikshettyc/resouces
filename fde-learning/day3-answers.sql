-- FDE track · Week 1 · Day 3 · your answers
-- Run all of them: python practice-db/run.py day3-answers.sql
-- Run one:         python practice-db/run.py day3-answers.sql Q3

-- Q1a. Departments + current employees, no grouping yet (find the Compliance row)
SELECT name AS "department Name", user_info."firstName" AS employee  FROM departments LEFT JOIN user_info ON user_info."departmentId" = departments.id AND user_info."isDeleted" = FALSE WHERE departments."isDeleted" = FALSE ;

-- Q1b. Same, grouped, with COUNT(*)
SELECT COUNT(*) , name AS "department Name" FROM departments LEFT JOIN user_info ON user_info."departmentId" = departments.id AND user_info."isDeleted" = FALSE WHERE departments."isDeleted" = FALSE GROUP BY departments.id, departments.name;

-- Q1c. Same, with COUNT(u.id) AS headcount, biggest first
SELECT COUNT(user_info.id) AS headcount , name AS "department Name" FROM departments LEFT JOIN user_info ON user_info."departmentId" = departments.id AND user_info."isDeleted" = FALSE WHERE departments."isDeleted" = FALSE GROUP BY departments.id, departments.name ORDER BY headcount  desc ;


-- Q2. Active tasks per status, most first
SELECT status, COUNT(*) AS count FROM tasks WHERE "isDeleted" = FALSE GROUP BY status  ORDER BY count  desc;

-- Q3. Active tasks per priority, NULL shown as 'not set'
    SELECT COUNT(*), COALESCE(priority, 'not set') AS p FROM tasks WHERE "isDeleted" = FALSE GROUP BY priority ORDER BY count(*)  desc;

-- Q3b. One row: number of active tasks, number of active tasks that have a priority
    SELECT COUNT(*) AS task, count(priority) AS p FROM tasks WHERE "isDeleted" = FALSE;


-- Q4. People with 2 or more unfinished tasks (first name, last name, count), most first
SELECT "firstName", "lastName", COUNT(*) FROM user_info LEFT JOIN tasks ON tasks."assigneeId" = user_info.id WHERE tasks.status != 'done' AND tasks."isDeleted" = FALSE GROUP BY user_info.id, user_info."firstName", user_info."lastName" HAVING COUNT(*)>= 2 ORDER BY COUNT(*) desc;

-- Q5. Current employees per salary band
SELECT COUNT(*), CASE
WHEN 
salary < 50000 THEN 'under 50K'
WHEN 
salary < 100000 THEN '50k - 1L'
ELSE '1L+' END AS band FROM user_info WHERE "isDeleted" = FALSE GROUP BY band;

-- Q6. Workload board: name, open, in_progress, done, total (include unassigned)
SELECT  COALESCE(user_info."firstName", '(unassigned)') AS name, SUM(CASE WHEN
tasks.status = 'open' THEN 1 ELSE 0 END) AS open,
SUM( CASE
WHEN tasks.status = 'in_progress' THEN 1 ELSE 0 END) AS  in_progress,
SUM ( CASE
WHEN tasks.status = 'done' THEN 1 ELSE 0 END) AS  done, COUNT(*) AS total
 FROM tasks LEFT JOIN user_info ON user_info.id = tasks."assigneeId" WHERE tasks."isDeleted" = FALSE
GROUP BY user_info.id, user_info."firstName" ORDER BY total desc;

-- Bonus B1. Avg / min / max salary per department, highest avg first
-- What I'd flag to the client:

