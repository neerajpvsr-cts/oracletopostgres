import re

def normalize_ident(name: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_]", "_", name).lower()

def map_datatype(oracle_type: str) -> str:
    t = oracle_type.strip().upper()
    # Handle common forms
    t = re.sub(r"\s+", " ", t)
    if t.startswith("NUMBER"):
        return "numeric"
    if t.startswith("VARCHAR2"):
        return re.sub(r"VARCHAR2", "varchar", t, flags=re.IGNORECASE)
    if t.startswith("NVARCHAR2"):
        return "varchar"
    if t.startswith("DATE"):
        return "timestamp"
    if t.startswith("CLOB"):
        return "text"
    if t.startswith("BLOB"):
        return "bytea"
    if t.startswith("CHAR"):
        return re.sub(r"CHAR", "char", t, flags=re.IGNORECASE)
    if t.startswith("NCHAR"):
        return "char"
    if t.startswith("RAW"):
        return "bytea"
    return t.lower()

def map_builtin_function(name: str) -> str:
    # currently handled inline in MapperAgent._map_body_builtins
    return name

def build_pg_signature(schema: str, name: str, params, return_type: str, treat_as_procedure=False) -> str:
    """
    params: list of tuples (param_name, pg_type, mode) where mode in IN/OUT/IN OUT
    """
    if treat_as_procedure:
        # CREATE PROCEDURE
        inout_parts = []
        for (n, t, mode) in params:
            if mode == "IN":
                inout_parts.append(f"{n} {t}")
            elif mode == "OUT":
                inout_parts.append(f"OUT {n} {t}")
            elif mode == "IN OUT":
                inout_parts.append(f"INOUT {n} {t}")
        param_sig = ", ".join(inout_parts)
        return f"CREATE OR REPLACE PROCEDURE {schema}.{name}({param_sig})"

    # Otherwise function
    # OUT param style function: If there's at least one OUT, use RETURNS record-like syntax implicitly,
    # but simpler: Postgres allows OUT parameters directly; RETURNS type is optional (implicit).
    has_out = any((mode == "OUT" or mode == "IN OUT") for (_, _, mode) in params)
    if has_out:
        inout_parts = []
        for (n, t, mode) in params:
            if mode == "IN":
                inout_parts.append(f"{n} {t}")
            elif mode == "OUT":
                inout_parts.append(f"OUT {n} {t}")
            elif mode == "IN OUT":
                inout_parts.append(f"INOUT {n} {t}")
        param_sig = ", ".join(inout_parts)
        return f"CREATE OR REPLACE FUNCTION {schema}.{name}({param_sig})"

    # Pure function with return
    param_sig = ", ".join([f"{n} {t}" for (n, t, mode) in params])
    rt = return_type or "void"
    return f"CREATE OR REPLACE FUNCTION {schema}.{name}({param_sig}) RETURNS {rt}"

def make_schema_strategy(style: str, schema: str, package: str):
    if style == "prefix":
        # keep schema, no change
        return {
            "create_stmt": f"CREATE SCHEMA IF NOT EXISTS {schema};",
            "set_path_stmt": f"SET search_path TO {schema};"
        }
    else:
        pseudo = f"{schema}_{package}".lower()
        return {
            "create_stmt": f"CREATE SCHEMA IF NOT EXISTS {pseudo};",
            "set_path_stmt": f"SET search_path TO {pseudo};"
        }
