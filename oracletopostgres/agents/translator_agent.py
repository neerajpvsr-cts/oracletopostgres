import re
from llm_client import LLMClient
from utils.pg_helpers import build_pg_signature

class TranslatorAgent:
    def __init__(self, context):
        self.context = context
        self.llm = LLMClient()

    def translate(self, mapped):
        """
        Generate final PL/pgSQL text for each member.
        Attempt LLM translation for tricky blocks, else use rule-based templates.
        """
        out_members = []
        for m in mapped["members"]:
            pg = self._emit_pg_function_or_procedure(m)
            out_members.append({
                **m,
                "pg_sql": pg
            })

        return {
            **mapped,
            "members": out_members
        }

    def _emit_pg_function_or_procedure(self, m):
        emit_as_proc = (self.context["emit_procedures_as"] == "procedures")
        is_func = (m["kind"] == "FUNCTION")

        signature = build_pg_signature(
            schema=m["target_schema"],
            name=m["target_func_name"],
            params=m["params"],
            return_type=m["return_type"],
            treat_as_procedure=(not is_func and emit_as_proc)
        )

        # Convert DECLARE/BEGIN/EXCEPTION body
        block = self._plsql_to_plpgsql(m)

        return f"{signature}\nLANGUAGE plpgsql AS $$\n{block}\n$$;"

    def _plsql_to_plpgsql(self, m):
        """
        Rule-based conversion with optional LLM refinement.
        - Map EXCEPTION WHEN NO_DATA_FOUND to IF NOT FOUND THEN ...
        - SELECT ... INTO var FROM ... -> stays
        - RETURN statements preserved (with mapped return type)
        """
        src = m["body"]

        if not src:
            # Emit minimal skeleton
            return "BEGIN\n  -- TODO: no body available\nEND"

        # Extract declarations (naive)
        decl_match = re.search(r"\bIS\b(.*)\bBEGIN\b(.*)\bEND\b", src, flags=re.IGNORECASE | re.DOTALL)
        declarations = ""
        body_core = src
        if decl_match:
            declarations = decl_match.group(1)
            body_core = decl_match.group(2)

        # Map variable declarations: NUMBER -> numeric
        declarations = re.sub(r"\bNUMBER\b", "numeric", declarations, flags=re.IGNORECASE)
        declarations = re.sub(r"\bVARCHAR2\b", "varchar", declarations, flags=re.IGNORECASE)
        declarations = re.sub(r"\bDATE\b", "timestamp", declarations, flags=re.IGNORECASE)

        # Exception handling: WHEN NO_DATA_FOUND -> IF NOT FOUND
        # Replace EXCEPTION blocks with GET DIAGNOSTICS pattern if needed
        # Here we do a simple mapping: replace "EXCEPTION WHEN NO_DATA_FOUND THEN" -> track logic
        body_core = re.sub(
            r"EXCEPTION\s+WHEN\s+NO_DATA_FOUND\s+THEN", 
            "-- EXCEPTION WHEN NO_DATA_FOUND\n-- In Postgres, use IF NOT FOUND THEN ... END IF;",
            body_core, flags=re.IGNORECASE | re.DOTALL
        )

        # Endlines cleanup:
        declarations = declarations.strip()
        body_core = body_core.strip().rstrip(";")

        # Select into: the syntax is the same in PL/pgSQL; ensure semicolons
        if not body_core.upper().startswith("BEGIN"):
            body_core = "BEGIN\n" + body_core + "\nEND"

        # Optional LLM refinement for nuanced translation
        if self.context["use_llm"]:
            system_prompt = (
                "You convert Oracle PL/SQL (package members) to PostgreSQL PL/pgSQL.\n"
                "Preserve logic and map idioms (NO_DATA_FOUND -> IF NOT FOUND, NVL->COALESCE, SYSDATE->CURRENT_TIMESTAMP). "
                "Use OUT parameters when present. Return SQL only (function/procedure body)."
            )
            user_prompt = f"---ORACLE BODY---\n{src}\n---YOUR TASK---\nReturn only the PL/pgSQL block."
            improved = self.llm.complete(system_prompt, user_prompt) or ""
            improved = improved.strip()
            if improved and improved.lower() != "none":
                return improved

        # Build final block
        decl_section = f"DECLARE\n{declarations}\n" if declarations else ""
        return f"""{decl_section}BEGIN
  {body_core}
END"""