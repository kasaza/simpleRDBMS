"""
SimpleRDBMS Database Engine
Core database functionality implementation
"""

import json
import os
import re
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple
import csv

class SimpleRDBMS:
    def __init__(self, database_name: str = 'default'):
        self.database_name = database_name
        self.storage_dir = 'storage'
        self.tables_dir = os.path.join(self.storage_dir, 'tables')
        self.metadata_dir = os.path.join(self.storage_dir, 'metadata')
        self.indexes_dir = os.path.join(self.storage_dir, 'indexes')
        
        # Create directories if they don't exist
        os.makedirs(self.tables_dir, exist_ok=True)
        os.makedirs(self.metadata_dir, exist_ok=True)
        os.makedirs(self.indexes_dir, exist_ok=True)
        
        # Cache for loaded tables
        self.table_cache = {}
    
    def execute(self, sql: str) -> Dict[str, Any]:
        """Execute SQL command"""
        try:
            sql = sql.strip()
            
            # Remove trailing semicolon if present
            if sql.endswith(';'):
                sql = sql[:-1]
            
            # Parse and execute based on command type
            sql_upper = sql.upper()
            
            if sql_upper.startswith('CREATE TABLE'):
                return self._create_table(sql)
            elif sql_upper.startswith('INSERT INTO'):
                return self._insert(sql)
            elif sql_upper.startswith('SELECT'):
                return self._select(sql)
            elif sql_upper.startswith('UPDATE'):
                return self._update(sql)
            elif sql_upper.startswith('DELETE FROM'):
                return self._delete(sql)
            elif sql_upper.startswith('DROP TABLE'):
                return self._drop_table(sql)
            elif sql_upper.startswith('CREATE INDEX'):
                return self._create_index(sql)
            elif sql_upper.startswith('ALTER TABLE'):
                return self._alter_table(sql)
            else:
                return {'error': f'Unsupported SQL command: {sql}'}
                
        except Exception as e:
            return {'error': f'Execution error: {str(e)}'}
    
    def _create_table(self, sql: str) -> Dict[str, Any]:
        """CREATE TABLE implementation"""
        try:
            # Parse CREATE TABLE statement
            pattern = r'CREATE TABLE (\w+)\s*\((.*)\)'
            match = re.match(pattern, sql, re.IGNORECASE | re.DOTALL)
            
            if not match:
                return {'error': 'Invalid CREATE TABLE syntax'}
            
            table_name = match.group(1)
            columns_def = match.group(2).strip()
            
            # Parse column definitions
            columns = []
            primary_key = None
            unique_constraints = []
            foreign_keys = []
            
            # Split by commas, but handle nested parentheses
            col_defs = []
            current = ''
            paren_depth = 0
            
            for char in columns_def:
                if char == '(':
                    paren_depth += 1
                elif char == ')':
                    paren_depth -= 1
                elif char == ',' and paren_depth == 0:
                    col_defs.append(current.strip())
                    current = ''
                    continue
                current += char
            
            if current:
                col_defs.append(current.strip())
            
            for col_def in col_defs:
                col_def = col_def.strip()
                
                # Check for constraints
                if col_def.upper().startswith('PRIMARY KEY'):
                    parts = col_def.split()
                    if len(parts) >= 3:
                        primary_key = parts[2].strip('()')
                elif col_def.upper().startswith('UNIQUE'):
                    parts = col_def.split()
                    if len(parts) >= 2:
                        unique_constraints.append(parts[1].strip('()'))
                elif col_def.upper().startswith('FOREIGN KEY'):
                    # Simple foreign key parsing
                    fk_match = re.match(r'FOREIGN KEY\s*\((\w+)\)\s*REFERENCES\s*(\w+)\((\w+)\)', 
                                       col_def, re.IGNORECASE)
                    if fk_match:
                        foreign_keys.append({
                            'column': fk_match.group(1),
                            'ref_table': fk_match.group(2),
                            'ref_column': fk_match.group(3)
                        })
                else:
                    # Regular column definition
                    parts = col_def.split()
                    if len(parts) >= 2:
                        col_name = parts[0]
                        col_type = parts[1].upper()
                        
                        # Parse constraints
                        constraints = []
                        if 'NOT NULL' in col_def.upper():
                            constraints.append('NOT_NULL')
                        if 'DEFAULT' in col_def.upper():
                            # Extract default value
                            default_match = re.search(r'DEFAULT\s+([^,]+)', col_def, re.IGNORECASE)
                            if default_match:
                                default_value = default_match.group(1).strip()
                                if default_value.upper() == 'CURRENT_DATE':
                                    default_value = datetime.now().date().isoformat()
                                constraints.append(f'DEFAULT:{default_value}')
                        
                        columns.append({
                            'name': col_name,
                            'type': col_type,
                            'constraints': constraints
                        })
            
            # Create table metadata
            metadata = {
                'table_name': table_name,
                'columns': columns,
                'primary_key': primary_key,
                'unique_constraints': unique_constraints,
                'foreign_keys': foreign_keys,
                'row_count': 0,
                'created_at': datetime.now().isoformat()
            }
            
            # Save metadata
            metadata_file = os.path.join(self.metadata_dir, f'{table_name}.json')
            with open(metadata_file, 'w') as f:
                json.dump(metadata, f, indent=2)
            
            # Create empty table data file
            table_file = os.path.join(self.tables_dir, f'{table_name}.json')
            with open(table_file, 'w') as f:
                json.dump([], f)
            
            # Clear cache
            if table_name in self.table_cache:
                del self.table_cache[table_name]
            
            return {'message': f'Table {table_name} created successfully'}
            
        except Exception as e:
            return {'error': f'CREATE TABLE error: {str(e)}'}
    
    def _insert(self, sql: str) -> Dict[str, Any]:
        """INSERT INTO implementation"""
        try:
            # Parse INSERT statement
            pattern = r'INSERT INTO (\w+)\s*(?:\(([^)]+)\))?\s*VALUES\s*\(([^)]+)\)'
            match = re.match(pattern, sql, re.IGNORECASE)
            
            if not match:
                return {'error': 'Invalid INSERT syntax'}
            
            table_name = match.group(1)
            columns_str = match.group(2)
            values_str = match.group(3)
            
            # Load table metadata
            metadata = self._load_metadata(table_name)
            if not metadata:
                return {'error': f'Table {table_name} does not exist'}
            
            # Parse values
            values = self._parse_values(values_str)
            
            # Parse columns if specified
            if columns_str:
                columns = [col.strip() for col in columns_str.split(',')]
                # Check if all columns exist
                existing_cols = [col['name'] for col in metadata['columns']]
                for col in columns:
                    if col not in existing_cols:
                        return {'error': f'Column {col} does not exist'}
            else:
                # Use all columns in order
                columns = [col['name'] for col in metadata['columns']]
            
            # Validate number of values matches columns
            if len(values) != len(columns):
                return {'error': f'Number of values ({len(values)}) does not match number of columns ({len(columns)})'}
            
            # Load existing data
            table_data = self._load_table_data(table_name)
            
            # Create row dictionary
            row = {}
            for i, col in enumerate(columns):
                row[col] = values[i]
            
            # Fill missing columns with NULL or defaults
            for col_meta in metadata['columns']:
                col_name = col_meta['name']
                if col_name not in row:
                    # Check for default value
                    default_value = None
                    for constraint in col_meta.get('constraints', []):
                        if constraint.startswith('DEFAULT:'):
                            default_value = constraint.split(':', 1)[1]
                            break
                    
                    if 'NOT_NULL' in col_meta.get('constraints', []) and default_value is None:
                        return {'error': f'Column {col_name} cannot be NULL'}
                    
                    row[col_name] = default_value
            
            # Validate data types
            for col_meta in metadata['columns']:
                col_name = col_meta['name']
                col_type = col_meta['type']
                value = row[col_name]
                
                if value is not None:
                    try:
                        if col_type == 'INTEGER':
                            row[col_name] = int(value)
                        elif col_type == 'REAL':
                            row[col_name] = float(value)
                        elif col_type == 'BOOLEAN':
                            if isinstance(value, str):
                                if value.upper() in ['TRUE', '1', 'YES']:
                                    row[col_name] = True
                                elif value.upper() in ['FALSE', '0', 'NO']:
                                    row[col_name] = False
                                else:
                                    return {'error': f'Invalid boolean value for column {col_name}'}
                            else:
                                row[col_name] = bool(value)
                        elif col_type == 'DATE':
                            # Keep as string, validate format
                            if not re.match(r'\d{4}-\d{2}-\d{2}', str(value)):
                                return {'error': f'Invalid date format for column {col_name}. Use YYYY-MM-DD'}
                    except ValueError:
                        return {'error': f'Invalid {col_type} value for column {col_name}'}
            
            # Check primary key constraint
            if metadata['primary_key']:
                pk_col = metadata['primary_key']
                pk_value = row[pk_col]
                
                # Check for duplicate primary key
                for existing_row in table_data:
                    if str(existing_row.get(pk_col)) == str(pk_value):
                        return {'error': f'Duplicate primary key value: {pk_value}'}
            
            # Check unique constraints
            for unique_col in metadata['unique_constraints']:
                unique_value = row[unique_col]
                if unique_value is not None:
                    for existing_row in table_data:
                        if str(existing_row.get(unique_col)) == str(unique_value):
                            return {'error': f'Duplicate unique value for column {unique_col}: {unique_value}'}
            
            # Check foreign key constraints
            for fk in metadata['foreign_keys']:
                fk_col = fk['column']
                fk_value = row[fk_col]
                
                if fk_value is not None:
                    ref_table = fk['ref_table']
                    ref_data = self._load_table_data(ref_table)
                    
                    # Find referenced column
                    ref_metadata = self._load_metadata(ref_table)
                    if not ref_metadata:
                        return {'error': f'Referenced table {ref_table} does not exist'}
                    
                    ref_col = fk['ref_column']
                    
                    # Check if value exists in referenced table
                    found = False
                    for ref_row in ref_data:
                        if str(ref_row.get(ref_col)) == str(fk_value):
                            found = True
                            break
                    
                    if not found:
                        return {'error': f'Foreign key constraint violated: {fk_value} not found in {ref_table}.{ref_col}'}
            
            # Add row to table
            table_data.append(row)
            
            # Save updated data
            self._save_table_data(table_name, table_data)
            
            # Update metadata row count
            metadata['row_count'] = len(table_data)
            self._save_metadata(table_name, metadata)
            
            # Update indexes if they exist
            self._update_indexes(table_name, row, 'INSERT')
            
            return {
                'message': f'1 row inserted into {table_name}',
                'affected': 1
            }
            
        except Exception as e:
            return {'error': f'INSERT error: {str(e)}'}
    
    def _select(self, sql: str) -> Dict[str, Any]:
        """SELECT implementation"""
        try:
            # Parse SELECT statement (simplified)
            sql_upper = sql.upper()
            
            # Check for JOIN
            if ' JOIN ' in sql_upper:
                return self._select_with_join(sql)
            
            # Parse basic SELECT
            pattern = r'SELECT\s+(.*?)\s+FROM\s+(\w+)(?:\s+WHERE\s+(.*?))?(?:\s+ORDER BY\s+(.*?))?(?:\s+LIMIT\s+(\d+))?$'
            match = re.match(pattern, sql, re.IGNORECASE)
            
            if not match:
                return {'error': 'Invalid SELECT syntax'}
            
            columns_str = match.group(1)
            table_name = match.group(2)
            where_clause = match.group(3)
            order_by = match.group(4)
            limit = match.group(5)
            
            # Load table data
            table_data = self._load_table_data(table_name)
            if table_data is None:
                return {'error': f'Table {table_name} does not exist'}
            
            # Load metadata for column info
            metadata = self._load_metadata(table_name)
            if not metadata:
                return {'error': f'Metadata for table {table_name} not found'}
            
            # Parse columns
            if columns_str.strip() == '*':
                columns = [col['name'] for col in metadata['columns']]
            else:
                columns = [col.strip() for col in columns_str.split(',')]
                # Validate columns exist
                existing_cols = [col['name'] for col in metadata['columns']]
                for col in columns:
                    if col not in existing_cols and col != '*':
                        return {'error': f'Column {col} does not exist'}
            
            # Apply WHERE clause if present
            if where_clause:
                filtered_data = []
                for row in table_data:
                    if self._evaluate_where(row, where_clause):
                        filtered_data.append(row)
                table_data = filtered_data
            
            # Apply ORDER BY if present
            if order_by:
                order_parts = order_by.split()
                order_column = order_parts[0]
                order_dir = 'ASC'
                if len(order_parts) > 1:
                    order_dir = order_parts[1].upper()
                
                def sort_key(row):
                    value = row.get(order_column)
                    if value is None:
                        return ''
                    return str(value).lower()
                
                table_data.sort(key=sort_key, reverse=(order_dir == 'DESC'))
            
            # Apply LIMIT if present
            if limit:
                limit = int(limit)
                table_data = table_data[:limit]
            
            # Select only requested columns
            result_rows = []
            for row in table_data:
                result_row = {}
                for col in columns:
                    if col in row:
                        result_row[col] = row[col]
                result_rows.append(result_row)
            
            return {
                'columns': columns,
                'rows': result_rows,
                'row_count': len(result_rows)
            }
            
        except Exception as e:
            return {'error': f'SELECT error: {str(e)}'}
    
    def _select_with_join(self, sql: str) -> Dict[str, Any]:
        """SELECT with JOIN implementation"""
        try:
            # Parse JOIN query (simplified)
            # Pattern: SELECT ... FROM table1 JOIN table2 ON condition
            pattern = r'SELECT\s+(.*?)\s+FROM\s+(\w+)\s+(INNER|LEFT|RIGHT)?\s+JOIN\s+(\w+)\s+ON\s+(.*?)(?:\s+WHERE\s+(.*?))?$'
            match = re.match(pattern, sql, re.IGNORECASE)
            
            if not match:
                return {'error': 'Invalid JOIN syntax'}
            
            columns_str = match.group(1)
            table1 = match.group(2)
            join_type = (match.group(3) or 'INNER').upper()
            table2 = match.group(4)
            join_condition = match.group(5)
            where_clause = match.group(6)
            
            # Load both tables
            table1_data = self._load_table_data(table1)
            table2_data = self._load_table_data(table2)
            
            if table1_data is None:
                return {'error': f'Table {table1} does not exist'}
            if table2_data is None:
                return {'error': f'Table {table2} does not exist'}
            
            # Parse join condition (simple: table1.column = table2.column)
            cond_parts = join_condition.split('=')
            if len(cond_parts) != 2:
                return {'error': 'Invalid join condition'}
            
            left_cond = cond_parts[0].strip()
            right_cond = cond_parts[1].strip()
            
            left_table, left_col = left_cond.split('.')
            right_table, right_col = right_cond.split('.')
            
            # Parse columns
            if columns_str.strip() == '*':
                # Get all columns from both tables
                t1_meta = self._load_metadata(table1)
                t2_meta = self._load_metadata(table2)
                columns = []
                for col in t1_meta['columns']:
                    columns.append(f"{table1}.{col['name']}")
                for col in t2_meta['columns']:
                    columns.append(f"{table2}.{col['name']}")
            else:
                columns = [col.strip() for col in columns_str.split(',')]
            
            # Perform join
            result_rows = []
            
            for row1 in table1_data:
                matched = False
                for row2 in table2_data:
                    if str(row1.get(left_col, '')) == str(row2.get(right_col, '')):
                        matched = True
                        # Combine rows
                        combined_row = {}
                        for col in columns:
                            if '.' in col:
                                table_part, col_part = col.split('.')
                                if table_part == table1:
                                    combined_row[col] = row1.get(col_part)
                                elif table_part == table2:
                                    combined_row[col] = row2.get(col_part)
                            else:
                                # Try to find column in either table
                                if col in row1:
                                    combined_row[col] = row1[col]
                                elif col in row2:
                                    combined_row[col] = row2[col]
                        
                        # Apply WHERE clause if present
                        if not where_clause or self._evaluate_where(combined_row, where_clause):
                            result_rows.append(combined_row)
                
                # For LEFT JOIN, include row1 even if no match (with NULLs for table2)
                if join_type == 'LEFT' and not matched:
                    combined_row = {}
                    for col in columns:
                        if '.' in col:
                            table_part, col_part = col.split('.')
                            if table_part == table1:
                                combined_row[col] = row1.get(col_part)
                            elif table_part == table2:
                                combined_row[col] = None
                        else:
                            if col in row1:
                                combined_row[col] = row1[col]
                            else:
                                combined_row[col] = None
                    
                    if not where_clause or self._evaluate_where(combined_row, where_clause):
                        result_rows.append(combined_row)
            
            return {
                'columns': columns,
                'rows': result_rows,
                'row_count': len(result_rows)
            }
            
        except Exception as e:
            return {'error': f'JOIN error: {str(e)}'}
    
    def _update(self, sql: str) -> Dict[str, Any]:
        """UPDATE implementation"""
        try:
            # Parse UPDATE statement
            pattern = r'UPDATE (\w+)\s+SET\s+(.*?)(?:\s+WHERE\s+(.*))?$'
            match = re.match(pattern, sql, re.IGNORECASE)
            
            if not match:
                return {'error': 'Invalid UPDATE syntax'}
            
            table_name = match.group(1)
            set_clause = match.group(2)
            where_clause = match.group(3)
            
            # Load table data
            table_data = self._load_table_data(table_name)
            if table_data is None:
                return {'error': f'Table {table_name} does not exist'}
            
            # Parse SET clause
            updates = {}
            set_items = [item.strip() for item in set_clause.split(',')]
            for item in set_items:
                if '=' in item:
                    col, value = item.split('=', 1)
                    col = col.strip()
                    value = value.strip()
                    
                    # Parse value
                    parsed_value = self._parse_single_value(value)
                    updates[col] = parsed_value
            
            # Apply updates
            updated_count = 0
            for i, row in enumerate(table_data):
                if not where_clause or self._evaluate_where(row, where_clause):
                    # Update the row
                    for col, value in updates.items():
                        table_data[i][col] = value
                    updated_count += 1
            
            # Save updated data
            if updated_count > 0:
                self._save_table_data(table_name, table_data)
                
                # Update metadata
                metadata = self._load_metadata(table_name)
                if metadata:
                    metadata['row_count'] = len(table_data)
                    self._save_metadata(table_name, metadata)
            
            return {
                'message': f'{updated_count} row(s) updated in {table_name}',
                'affected': updated_count
            }
            
        except Exception as e:
            return {'error': f'UPDATE error: {str(e)}'}
    
    def _delete(self, sql: str) -> Dict[str, Any]:
        """DELETE FROM implementation"""
        try:
            # Parse DELETE statement
            pattern = r'DELETE FROM (\w+)(?:\s+WHERE\s+(.*))?$'
            match = re.match(pattern, sql, re.IGNORECASE)
            
            if not match:
                return {'error': 'Invalid DELETE syntax'}
            
            table_name = match.group(1)
            where_clause = match.group(2)
            
            # Load table data
            table_data = self._load_table_data(table_name)
            if table_data is None:
                return {'error': f'Table {table_name} does not exist'}
            
            # Apply WHERE clause
            if where_clause:
                # Filter rows to keep (opposite of WHERE)
                new_data = []
                deleted_count = 0
                for row in table_data:
                    if self._evaluate_where(row, where_clause):
                        deleted_count += 1
                    else:
                        new_data.append(row)
                table_data = new_data
            else:
                # Delete all rows
                deleted_count = len(table_data)
                table_data = []
            
            # Save updated data
            self._save_table_data(table_name, table_data)
            
            # Update metadata
            metadata = self._load_metadata(table_name)
            if metadata:
                metadata['row_count'] = len(table_data)
                self._save_metadata(table_name, metadata)
            
            return {
                'message': f'{deleted_count} row(s) deleted from {table_name}',
                'affected': deleted_count
            }
            
        except Exception as e:
            return {'error': f'DELETE error: {str(e)}'}
    
    def _drop_table(self, sql: str) -> Dict[str, Any]:
        """DROP TABLE implementation"""
        try:
            # Parse DROP TABLE statement
            pattern = r'DROP TABLE (\w+)'
            match = re.match(pattern, sql, re.IGNORECASE)
            
            if not match:
                return {'error': 'Invalid DROP TABLE syntax'}
            
            table_name = match.group(1)
            
            # Remove table files
            table_file = os.path.join(self.tables_dir, f'{table_name}.json')
            metadata_file = os.path.join(self.metadata_dir, f'{table_name}.json')
            
            if os.path.exists(table_file):
                os.remove(table_file)
            if os.path.exists(metadata_file):
                os.remove(metadata_file)
            
            # Remove index files
            index_pattern = os.path.join(self.indexes_dir, f'{table_name}_*.json')
            import glob
            for index_file in glob.glob(index_pattern):
                os.remove(index_file)
            
            # Clear cache
            if table_name in self.table_cache:
                del self.table_cache[table_name]
            
            return {'message': f'Table {table_name} dropped successfully'}
            
        except Exception as e:
            return {'error': f'DROP TABLE error: {str(e)}'}
    
    def _create_index(self, sql: str) -> Dict[str, Any]:
        """CREATE INDEX implementation"""
        try:
            # Parse CREATE INDEX statement
            pattern = r'CREATE INDEX (\w+)\s+ON\s+(\w+)\s*\((\w+)\)'
            match = re.match(pattern, sql, re.IGNORECASE)
            
            if not match:
                return {'error': 'Invalid CREATE INDEX syntax'}
            
            index_name = match.group(1)
            table_name = match.group(2)
            column_name = match.group(3)
            
            # Load table data
            table_data = self._load_table_data(table_name)
            if table_data is None:
                return {'error': f'Table {table_name} does not exist'}
            
            # Create index (simple hash index)
            index = {}
            for i, row in enumerate(table_data):
                value = row.get(column_name)
                if value is not None:
                    key = str(value)
                    if key not in index:
                        index[key] = []
                    index[key].append(i)
            
            # Save index
            index_file = os.path.join(self.indexes_dir, f'{table_name}_{index_name}.json')
            with open(index_file, 'w') as f:
                json.dump(index, f)
            
            return {'message': f'Index {index_name} created on {table_name}({column_name})'}
            
        except Exception as e:
            return {'error': f'CREATE INDEX error: {str(e)}'}
    
    def _alter_table(self, sql: str) -> Dict[str, Any]:
        """ALTER TABLE implementation (simplified)"""
        try:
            # Parse ALTER TABLE ADD COLUMN
            pattern = r'ALTER TABLE (\w+)\s+ADD COLUMN\s+(\w+)\s+(\w+)(?:\s+(.*))?'
            match = re.match(pattern, sql, re.IGNORECASE)
            
            if not match:
                return {'error': 'Invalid ALTER TABLE syntax. Only ADD COLUMN is supported'}
            
            table_name = match.group(1)
            column_name = match.group(2)
            column_type = match.group(3).upper()
            constraints_str = match.group(4)
            
            # Load metadata
            metadata = self._load_metadata(table_name)
            if not metadata:
                return {'error': f'Table {table_name} does not exist'}
            
            # Check if column already exists
            existing_cols = [col['name'] for col in metadata['columns']]
            if column_name in existing_cols:
                return {'error': f'Column {column_name} already exists'}
            
            # Parse constraints
            constraints = []
            if constraints_str:
                if 'NOT NULL' in constraints_str.upper():
                    constraints.append('NOT_NULL')
                if 'DEFAULT' in constraints_str.upper():
                    default_match = re.search(r'DEFAULT\s+([^\s]+)', constraints_str, re.IGNORECASE)
                    if default_match:
                        default_value = default_match.group(1)
                        constraints.append(f'DEFAULT:{default_value}')
            
            # Add new column to metadata
            metadata['columns'].append({
                'name': column_name,
                'type': column_type,
                'constraints': constraints
            })
            
            # Load table data and add new column to each row
            table_data = self._load_table_data(table_name)
            for row in table_data:
                # Set default value or NULL
                default_value = None
                for constraint in constraints:
                    if constraint.startswith('DEFAULT:'):
                        default_value = constraint.split(':', 1)[1]
                        break
                
                # Convert default value based on type
                if default_value is not None:
                    try:
                        if column_type == 'INTEGER':
                            default_value = int(default_value)
                        elif column_type == 'REAL':
                            default_value = float(default_value)
                        elif column_type == 'BOOLEAN':
                            if default_value.upper() in ['TRUE', '1', 'YES']:
                                default_value = True
                            else:
                                default_value = False
                    except:
                        default_value = None
                
                row[column_name] = default_value
            
            # Save updated metadata and data
            self._save_metadata(table_name, metadata)
            self._save_table_data(table_name, table_data)
            
            return {'message': f'Column {column_name} added to {table_name}'}
            
        except Exception as e:
            return {'error': f'ALTER TABLE error: {str(e)}'}
    
    # Helper methods
    def _load_metadata(self, table_name: str) -> Optional[Dict]:
        """Load table metadata"""
        metadata_file = os.path.join(self.metadata_dir, f'{table_name}.json')
        if not os.path.exists(metadata_file):
            return None
        
        try:
            with open(metadata_file, 'r') as f:
                return json.load(f)
        except:
            return None
    
    def _save_metadata(self, table_name: str, metadata: Dict) -> None:
        """Save table metadata"""
        metadata_file = os.path.join(self.metadata_dir, f'{table_name}.json')
        with open(metadata_file, 'w') as f:
            json.dump(metadata, f, indent=2)
    
    def _load_table_data(self, table_name: str) -> List[Dict]:
        """Load table data from file or cache"""
        if table_name in self.table_cache:
            return self.table_cache[table_name]
        
        table_file = os.path.join(self.tables_dir, f'{table_name}.json')
        if not os.path.exists(table_file):
            return None
        
        try:
            with open(table_file, 'r') as f:
                data = json.load(f)
                self.table_cache[table_name] = data
                return data
        except:
            return []
    
    def _save_table_data(self, table_name: str, data: List[Dict]) -> None:
        """Save table data to file"""
        table_file = os.path.join(self.tables_dir, f'{table_name}.json')
        with open(table_file, 'w') as f:
            json.dump(data, f, indent=2)
        
        # Update cache
        self.table_cache[table_name] = data
    
    def _parse_values(self, values_str: str) -> List[Any]:
        """Parse SQL VALUES clause"""
        values = []
        current = ''
        in_quotes = False
        quote_char = None
        
        for char in values_str:
            if char in "'\"" and (not in_quotes or char == quote_char):
                if not in_quotes:
                    in_quotes = True
                    quote_char = char
                else:
                    in_quotes = False
                current += char
            elif char == ',' and not in_quotes:
                values.append(current.strip())
                current = ''
            else:
                current += char
        
        if current:
            values.append(current.strip())
        
        # Parse individual values
        parsed_values = []
        for val in values:
            parsed_values.append(self._parse_single_value(val))
        
        return parsed_values
    
    def _parse_single_value(self, value: str) -> Any:
        """Parse a single SQL value"""
        value = value.strip()
        
        # NULL
        if value.upper() == 'NULL':
            return None
        
        # String (quoted)
        if (value.startswith("'") and value.endswith("'")) or \
           (value.startswith('"') and value.endswith('"')):
            return value[1:-1]
        
        # Boolean
        if value.upper() in ['TRUE', 'FALSE']:
            return value.upper() == 'TRUE'
        
        # Number
        try:
            if '.' in value:
                return float(value)
            else:
                return int(value)
        except ValueError:
            # Return as string
            return value
    
    def _evaluate_where(self, row: Dict, where_clause: str) -> bool:
        """Evaluate WHERE clause condition"""
        try:
            # Simple WHERE clause evaluation
            # Support: column = value, column != value, column > value, etc.
            
            # Remove parentheses if present
            where_clause = where_clause.strip()
            if where_clause.startswith('(') and where_clause.endswith(')'):
                where_clause = where_clause[1:-1]
            
            # Check for AND/OR (simplified)
            if ' AND ' in where_clause.upper():
                parts = re.split(r'\s+AND\s+', where_clause, flags=re.IGNORECASE)
                return all(self._evaluate_where(row, part) for part in parts)
            
            if ' OR ' in where_clause.upper():
                parts = re.split(r'\s+OR\s+', where_clause, flags=re.IGNORECASE)
                return any(self._evaluate_where(row, part) for part in parts)
            
            # Check for comparison operators
            operators = ['!=', '>=', '<=', '=', '>', '<', ' LIKE ', ' IN ']
            
            for op in operators:
                if op in where_clause:
                    if op == ' LIKE ':
                        parts = where_clause.split(' LIKE ')
                        if len(parts) != 2:
                            return False
                        
                        col = parts[0].strip()
                        pattern = parts[1].strip().strip("'")
                        
                        value = str(row.get(col, ''))
                        # Simple LIKE pattern matching (only % wildcard)
                        pattern = pattern.replace('%', '.*')
                        import re as regex
                        return bool(regex.match(pattern, value, regex.IGNORECASE))
                    
                    elif op == ' IN ':
                        parts = where_clause.split(' IN ')
                        if len(parts) != 2:
                            return False
                        
                        col = parts[0].strip()
                        values_str = parts[1].strip()
                        
                        if not values_str.startswith('(') or not values_str.endswith(')'):
                            return False
                        
                        values_list = values_str[1:-1].split(',')
                        values_list = [v.strip().strip("'") for v in values_list]
                        
                        value = str(row.get(col, ''))
                        return value in values_list
                    
                    else:
                        parts = where_clause.split(op)
                        if len(parts) != 2:
                            return False
                        
                        col = parts[0].strip()
                        expected = parts[1].strip()
                        
                        # Parse expected value
                        expected_value = self._parse_single_value(expected)
                        actual_value = row.get(col)
                        
                        # Handle NULL comparisons
                        if expected_value is None:
                            if op == '=':
                                return actual_value is None
                            elif op == '!=':
                                return actual_value is not None
                            else:
                                return False
                        
                        if actual_value is None:
                            return False
                        
                        # Perform comparison
                        if op == '=':
                            return str(actual_value) == str(expected_value)
                        elif op == '!=':
                            return str(actual_value) != str(expected_value)
                        elif op == '>':
                            try:
                                return float(actual_value) > float(expected_value)
                            except:
                                return str(actual_value) > str(expected_value)
                        elif op == '<':
                            try:
                                return float(actual_value) < float(expected_value)
                            except:
                                return str(actual_value) < str(expected_value)
                        elif op == '>=':
                            try:
                                return float(actual_value) >= float(expected_value)
                            except:
                                return str(actual_value) >= str(expected_value)
                        elif op == '<=':
                            try:
                                return float(actual_value) <= float(expected_value)
                            except:
                                return str(actual_value) <= str(expected_value)
            
            # Default: check if column equals value (without explicit operator)
            if '=' in where_clause:
                return self._evaluate_where(row, where_clause)
            
            # If no operator found, assume it's a boolean expression
            # Check if column value is truthy
            col = where_clause.strip()
            value = row.get(col)
            if isinstance(value, bool):
                return value
            elif isinstance(value, (int, float)):
                return value != 0
            elif isinstance(value, str):
                return value.upper() in ['TRUE', '1', 'YES']
            else:
                return bool(value)
                
        except Exception as e:
            print(f"WHERE evaluation error: {e}")
            return False
    
    def _update_indexes(self, table_name: str, row: Dict, operation: str) -> None:
        """Update indexes for a table"""
        try:
            index_files = [f for f in os.listdir(self.indexes_dir) 
                         if f.startswith(f'{table_name}_') and f.endswith('.json')]
            
            for index_file in index_files:
                index_path = os.path.join(self.indexes_dir, index_file)
                with open(index_path, 'r') as f:
                    index = json.load(f)
                
                # Extract column name from index filename
                col_name = index_file[len(table_name)+1:-5]  # Remove table_ prefix and .json suffix
                
                if operation == 'INSERT':
                    value = row.get(col_name)
                    if value is not None:
                        key = str(value)
                        if key not in index:
                            index[key] = []
                        # Add row index (we don't have it here, so this is simplified)
                        # In a real implementation, you'd track row positions
                
                # Save updated index
                with open(index_path, 'w') as f:
                    json.dump(index, f)
        except:
            pass
    
    def export_table(self, table_name: str, format: str = 'json') -> Optional[str]:
        """Export table data to specified format"""
        try:
            data = self._load_table_data(table_name)
            if data is None:
                return None
            
            if format == 'json':
                return json.dumps(data, indent=2)
            elif format == 'csv':
                if not data:
                    return ''
                
                # Get all column names
                columns = set()
                for row in data:
                    columns.update(row.keys())
                columns = list(columns)
                
                import io
                output = io.StringIO()
                writer = csv.DictWriter(output, fieldnames=columns)
                writer.writeheader()
                writer.writerows(data)
                
                return output.getvalue()
            else:
                return None
        except:
            return None