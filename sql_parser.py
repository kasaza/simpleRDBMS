"""
SQL Parser for SimpleRDBMS
Simplified SQL command parsing
"""

import re
from typing import Dict, List, Any, Tuple, Optional

class SQLParser:
    """Simple SQL parser for educational purposes"""
    
    @staticmethod
    def parse(sql: str) -> Dict[str, Any]:
        """Parse SQL command and return command structure"""
        sql = sql.strip()
        if sql.endswith(';'):
            sql = sql[:-1]
        
        sql_upper = sql.upper()
        
        if sql_upper.startswith('CREATE TABLE'):
            return SQLParser._parse_create_table(sql)
        elif sql_upper.startswith('INSERT INTO'):
            return SQLParser._parse_insert(sql)
        elif sql_upper.startswith('SELECT'):
            return SQLParser._parse_select(sql)
        elif sql_upper.startswith('UPDATE'):
            return SQLParser._parse_update(sql)
        elif sql_upper.startswith('DELETE FROM'):
            return SQLParser._parse_delete(sql)
        elif sql_upper.startswith('DROP TABLE'):
            return SQLParser._parse_drop_table(sql)
        elif sql_upper.startswith('CREATE INDEX'):
            return SQLParser._parse_create_index(sql)
        elif sql_upper.startswith('ALTER TABLE'):
            return SQLParser._parse_alter_table(sql)
        else:
            return {'error': f'Unsupported SQL command'}
    
    @staticmethod
    def _parse_create_table(sql: str) -> Dict[str, Any]:
        """Parse CREATE TABLE statement"""
        try:
            pattern = r'CREATE\s+TABLE\s+(\w+)\s*\((.*)\)'
            match = re.match(pattern, sql, re.IGNORECASE | re.DOTALL)
            
            if not match:
                return {'error': 'Invalid CREATE TABLE syntax'}
            
            table_name = match.group(1)
            columns_def = match.group(2).strip()
            
            return {
                'command': 'CREATE_TABLE',
                'table_name': table_name,
                'columns_def': columns_def
            }
        except Exception as e:
            return {'error': f'Parse error: {str(e)}'}
    
    @staticmethod
    def _parse_insert(sql: str) -> Dict[str, Any]:
        """Parse INSERT INTO statement"""
        try:
            pattern = r'INSERT\s+INTO\s+(\w+)\s*(?:\(([^)]+)\))?\s*VALUES\s*\(([^)]+)\)'
            match = re.match(pattern, sql, re.IGNORECASE)
            
            if not match:
                return {'error': 'Invalid INSERT syntax'}
            
            table_name = match.group(1)
            columns_str = match.group(2)
            values_str = match.group(3)
            
            columns = None
            if columns_str:
                columns = [col.strip() for col in columns_str.split(',')]
            
            return {
                'command': 'INSERT',
                'table_name': table_name,
                'columns': columns,
                'values_str': values_str
            }
        except Exception as e:
            return {'error': f'Parse error: {str(e)}'}
    
    @staticmethod
    def _parse_select(sql: str) -> Dict[str, Any]:
        """Parse SELECT statement"""
        try:
            # Check for JOIN
            if ' JOIN ' in sql.upper():
                return SQLParser._parse_select_join(sql)
            
            # Basic SELECT
            pattern = r'SELECT\s+(.*?)\s+FROM\s+(\w+)(?:\s+WHERE\s+(.*?))?(?:\s+ORDER BY\s+(.*?))?(?:\s+LIMIT\s+(\d+))?$'
            match = re.match(pattern, sql, re.IGNORECASE)
            
            if not match:
                return {'error': 'Invalid SELECT syntax'}
            
            columns_str = match.group(1)
            table_name = match.group(2)
            where_clause = match.group(3)
            order_by = match.group(4)
            limit = match.group(5)
            
            columns = []
            if columns_str.strip() == '*':
                columns = ['*']
            else:
                columns = [col.strip() for col in columns_str.split(',')]
            
            return {
                'command': 'SELECT',
                'columns': columns,
                'table_name': table_name,
                'where_clause': where_clause,
                'order_by': order_by,
                'limit': int(limit) if limit else None
            }
        except Exception as e:
            return {'error': f'Parse error: {str(e)}'}
    
    @staticmethod
    def _parse_select_join(sql: str) -> Dict[str, Any]:
        """Parse SELECT with JOIN"""
        try:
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
            
            columns = []
            if columns_str.strip() == '*':
                columns = ['*']
            else:
                columns = [col.strip() for col in columns_str.split(',')]
            
            return {
                'command': 'SELECT_JOIN',
                'columns': columns,
                'table1': table1,
                'join_type': join_type,
                'table2': table2,
                'join_condition': join_condition,
                'where_clause': where_clause
            }
        except Exception as e:
            return {'error': f'Parse error: {str(e)}'}
    
    @staticmethod
    def _parse_update(sql: str) -> Dict[str, Any]:
        """Parse UPDATE statement"""
        try:
            pattern = r'UPDATE\s+(\w+)\s+SET\s+(.*?)(?:\s+WHERE\s+(.*))?$'
            match = re.match(pattern, sql, re.IGNORECASE)
            
            if not match:
                return {'error': 'Invalid UPDATE syntax'}
            
            table_name = match.group(1)
            set_clause = match.group(2)
            where_clause = match.group(3)
            
            # Parse SET clause
            set_items = [item.strip() for item in set_clause.split(',')]
            updates = {}
            for item in set_items:
                if '=' in item:
                    col, value = item.split('=', 1)
                    updates[col.strip()] = value.strip()
            
            return {
                'command': 'UPDATE',
                'table_name': table_name,
                'updates': updates,
                'where_clause': where_clause
            }
        except Exception as e:
            return {'error': f'Parse error: {str(e)}'}
    
    @staticmethod
    def _parse_delete(sql: str) -> Dict[str, Any]:
        """Parse DELETE FROM statement"""
        try:
            pattern = r'DELETE\s+FROM\s+(\w+)(?:\s+WHERE\s+(.*))?$'
            match = re.match(pattern, sql, re.IGNORECASE)
            
            if not match:
                return {'error': 'Invalid DELETE syntax'}
            
            table_name = match.group(1)
            where_clause = match.group(2)
            
            return {
                'command': 'DELETE',
                'table_name': table_name,
                'where_clause': where_clause
            }
        except Exception as e:
            return {'error': f'Parse error: {str(e)}'}
    
    @staticmethod
    def _parse_drop_table(sql: str) -> Dict[str, Any]:
        """Parse DROP TABLE statement"""
        try:
            pattern = r'DROP\s+TABLE\s+(\w+)'
            match = re.match(pattern, sql, re.IGNORECASE)
            
            if not match:
                return {'error': 'Invalid DROP TABLE syntax'}
            
            table_name = match.group(1)
            
            return {
                'command': 'DROP_TABLE',
                'table_name': table_name
            }
        except Exception as e:
            return {'error': f'Parse error: {str(e)}'}
    
    @staticmethod
    def _parse_create_index(sql: str) -> Dict[str, Any]:
        """Parse CREATE INDEX statement"""
        try:
            pattern = r'CREATE\s+INDEX\s+(\w+)\s+ON\s+(\w+)\s*\((\w+)\)'
            match = re.match(pattern, sql, re.IGNORECASE)
            
            if not match:
                return {'error': 'Invalid CREATE INDEX syntax'}
            
            index_name = match.group(1)
            table_name = match.group(2)
            column_name = match.group(3)
            
            return {
                'command': 'CREATE_INDEX',
                'index_name': index_name,
                'table_name': table_name,
                'column_name': column_name
            }
        except Exception as e:
            return {'error': f'Parse error: {str(e)}'}
    
    @staticmethod
    def _parse_alter_table(sql: str) -> Dict[str, Any]:
        """Parse ALTER TABLE statement"""
        try:
            # Only support ADD COLUMN
            pattern = r'ALTER\s+TABLE\s+(\w+)\s+ADD\s+COLUMN\s+(\w+)\s+(\w+)(?:\s+(.*))?'
            match = re.match(pattern, sql, re.IGNORECASE)
            
            if not match:
                return {'error': 'Invalid ALTER TABLE syntax. Only ADD COLUMN is supported'}
            
            table_name = match.group(1)
            column_name = match.group(2)
            column_type = match.group(3)
            constraints = match.group(4)
            
            return {
                'command': 'ALTER_TABLE',
                'table_name': table_name,
                'column_name': column_name,
                'column_type': column_type,
                'constraints': constraints
            }
        except Exception as e:
            return {'error': f'Parse error: {str(e)}'}
    
    @staticmethod
    def tokenize(sql: str) -> List[str]:
        """Tokenize SQL statement"""
        # Simple tokenization for display purposes
        tokens = []
        current = ''
        in_quotes = False
        quote_char = None
        
        for char in sql:
            if char in "'\"" and (not in_quotes or char == quote_char):
                if not in_quotes:
                    in_quotes = True
                    quote_char = char
                    if current:
                        tokens.append(current)
                        current = ''
                else:
                    in_quotes = False
                    tokens.append(f'{quote_char}{current}{quote_char}')
                    current = ''
            elif char.isspace() and not in_quotes:
                if current:
                    tokens.append(current)
                    current = ''
            elif char in ',;()=' and not in_quotes:
                if current:
                    tokens.append(current)
                tokens.append(char)
                current = ''
            else:
                current += char
        
        if current:
            tokens.append(current)
        
        return tokens