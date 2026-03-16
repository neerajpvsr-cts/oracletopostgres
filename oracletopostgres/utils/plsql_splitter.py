import re

def split_spec_and_body(oracle_sql: str):
    """
    Splits `CREATE OR REPLACE PACKAGE ...` and `CREATE OR REPLACE PACKAGE BODY ...`
    Returns (spec, body). If only one is present, returns (that, "") or ("", that)
    """
    # Remove trailing '/' delimiters
    text = oracle_sql

    # Find spec
    spec_match = re.search(r"(CREATE\s+OR\s+REPLACE\s+PACKAGE\s+.*?)(?=CREATE\s+OR\s+REPLACE\s+PACKAGE\s+BODY|$)", 
                           text, re.IGNORECASE | re.DOTALL)
    spec = spec_match.group(1).strip() if spec_match else ""

    body_match = re.search(r"(CREATE\s+OR\s+REPLACE\s+PACKAGE\s+BODY\s+.*)$", text, re.IGNORECASE | re.DOTALL)
    body = body_match.group(1).strip() if body_match else ""

    return spec, body