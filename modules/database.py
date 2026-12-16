import sqlite3
import re
import time
import pandas as pd


def prepare_sql_dataframe(df):
    data = df.copy()
    used = set()
    names = []
    for column in data.columns:
        name = re.sub(r'[^a-z0-9_]+', '_', str(column).strip().lower()).strip('_') or 'column'
        if name[0].isdigit():
            name = 'col_' + name
        base, counter = name, 2
        while name in used:
            name = f'{base}_{counter}'
            counter += 1
        used.add(name)
        names.append(name)
    data.columns = names
    return data


def create_connection(df):
    connection = sqlite3.connect(':memory:')
    try:
        prepare_sql_dataframe(df).to_sql('dataset', connection, if_exists='replace', index=False)
        connection.execute('CREATE VIEW superstore AS SELECT * FROM dataset')
        return connection
    except Exception:
        connection.close()
        raise


def execute_query(df, query):
    query = query.strip()
    if not re.match(r'^(SELECT|WITH)\b', query, flags=re.IGNORECASE):
        raise ValueError('Only SELECT and read-only WITH queries are allowed.')
    connection = create_connection(df)
    try:
        connection.execute('PRAGMA query_only = ON')
        allowed = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION, sqlite3.SQLITE_RECURSIVE}
        def authorize(action, arg1, arg2, database, source):
            if action not in allowed or (action == sqlite3.SQLITE_FUNCTION and str(arg2).lower() == 'load_extension'):
                return sqlite3.SQLITE_DENY
            return sqlite3.SQLITE_OK
        connection.set_authorizer(authorize)
        deadline = time.monotonic() + 5
        connection.set_progress_handler(lambda: int(time.monotonic() > deadline), 1000)
        cursor = connection.execute(query)
        if cursor.description is None:
            raise ValueError('Query must return a result table.')
        rows = cursor.fetchmany(10001)
        result = pd.DataFrame(rows[:10000], columns=[item[0] for item in cursor.description])
        result.attrs['truncated'] = len(rows) > 10000
        return result
    finally:
        connection.close()


def get_database_schema(df):
    connection = create_connection(df)
    try:
        schema = pd.read_sql_query('PRAGMA table_info(dataset)', connection)
        return schema[['name', 'type']].rename(columns={'name': 'Column', 'type': 'SQL Data Type'})
    finally:
        connection.close()
