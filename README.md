# AI SQL Agent using LangGraph + MySQL

## Overview

AI SQL Agent is an intelligent database assistant built with LangGraph, OpenAI, and MySQL. Users can ask questions in natural language, and the agent automatically generates SQL queries, executes them against a MySQL database, handles SQL errors through self-correction, and returns business-friendly answers.

The project demonstrates how Large Language Models (LLMs) can be combined with databases to create conversational analytics systems.

---

## Features

* Natural language to SQL conversion
* Automatic database schema discovery
* MySQL database integration
* SQL query execution
* Self-correcting SQL generation
* Retry mechanism for failed queries
* Business-friendly answer generation
* LangGraph workflow orchestration
* Environment-based configuration
* CLI interface

---

## Architecture

```text
User Question
      │
      ▼
Get Database Schema
      │
      ▼
Generate SQL Query
      │
      ▼
Execute SQL Query
      │
 ┌────┴────┐
 │ Success │
 │         │
 ▼         ▼
Answer   Fix SQL
            │
            ▼
      Execute Again
            │
            ▼
      Max Retries?
            │
      Yes ──┴── No
       │          │
       ▼          ▼
     Error     Answer
```

---

## Tech Stack

* Python 3.10+
* LangGraph
* LangChain
* OpenAI GPT Models
* MySQL
* SQLAlchemy
* PyMySQL
* Python Dotenv

---

## Project Structure

```text
ai-sql-agent/
│
├── sql_agent.py
├── .env
├── requirements.txt
├── README.md
│
│
└── screenshots/
    ├── demo1.png
    └── demo2.png
```

---

## Installation

### Clone Repository

```bash
git clone https://github.com/yourusername/ai-sql-agent.git
cd ai-sql-agent
```

### Create Virtual Environment

```bash
python3 -m venv venv
source venv/bin/activate
```

Windows:

```bash
venv\Scripts\activate
```

### Install Dependencies

```bash
pip3 install -r requirements.txt
```

---

## Environment Variables

Create a `.env` file in the project root:

```env
MYSQL_USER=root
MYSQL_PASSWORD=your_password
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_DATABASE=company_db

OPENAI_API_KEY=your_openai_api_key
OPENAI_MODEL=gpt-4o-mini

MAX_RETRIES=2
```

---

## Database Example

Example MySQL table:

```sql
CREATE TABLE employees (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(100),
    department VARCHAR(100),
    salary DECIMAL(10,2)
);
```

Sample Data:

```sql
INSERT INTO employees(name, department, salary)
VALUES
('John', 'Engineering', 70000),
('Sarah', 'HR', 55000),
('Mike', 'Engineering', 85000);
```

---

## Running the Agent

```bash
python3 app.py
```

Example:

```text
============================================================
AI SQL Agent | LangGraph + MySQL
============================================================

Question:
Who has the highest salary?

------------------------------------------------------------
SQL:
SELECT name, salary
FROM employees
ORDER BY salary DESC
LIMIT 1;

------------------------------------------------------------
Answer:
Mike has the highest salary with a salary of 85,000.
------------------------------------------------------------
```

---

## Example Questions

* Show all employees in Engineering.
* Who earns the highest salary?
* What is the average salary by department?
* List the top 10 customers by revenue.
* How many orders were placed last month?
* Which products generated the most sales?

---

## LangGraph Workflow

The agent consists of the following nodes:

1. Get Schema
2. Generate SQL
3. Execute SQL
4. Fix SQL
5. Generate Answer
6. Handle Max Retries

The workflow automatically retries failed SQL queries and attempts corrections before returning an error.

---

## Key Capabilities

### Schema Awareness

The agent automatically reads database schema information before generating SQL.

### Self-Healing SQL

If SQL execution fails, the LLM receives:

* Database schema
* Failed query
* Error message

and generates a corrected SQL statement.

### Business-Friendly Responses

Raw SQL results are converted into concise, understandable explanations for end users.

---

## Future Improvements

* Streamlit Web Interface
* FastAPI REST API
* Query History
* Multi-Database Support
* PostgreSQL Support
* SQL Query Validation
* Role-Based Access Control
* Query Cost Optimization
* Dashboard Integration
* Agent Memory

---

## Author

Manish Saini

AI Engineer | Generative AI | LangGraph | RAG Systems | LLM Applications

LinkedIn:
https://www.linkedin.com/in/manish-saini-8627a0314

GitHub:
https://github.com/manish0832
