#!/usr/bin/env python3
"""
SimpleRDBMS - A minimal relational database management system
Web application with SQL REPL interface
"""

from flask import Flask, render_template, request, jsonify, redirect, url_for
from database_engine import SimpleRDBMS
import json
import os
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'simplerdbms-secret-key'

# Initialize database
DB_NAME = 'webapp_db'
db = SimpleRDBMS(DB_NAME)

# Ensure storage directories exist
os.makedirs('storage/tables', exist_ok=True)
os.makedirs('storage/metadata', exist_ok=True)
os.makedirs('storage/indexes', exist_ok=True)

@app.route('/')
def index():
    """Main page with database overview"""
    try:
        # Get list of tables
        tables = []
        metadata_dir = 'storage/metadata'
        if os.path.exists(metadata_dir):
            for file in os.listdir(metadata_dir):
                if file.endswith('.json'):
                    table_name = file[:-5]
                    with open(os.path.join(metadata_dir, file), 'r') as f:
                        metadata = json.load(f)
                    tables.append({
                        'name': table_name,
                        'columns': len(metadata['columns']),
                        'rows': metadata.get('row_count', 0)
                    })
        
        # Get recent queries from log
        recent_queries = []
        log_file = 'storage/query_log.json'
        if os.path.exists(log_file):
            try:
                with open(log_file, 'r') as f:
                    log_data = json.load(f)
                    recent_queries = log_data[-10:]  # Last 10 queries
            except:
                pass
        
        return render_template('index.html', 
                             tables=tables, 
                             recent_queries=recent_queries,
                             db_name=DB_NAME)
    except Exception as e:
        return render_template('index.html', error=str(e))

@app.route('/repl', methods=['GET', 'POST'])
def sql_repl():
    """SQL REPL interface"""
    if request.method == 'POST':
        try:
            sql = request.form.get('sql', '').strip()
            if not sql:
                return jsonify({'success': False, 'error': 'No SQL provided'})
            
            # Log the query
            log_query(sql)
            
            # Execute the query
            result = db.execute(sql)
            
            # Format the response
            if isinstance(result, dict) and 'error' in result:
                return jsonify({'success': False, 'error': result['error']})
            elif isinstance(result, dict) and 'rows' in result:
                # SELECT query result
                return jsonify({
                    'success': True,
                    'type': 'select',
                    'columns': result.get('columns', []),
                    'rows': result.get('rows', []),
                    'row_count': len(result.get('rows', []))
                })
            elif isinstance(result, dict) and 'affected' in result:
                # INSERT/UPDATE/DELETE result
                return jsonify({
                    'success': True,
                    'type': 'modify',
                    'message': result.get('message', ''),
                    'affected': result.get('affected', 0)
                })
            else:
                # Other result types
                return jsonify({
                    'success': True,
                    'type': 'other',
                    'message': str(result)
                })
                
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)})
    
    return render_template('repl.html')

@app.route('/table/<table_name>')
def view_table(table_name):
    """View table data"""
    try:
        # Execute SELECT query
        result = db.execute(f"SELECT * FROM {table_name}")
        
        if isinstance(result, dict) and 'error' in result:
            return render_template('data.html', 
                                 table_name=table_name,
                                 error=result['error'])
        
        return render_template('data.html',
                             table_name=table_name,
                             columns=result.get('columns', []),
                             rows=result.get('rows', []))
    except Exception as e:
        return render_template('data.html', 
                             table_name=table_name,
                             error=str(e))

@app.route('/api/execute', methods=['POST'])
def api_execute():
    """API endpoint for executing SQL"""
    try:
        data = request.get_json()
        sql = data.get('sql', '').strip()
        
        if not sql:
            return jsonify({'success': False, 'error': 'No SQL provided'})
        
        # Log the query
        log_query(sql)
        
        # Execute the query
        result = db.execute(sql)
        
        if isinstance(result, dict) and 'error' in result:
            return jsonify({'success': False, 'error': result['error']})
        
        return jsonify({'success': True, 'result': result})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/tables', methods=['GET'])
def api_tables():
    """Get list of tables"""
    try:
        metadata_dir = 'storage/metadata'
        tables = []
        
        if os.path.exists(metadata_dir):
            for file in os.listdir(metadata_dir):
                if file.endswith('.json'):
                    table_name = file[:-5]
                    with open(os.path.join(metadata_dir, file), 'r') as f:
                        metadata = json.load(f)
                    tables.append({
                        'name': table_name,
                        'columns': metadata['columns'],
                        'row_count': metadata.get('row_count', 0)
                    })
        
        return jsonify({'success': True, 'tables': tables})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/insert/<table_name>', methods=['POST'])
