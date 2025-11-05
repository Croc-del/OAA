import re
import sys


database_store = {}
ERROR_SYNTAX = "Command syntax error"
ERROR_TABLE_EXISTS = "Error: Table with this name already exists"
ERROR_TABLE_NOT_FOUND = "Error: Table does not exist"
ERROR_INVALID_VALUE_COUNT = "INSERT error: Invalid number of values"
ERROR_COLUMN_NOT_FOUND = "Error: Column not found"

# ====================
#  input/output       |
# ====================


def read_full_command():
    """
    read a command until it encounters a ; ignoring comments after it
    """
    command = ""
    while True:
        try:
            line = input()
            if ";" in line:
                command += line.split(";")[0]
                break
            command += line + " "
        except EOFError:
            return command.strip()
        except Exception:
            return command.strip()
    return command.strip()


def print_table(data, columns):
    """
    data in ASCII table
    """

    if not columns:
        print("(Empty table)")
        return

    col_widths = [len(col) for col in columns]
    for row in data:
        for i, val in enumerate(row):
            col_widths[i] = max(col_widths[i], len(val))

    col_widths = [w + 2 for w in col_widths]

    separator = "+" + "+".join("-" * (w) for w in col_widths) + "+"

    print(separator)

    header = "|"
    for i, col in enumerate(columns):
        padding = col_widths[i] - len(col)
        header += f"{' ' * (padding // 2)}{col}{' ' * (padding - padding // 2)}|"
    print(header)

    print(separator)

    for row in data:
        row_str = "|"
        for i, val in enumerate(row):
            padding = col_widths[i] - len(val)
            row_str += f" {val}{' ' * (padding - 1)}|"
        print(row_str)

    print(separator)

# ----------------------------
# alg sort and filter data  |
# ----------------------------


def sort_data(data, table_columns, order_by_clause: str):
    sort_defs = [s.strip() for s in order_by_clause.split(',')]
    sort_keys = []

    for definition in sort_defs:
        parts = definition.split()
        col_name = parts[0].strip()
        direction = parts[1].strip().upper() if len(parts) > 1 else "ASC"

        if col_name not in table_columns:
            raise ValueError(
                f"{ERROR_COLUMN_NOT_FOUND} (ORDER BY): '{col_name}'")

        col_index = table_columns.index(col_name)
        is_desc = (direction == "DESC")

        sort_keys.append({'index': col_index, 'reverse': is_desc})

    sorted_data = data.copy()

    for key in reversed(sort_keys):
        sorted_data.sort(
            key=lambda row: row[key['index']], reverse=key['reverse'])

    return sorted_data


def filter_data(data, table_columns, condition_str: str):
    """column_name_1 > (column_name_2 | "value")"""
    filtered_rows = data.copy()

    match = re.match(r"([a-zA-Z][a-zA-Z0-9_]*)\s*>\s*(.*)",
                     condition_str.strip(), re.IGNORECASE)
    if not match:
        raise ValueError(
            f"{ERROR_SYNTAX} ")

    col1_name = match.group(1).strip()
    operand2 = match.group(2).strip()

    if col1_name not in table_columns:
        raise ValueError(f"{ERROR_COLUMN_NOT_FOUND}: '{col1_name}'")
    col1_index = table_columns.index(col1_name)

    is_value = operand2.startswith('"') and operand2.endswith('"')

    if is_value:
        target_value = operand2.strip('"')
        return [
            row for row in filtered_rows
            if row[col1_index] > target_value
        ]
    else:
        col2_name = operand2
        if col2_name not in table_columns:
            raise ValueError(f"{ERROR_COLUMN_NOT_FOUND}: '{col2_name}'")
        col2_index = table_columns.index(col2_name)

        return [
            row for row in filtered_rows
            if row[col1_index] > row[col2_index]
        ]

# ----------------------
# Command parsing      |
# ----------------------


