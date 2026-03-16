import re
from utils.pg_helpers import (
    map_datatype, map_builtin_function, normalize_ident,
    build_pg_signature, make_schema_strategy
)

class MapperAgent:
    def __init__(self, context):
        self.context = context

    def apply_rules(self, parsed):
        """
        Apply deterministic mapping rules (types, built-ins, naming).
        """
        schema = parsed["schema_name"]
        pkg = parsed["package_name"]
        style = self.context["package_schema_style"]

        mapped_members = []
        for m in parsed["members"]:
            # Map parameters and return types
            in_params = self._parse_params(m["params"])
            pg_params = [(normalize_ident(n), map_datatype(t), mode) for (mode, n, t) in in_params]

            return_type = None
            if m["kind"] == "FUNCTION" and m["return"]:
                ret = re.sub(r"^RETURN\s+", "", m["return"], flags=re.IGNORECASE).strip()
                return_type = map_datatype(ret)

            # Create target name
            if style == "prefix":
                # e.g., schema=hr, function name "pkg_emp_get_emp_salary"
                target_func_name = normalize_ident(f"{pkg}_{m['name']}")
                target_schema = schema
            else:
                # pseudo package schema: "hr_pkg_emp.get_emp_salary"
                target_schema = normalize_ident(f"{schema}_{pkg}")
                target_func_name = normalize_ident(m["name"])

            mapped_members.append({
                "kind": m["kind"],
                "src_name": m["name"],
                "target_schema": target_schema,
                "target_func_name": target_func_name,
                "params": pg_params,
                "return_type": return_type,
                "body": self._map_body_builtins(m["body"])
            })

        schema_strategy = make_schema_strategy(style, schema, parsed["package_name"])

        return {
            "schema_name": schema,
            "package_name": parsed["package_name"],
            "members": mapped_members,
            "schema_strategy": schema_strategy,
        }

    def _parse_params(self, param_str):
        """
        Parses 'p_empno IN NUMBER, p_pct IN NUMBER, p_new_salary OUT NUMBER'
        -> returns list of tuples: (mode, name, type)
        """
        if not param_str.strip():
            return []
        items = []
        # Split on commas that are not inside parentheses
        parts = [p.strip() for p in re.split(r",(?![^\(]*\))", param_str)]
        for p in parts:
            m = re.match(r"([a-zA-Z0-9_]+)\s+(IN|OUT|IN OUT)\s+(.+)$", p, re.IGNORECASE)
            if not m:
                # Assume IN by default if not specified
                m2 = re.match(r"([a-zA-Z0-9_]+)\s+(.+)$", p, re.IGNORECASE)
                if m2:
                    items.append(("IN", m2.group(1), m2.group(2)))
                continue
            items.append((m.group(2).upper(), m.group(1), m.group(3)))
        return items

    def _map_body_builtins(self, body: str) -> str:
        if not body:
            return ""
        # Replace common Oracle builtins with Postgres ones
        s = body

        # NVL(x,y) -> COALESCE(x,y)
        s = re.sub(r"\bNVL\s*\(", "COALESCE(", s, flags=re.IGNORECASE)

        # SYSDATE -> CURRENT_TIMESTAMP
        s = re.sub(r"\bSYSDATE\b", "CURRENT_TIMESTAMP", s, flags=re.IGNORECASE)

        # SUBSTR -> SUBSTRING
        s = re.sub(r"\bSUBSTR\s*\(", "SUBSTRING(", s, flags=re.IGNORECASE)

        # INSTR(a,b) -> POSITION(b IN a) or STRPOS(a,b); using POSITION
        s = re.sub(r"\bINSTR\s*\(\s*([^\(\),]+)\s*,\s*([^\(\),]+)\s*\)", r"POSITION(\2 IN \1)", s, flags=re.IGNORECASE)

        # LENGTH -> LENGTH (same)
        # TRUNC(date) -> DATE_TRUNC('day', date)
        s = re.sub(r"\bTRUNC\s*\(\s*([^\(\)]+)\s*\)", r"DATE_TRUNC('day', \1)", s, flags=re.IGNORECASE)

        # DECODE(a,b,c, d,e, f) -> CASE WHEN a=b THEN c WHEN a=d THEN e ELSE f END
        # Simplistic mapping for common 3-arg pattern
        s = re.sub(
            r"\bDECODE\s*\(\s*([^,]+)\s*,\s*([^,]+)\s*,\s*([^,]+)\s*,\s*([^,]+)\s*\)",
            r"(CASE WHEN \1=\2 THEN \3 ELSE \4 END)",
            s, flags=re.IGNORECASE
        )

        # ROWNUM -> use ROW_NUMBER() OVER () in queries (contextual; leave hint)
        s = s.replace("ROWNUM", "/* ROWNUM needs ROW_NUMBER() OVER() */ ROW_NUMBER_PLACEHOLDER")

        # Exception blocks: NO_DATA_FOUND -> mapped in translator
        return s