def api_insert(table_name):
    """Insert data into a table via form"""
    try:
        data = request.get_json()
        
        # Build INSERT query
        columns = []
        values = []
        
        for key, value in data.items():
            columns.append(key)
            if isinstance(value, str):
                values.append(f"'{value}'")
            elif value is None:
                values.append('NULL')
            else:
                values.append(str(value))
        
        sql = f"INSERT INTO {table_name} ({', '.join(columns)}) VALUES ({', '.join(values)})"
        
        # Log the query
        log_query(sql)
        
        # Execute the query
        result = db.execute(sql)
        
        if isinstance(result, dict) and 'error' in result:
            return jsonify({'success': False, 'error': result['error']})
        
        return jsonify({'success': True, 'message': f'Inserted into {table_name}'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

def log_query(sql):
    """Log SQL query to file"""
    try:
        log_file = 'storage/query_log.json'
        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'query': sql
        }
        
        if os.path.exists(log_file):
            with open(log_file, 'r') as f:
                log_data = json.load(f)
        else:
            log_data = []
        
        log_data.append(log_entry)
        
        # Keep only last 100 queries
        if len(log_data) > 100:
            log_data = log_data[-100:]
        
        with open(log_file, 'w') as f:
            json.dump(log_data, f, indent=2)
    except:
        pass

# Initialize sample data
def init_sample_data():
    """Initialize sample tables if they don't exist"""
    try:
        # Check if users table exists
        result = db.execute("SELECT 1 FROM users LIMIT 1")
        if isinstance(result, dict) and 'error' in result and 'not exist' in result['error']:
            print("Creating sample tables...")
            
            # Create users table
            db.execute("""
                CREATE TABLE users (
                    user_id INTEGER PRIMARY KEY,
                    username TEXT UNIQUE NOT NULL,
                    email TEXT UNIQUE NOT NULL,
                    full_name TEXT,
                    age INTEGER,
                    is_active BOOLEAN DEFAULT TRUE,
                    created_at DATE DEFAULT CURRENT_DATE
                )
            """)
            
            # Create posts table
            db.execute("""
                CREATE TABLE posts (
                    post_id INTEGER PRIMARY KEY,
                    user_id INTEGER,
                    title TEXT NOT NULL,
                    content TEXT,
                    category TEXT,
                    is_published BOOLEAN DEFAULT FALSE,
                    created_at DATE DEFAULT CURRENT_DATE,
                    FOREIGN KEY (user_id) REFERENCES users(user_id)
                )
            """)
            
            # Create index on posts category
            db.execute("CREATE INDEX idx_category ON posts(category)")
            
            # Insert sample users
            sample_users = [
                "(1, 'john_doe', 'john@example.com', 'John Doe', 30, TRUE, '2024-01-01')",
                "(2, 'jane_smith', 'jane@example.com', 'Jane Smith', 25, TRUE, '2024-01-02')",
                "(3, 'bob_jones', 'bob@example.com', 'Bob Jones', 35, FALSE, '2024-01-03')",
                "(4, 'alice_brown', 'alice@example.com', 'Alice Brown', 28, TRUE, '2024-01-04')"
            ]
            
            for user in sample_users:
                db.execute(f"INSERT INTO users VALUES {user}")
            
            # Insert sample posts
            sample_posts = [
                "(1, 1, 'First Post', 'Hello World!', 'General', TRUE, '2024-01-05')",
                "(2, 1, 'Python Tutorial', 'Learn Python basics...', 'Programming', TRUE, '2024-01-06')",
                "(3, 2, 'Database Design', 'Designing efficient databases...', 'Database', TRUE, '2024-01-07')",
                "(4, 3, 'Web Development', 'Building web apps...', 'Web', FALSE, '2024-01-08')",
                "(5, 4, 'Data Science', 'Introduction to data science...', 'Data', TRUE, '2024-01-09')",
                "(6, 2, 'SQL Basics', 'Learn SQL fundamentals...', 'Database', TRUE, '2024-01-10')"
            ]
            
            for post in sample_posts:
                db.execute(f"INSERT INTO posts VALUES {post}")
            
            print("Sample data created successfully!")
    except Exception as e:
        print(f"Error initializing sample data: {e}")

if __name__ == '__main__':
    # Initialize sample data
    init_sample_data()
    
    # Run the application
    print(f"Starting SimpleRDBMS Web App...")
    print(f"Open http://localhost:5000 in your browser")
    app.run(debug=True, port=5000)