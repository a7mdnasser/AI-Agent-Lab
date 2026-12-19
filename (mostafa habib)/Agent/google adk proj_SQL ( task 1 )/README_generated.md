# Report: Top 3 Courses by Average Grade

**Question:** Show the top 3 courses by average grade. Only include courses that have at least 2 enrolled students. Return: course title, average grade rounded to 1 decimal place, and the number of students, best average first.

### Final Query
```sql
SELECT 
    T2.title, 
    ROUND(AVG(T1.grade), 1) AS avg_grade, 
    COUNT(T1.student_id) AS num_students 
FROM enrollments AS T1 
JOIN courses AS T2 ON T1.course_id = T2.id 
GROUP BY T2.id 
HAVING COUNT(T1.student_id) >= 2 
ORDER BY avg_grade DESC 
LIMIT 3;
```

### Clause Explanation
*   **JOIN**: Links the `enrollments` table with the `courses` table on their respective course ID fields to associate grades with specific course titles.
*   **GROUP BY**: Aggregates the data based on the unique course ID (`T2.id`) to allow for calculation of averages and counts per course.
*   **HAVING**: Filters the grouped data to include only those courses where the total count of enrolled students is 2 or greater.
*   **ORDER BY**: Sorts the resulting list by the calculated `avg_grade` in descending order to place the highest grades at the top.
*   **LIMIT**: Restricts the final output to the top 3 records.

### Execution Result
| title | avg_grade | num_students |
| :--- | :--- | :--- |
| Databases | 92.5 | 2 |
| Algorithms | 85.0 | 3 |
| Linear Algebra | 71.7 | 3 |

### Note on Original Draft
The original draft was wrong because it lacked the `HAVING` clause required to filter for courses with at least 2 students and failed to specify the `DESC` order for the top averages.