def parse_create_command(command: str, database_store: dict):
    cleaned_command = ' '.join(command.split())
    # reg CREATE table_name (col1,col2, ...)
    match = re.match(
        r"CREATE\s+([a-zA-Z][a-zA-Z0-9_]*)\s*\((.*)\)", cleaned_command, re.IGNORECASE)

    if not match:
        raise ValueError(
            f"{ERROR_SYNTAX} Очікується: CREATE table (col1, ...)")

    table_name = match.group(1).strip()
    column_part = match.group(2).strip()

    # Uniqueness identifier
    if table_name in database_store:
        raise ValueError(ERROR_TABLE_EXISTS)

    column_name_defs = [col.strip() for col in column_part.split(',')]
    final_column_names = []

    for name_def in column_name_defs:
        parts = name_def.split()
        name_only = parts[0]

        if not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_]*", name_only):
            raise ValueError(
                f"Помилка: Некоректна назва стовпця '{name_only}'.")

        final_column_names.append(name_only)

    database_store[table_name] = {
        'columns': final_column_names,
        'data': []
    }
    print(f"Table {table_name} has been created.")


def parse_insert_command(command: str, database_store: dict):
    cleaned_command = ' '.join(command.split())

    # INSERT [INTO] table_name (values)
    match_final = re.match(
        r"INSERT\s+(INTO\s+)?([a-zA-Z][a-zA-Z0-9_]*)\s*\((.*)\)", cleaned_command, re.IGNORECASE)

    if not match_final:
        raise ValueError(
            f"{ERROR_SYNTAX} Очікується: INSERT [INTO] table (\"val\", ...)")

    table_name = match_final.group(2)
    values_part_str = match_final.group(3)

    if table_name not in database_store:
        raise ValueError(f"{ERROR_TABLE_NOT_FOUND}: '{table_name}'")

    values = re.findall(r'"(.*?)"', values_part_str)
    expected_columns = database_store[table_name]['columns']

    if len(values) != len(expected_columns):
        raise ValueError(
            f"{ERROR_INVALID_VALUE_COUNT}. Очікується {len(expected_columns)} значень, отримано {len(values)}.")

    database_store[table_name]['data'].append(values)

    print(f"1 row has been inserted into {table_name}.")


def parse_select_command(command: str, database_store: dict):
    cleaned_cmd = ' '.join(command.split())

    match_base = re.match(
        r"SELECT\s+FROM\s+([a-zA-Z][a-zA-Z0-9_]*)", cleaned_cmd, re.IGNORECASE)
    if not match_base:
        raise ValueError(f"{ERROR_SYNTAX} Очікується: SELECT FROM table_name")

    table_name = match_base.group(1)
    if table_name not in database_store:
        raise ValueError(f"{ERROR_TABLE_NOT_FOUND}: '{table_name}'")

    table_data = database_store[table_name]['data']
    table_columns = database_store[table_name]['columns']

    current_data = table_data.copy()
    remaining_cmd = cleaned_cmd[match_base.end():].strip()

    where_match = re.match(r"WHERE\s+(.*?)(ORDER\s+BY|$)",
                           remaining_cmd, re.IGNORECASE)
    if where_match:
        condition = where_match.group(1).strip()
        current_data = filter_data(current_data, table_columns, condition)
        remaining_cmd = remaining_cmd[where_match.end():].strip()

    order_by_match = re.match(r"ORDER\s+BY\s+(.*)",
                              remaining_cmd, re.IGNORECASE)
    if order_by_match:
        order_by_clause = order_by_match.group(1).strip()
        current_data = sort_data(current_data, table_columns, order_by_clause)

    print_table(current_data, table_columns)


# -----------
#  main     |
# -----------

def execute_command(full_command: str, db_store: dict):
    tokens = full_command.split()
    if not tokens:
        return
    main_command = tokens[0].upper()

    try:
        if main_command == "CREATE":
            parse_create_command(full_command, db_store)

        elif main_command == "INSERT":
            parse_insert_command(full_command, db_store)

        elif main_command == "SELECT":
            parse_select_command(full_command, db_store)

        elif main_command == "EXIT":
            print("Completing work")
            sys.exit(0)

        else:
            raise ValueError(f"{main_command}")

    except ValueError as e:
        print(f"Command execution error: {e}")
    except Exception as e:
        print(f"Unexpected error: {e}")


if __name__ == "__main__":

    print("Console is running. Enter commands (terminate each with ';'). Enter 'EXIT;' to exit")

    while True:
        try:
            command_str = read_full_command()

            if command_str.strip():
                execute_command(command_str, database_store)
            elif not command_str and not sys.stdin.isatty():
                break
        except EOFError:
            break
        except Exception as e:
            print(f"Input error: {e}")
            break
