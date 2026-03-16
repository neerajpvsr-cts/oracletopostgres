import re
from utils.plsql_splitter import split_spec_and_body

class ParserAgent:
    def __init__(self, context):
        self.context = context

    def parse(self, oracle_sql: str):
        """
        Very lightweight parser for Oracle package spec+body.
        Extracts: schema name (if present), package name, list of member signatures and bodies.
        """
        spec, body = split_spec_and_body(oracle_sql)

        # Find schema and package name from "CREATE OR REPLACE PACKAGE [schema.]pkg AS"
        pkg_match = re.search(
            r"CREATE\s+OR\s+REPLACE\s+PACKAGE\s+([a-zA-Z0-9_]+)\.([a-zA-Z0-9_]+)|CREATE\s+OR\s+REPLACE\s+PACKAGE\s+([a-zA-Z0-9_]+)",
            spec, re.IGNORECASE)
        schema_name, package_name = None, None
        if pkg_match:
            if pkg_match.group(1) and pkg_match.group(2):
                schema_name = pkg_match.group(1)
                package_name = pkg_match.group(2)
            else:
                package_name = pkg_match.group(3)

        schema_name = schema_name or "public"

        # Extract member declarations from spec
        members = []
        decls = re.findall(r"(FUNCTION|PROCEDURE)\s+([a-zA-Z0-9_]+)\s*\((.*?)\)\s*(RETURN\s+[a-zA-Z0-9_\(\)]+)?\s*;", 
                           spec, re.IGNORECASE | re.DOTALL)
        for kind, name, params, ret in decls:
            members.append({
                "kind": kind.upper(),
                "name": name,
                "params": params.strip(),
                "return": (ret.strip() if ret else None),
                "body": None  # fill from body
            })

        # Extract bodies from package body: naive but useful
        def extract_routine(kind, name, text):
            # Matches up to END [name];
            pat = rf"{kind}\s+{name}\s*\(.*?\)\s*(RETURN\s+[a-zA-Z0-9_\(\)]+)?\s*IS(.*?)END\s+{name}\s*;"
            m = re.search(pat, text, re.IGNORECASE | re.DOTALL)
            if m:
                return m.group(0)
            # Try END; without name
            pat2 = rf"{kind}\s+{name}\s*\(.*?\)\s*(RETURN\s+[a-zA-Z0-9_\(\)]+)?\s*IS(.*?)END\s*;"
            m2 = re.search(pat2, text, re.IGNORECASE | re.DOTALL)
            return m2.group(0) if m2 else None

        for m in members:
            body_text = extract_routine(m["kind"], m["name"], body)
            m["body"] = (body_text or "").strip()

        return {
            "schema_name": schema_name,
            "package_name": package_name or "pkg_migrated",
            "members": members,
            "raw": {
                "spec": spec,
                "body": body
            }
        }