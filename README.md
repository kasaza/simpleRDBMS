# SimpleRDBMS - A Minimal Relational Database Management System

![SimpleRDBMS Architecture](https://img.shields.io/badge/architecture-modular-blue)
![Python](https://img.shields.io/badge/python-3.8+-green)
![Flask](https://img.shields.io/badge/web-flask-yellow)

A fully functional, minimal relational database management system built from scratch with SQL support and a modern web interface. Designed to demonstrate core database concepts.

## 🌟 Features

### SQL Support
- **DDL (Data Definition Language)**
  - `CREATE TABLE` with multiple data types
  - `ALTER TABLE` (ADD COLUMN)
  - `DROP TABLE`
  - `CREATE INDEX`
- **DML (Data Manipulation Language)**
  - `INSERT`, `SELECT`, `UPDATE`, `DELETE`
  - `WHERE` clauses with comparisons (`=`, `!=`, `>`, `<`, `>=`, `<=`)
  - `ORDER BY` with `ASC`/`DESC`
  - `LIMIT` for result pagination
- **Joins & Relationships**
  - `INNER JOIN` and `LEFT JOIN`
  - Foreign key constraint enforcement
  - Multi-table queries

### Data Types & Constraints
- **Data Types**: `INTEGER`, `TEXT`, `REAL`, `BOOLEAN`, `DATE`
- **Constraints**: `PRIMARY KEY`, `UNIQUE`, `NOT NULL`, `DEFAULT`, `FOREIGN KEY`
- **Data Validation**: Type checking and constraint enforcement

### Storage & Performance
- **JSON-based storage** for easy inspection and debugging
- **Hash-based indexing** for O(1) lookups
- **In-memory query processing** with disk persistence
- **Transaction logging** with query history

### Web Interface
- **Interactive SQL REPL** with syntax highlighting
- **Table browser** with real-time data viewing
- **Form-based CRUD operations**
- **Data export** to JSON and CSV formats
- **Query history** tracking
- **Responsive design** with Bootstrap

## 🏗️ System Architecture

### High-Level Architecture
```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              SimpleRDBMS System                             │
├─────────────────────────────────────────────────────────────────────────────┤
│                                Web Layer (Flask)                            │
│                  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐         │
│                  │    app.py   │  │ Templates/  │  │   Static/   │         │
│                  │ (Web Server)│  │  (HTML UI)  │  │  (CSS/JS)   │         │
│                  └─────────────┘  └─────────────┘  └─────────────┘         │
│                                                                             │
│                                SQL Layer                                    │
│                          ┌─────────────────────┐                            │
│                          │   sql_parser.py     │                            │
│                          │  (SQL Interpreter)  │                            │
│                          └─────────────────────┘                            │
│                                                                             │
│                          Database Engine Layer                               │
│                  ┌─────────────────────────────────────┐                    │
│                  │      database_engine.py             │                    │
│                  │ (Query Processing & Storage Engine) │                    │
│                  └─────────────────────────────────────┘                    │
│                                                                             │
│                            Storage Layer                                    │
│                ┌──────────────┬──────────────┬──────────────┐              │
│                │   tables/    │   metadata/  │   indexes/   │              │
│                │ (JSON data)  │ (JSON schemas)│ (JSON indexes)│              │
│                └──────────────┴──────────────┴──────────────┘              │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Data Flow Example: SELECT Query
```
┌─────────────┐  HTTP POST   ┌─────────────┐  execute()   ┌─────────────────────┐
│   Browser   │─────────────>│    app.py   │────────────>│ database_engine.py │
│ (User Input)│              │ (Flask App) │              │ (Query Processor)   │
│             │<─────────────│             │<────────────│                     │
│  SELECT...  │  JSON Result │             │  Results     └──────────┬──────────┘
└─────────────┘              └─────────────┘                        │
                                                                    │ Load Data
                                                          ┌─────────┴─────────┐
                                                          │  storage/tables/  │
                                                          │    users.json     │
                                                          └───────────────────┘
```

## 📁 Project Structure

```
simplerdbms/
├── app.py                    # Main Flask web application
├── database_engine.py        # Core database engine implementation
├── sql_parser.py            # SQL command parser
├── requirements.txt         # Python dependencies
├── README.md               # This documentation
├── storage/                # Database storage directory
│   ├── tables/            # Table data files (JSON)
│   │   ├── users.json     # Example: User records
│   │   └── posts.json     # Example: Post records
│   ├── metadata/          # Table schemas and constraints
│   │   ├── users.json     # Users table schema
│   │   └── posts.json     # Posts table schema
│   ├── indexes/           # Index files for fast lookups
│   │   ├── users_idx_username.json    # Index on username
│   │   └── posts_idx_category.json    # Index on category
│   └── query_log.json     # Historical query log
├── templates/             # HTML templates
│   ├── index.html        # Main dashboard
│   ├── repl.html         # SQL REPL interface
│   └── data.html         # Table data viewer
└── static/               # Static assets (CSS, JS)
    └── style.css         # Additional styles
```

## 🚀 Quick Start

### Installation

1. **Clone and setup:**
```bash
# Clone the repository
git clone <repository-url>
cd SimpleRDBMS

# Create virtual environment (optional but recommended)
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

2. **Run the application:**
```bash
python app.py
```

3. **Open your browser:**
```
http://localhost:5000
```

### First Steps

1. **Explore the dashboard** - View existing tables and statistics
2. **Try the SQL REPL** - Click "SQL REPL" in the navigation
3. **Execute sample queries** - Use the quick examples or try your own SQL

## 📖 SQL Examples

### Basic Operations

```sql
-- Create a table
CREATE TABLE employees (
    emp_id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    department TEXT,
    salary REAL,
    hire_date DATE DEFAULT CURRENT_DATE
);

-- Insert data
INSERT INTO employees (emp_id, name, department, salary)
VALUES (1, 'Alice Smith', 'Engineering', 85000.00);

-- Query data
SELECT * FROM employees WHERE salary > 50000 ORDER BY name ASC;

-- Update records
UPDATE employees SET salary = salary * 1.10 WHERE department = 'Engineering';

-- Delete records
DELETE FROM employees WHERE emp_id = 5;

-- Create an index for faster lookups
CREATE INDEX idx_department ON employees(department);
```

### Advanced Queries

```sql
-- JOIN example with two tables
SELECT users.username, posts.title, posts.created_at
FROM users
INNER JOIN posts ON users.user_id = posts.user_id
WHERE users.is_active = TRUE
ORDER BY posts.created_at DESC
LIMIT 10;

-- Complex WHERE clause
SELECT * FROM products 
WHERE (category = 'Electronics' OR category = 'Computers')
  AND price BETWEEN 100 AND 1000
  AND stock_quantity > 0
  AND created_at > '2024-01-01';

-- Aggregate with GROUP BY
SELECT department, COUNT(*) as employee_count, AVG(salary) as avg_salary
FROM employees
GROUP BY department
HAVING AVG(salary) > 60000;
```

## 🛠️ Technical Implementation Details

### Database Engine (`database_engine.py`)

**Core Components:**

1. **Query Processor** - Parses and executes SQL commands
2. **Storage Manager** - Handles JSON file I/O for tables, metadata, indexes
3. **Constraint Enforcer** - Validates PRIMARY KEY, UNIQUE, FOREIGN KEY, NOT NULL
4. **Index Manager** - Creates and maintains hash-based indexes

**Key Methods:**
- `execute(sql)` - Main entry point for SQL execution
- `_select()`, `_insert()`, `_update()`, `_delete()` - CRUD operations
- `_create_table()`, `_drop_table()` - DDL operations
- `_create_index()` - Index management
- `_evaluate_where()` - WHERE clause evaluation engine

### Storage Format

**Table Data (`storage/tables/users.json`):**
```json
[
  {
    "user_id": 1,
    "username": "john_doe",
    "email": "john@example.com",
    "age": 30,
    "is_active": true
  },
  ...
]
```

**Table Metadata (`storage/metadata/users.json`):**
```json
{
  "table_name": "users",
  "columns": [
    {
      "name": "user_id",
      "type": "INTEGER",
      "constraints": ["PRIMARY_KEY"]
    },
    {
      "name": "username",
      "type": "TEXT",
      "constraints": ["UNIQUE", "NOT_NULL"]
    }
  ],
  "primary_key": "user_id",
  "unique_constraints": ["username", "email"],
  "foreign_keys": [],
  "row_count": 4,
  "created_at": "2024-01-14T10:30:00"
}
```

**Index File (`storage/indexes/users_idx_username.json`):**
```json
{
  "john_doe": [0],
  "jane_smith": [1],
  "bob_jones": [2],
  "alice_brown": [3]
}
```

### Indexing System

Indexes provide O(1) lookup times for WHERE clauses. When you create an index:

```sql
CREATE INDEX idx_email ON users(email)
```

The system:
1. Scans all rows in the users table
2. Creates a hash map: `email → row_position`
3. Saves as `users_idx_email.json`
4. Future queries using `WHERE email = '...'` use the index

## 🌐 Web Interface Features

### 1. **Dashboard** (`/`)
- Database statistics and table overview
- Quick action buttons
- Recent query history
- System information

### 2. **SQL REPL** (`/repl`)
- Interactive SQL command line
- Syntax highlighting
- Tabular result display
- Query history
- Sample query templates

### 3. **Table Viewer** (`/table/<table_name>`)
- Browse table data
- Insert new records via form
- Export data (JSON/CSV)
- View table schema

## 🔧 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/execute` | POST | Execute SQL commands |
| `/api/tables` | GET | List all tables |
| `/api/insert/<table>` | POST | Insert data into table |
| `/repl` | POST | SQL REPL interface |
| `/table/<name>` | GET | View table data |

## 📊 Performance Characteristics

| Operation | Complexity | Notes |
|-----------|------------|-------|
| SELECT with index | O(1) | Hash lookup in index file |
| SELECT without index | O(n) | Linear scan through all rows |
| INSERT | O(1) + index update | Appends to JSON array |
| UPDATE | O(n) or O(1) with index | Finds row then updates |
| DELETE | O(n) or O(1) with index | Finds row then removes |
| JOIN | O(n²) | Nested loops join in memory |

**Memory Usage:** Entire tables loaded into memory. Suitable for datasets up to ~10,000 rows.

## ⚠️ Limitations

### Current Limitations
- **Single-user** - No concurrent access support
- **In-memory processing** - Limited by available RAM
- **Basic SQL** - Limited subset of SQL92 standard
- **No transactions** - Basic ACID properties only
- **No network protocol** - HTTP-only interface

### Not Supported
- Stored procedures
- Views
- Triggers
- Subqueries
- Full-text search
- Backup/restore utilities
- User authentication
- Connection pooling

## 🎯 Scope

This project demonstrates:

1. **Database Fundamentals**
   - How SQL is parsed and executed
   - How data is stored and retrieved
   - How indexes accelerate queries
   - How constraints enforce data integrity

2. **System Design**
   - Layered architecture (presentation, logic, storage)
   - File-based persistence
   - Web API design
   - Error handling and validation

3. **Real Database Concepts**
   - B-tree alternatives (hash indexes)
   - Query optimization basics
   - Join algorithms
   - Transaction logging

## 📈 Sample Dataset

The system includes sample tables:

**Users Table:**
```sql
CREATE TABLE users (
    user_id INTEGER PRIMARY KEY,
    username TEXT UNIQUE NOT NULL,
    email TEXT UNIQUE NOT NULL,
    full_name TEXT,
    age INTEGER,
    is_active BOOLEAN DEFAULT TRUE,
    created_at DATE DEFAULT CURRENT_DATE
);
```

**Posts Table:**
```sql
CREATE TABLE posts (
    post_id INTEGER PRIMARY KEY,
    user_id INTEGER,
    title TEXT NOT NULL,
    content TEXT,
    category TEXT,
    is_published BOOLEAN DEFAULT FALSE,
    created_at DATE DEFAULT CURRENT_DATE,
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);
```

## 🚨 Error Handling

The system provides detailed error messages for:
- Syntax errors in SQL
- Constraint violations (duplicate keys, foreign key errors)
- Type mismatches
- Missing tables or columns
- File system errors

## 🔄 Data Export

Export tables in multiple formats:
- **JSON**: Full data with formatting
- **CSV**: Comma-separated values for spreadsheet import

## 📝 Logging

All queries are logged to `storage/query_log.json`:
```json
[
  {
    "timestamp": "2024-01-14T14:30:00",
    "query": "SELECT * FROM users WHERE age > 25"
  }
]
```

## 🧪 Testing

Basic testing approach:
```python
# Manual testing through web interface
# Test SQL commands in REPL
# Verify data persistence
# Check constraint enforcement
```

## 📚 Learning Resources

### Concepts Demonstrated
- Relational algebra
- SQL parsing
- Index structures
- Query optimization basics
- ACID properties
- Web-database integration

### Next Steps for Learning
1. Add B-tree indexes
2. Implement transaction support
3. Add user authentication
4. Create a network protocol (TCP/IP)
5. Implement query planner/optimizer
6. Add support for more SQL features

## 🤝 Contributing

Suggestions are welcome:
1. Fork the repository
2. Create a feature branch
3. Make improvements
4. Submit a pull request

## 📄 License



## 🎓 Author

This project was created to demonstrate understanding of:
- Database management systems
- SQL processing engines
- Web application development
- System architecture design
- File-based storage systems

**Perfect for:** Students, developers, and anyone curious about how databases work under the hood!

---