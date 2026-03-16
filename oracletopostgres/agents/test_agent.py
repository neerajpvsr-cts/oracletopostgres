class TestAgent:
    def __init__(self, context):
        self.context = context

    def emit_tests(self, translated):
        """
        Emits a basic smoke test SQL: creates a temp table, calls functions with nulls,
        and checks that text compiles. This is advisory; user should run in a sandbox DB.
        """
        lines = []
        lines.append("-- Smoke Test: ensure schema exists and functions compile")
        if translated["schema_strategy"]["create_stmt"]:
            lines.append(translated["schema_strategy"]["create_stmt"])
        if translated["schema_strategy"]["set_path_stmt"]:
            lines.append(translated["schema_strategy"]["set_path_stmt"])

        # Create a dummy EMP table if the source references it (common example)
        might_use_emp = any(" emp " in (m["body"] or "").lower() for m in translated["members"])
        if might_use_emp:
            lines.append("""
-- Dummy EMP table for smoke test (drop it if you have a real one)
DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_schema = current_schema AND table_name = 'emp') THEN
    CREATE TABLE emp (empno numeric PRIMARY KEY, sal numeric);
    INSERT INTO emp(empno, sal) VALUES (7369, 1000);
  END IF;
END $$;""".strip())

        for m in translated["members"]:
            schema = translated["schema_name"]
            tgt_schema = m["target_schema"]
            fname = m["target_func_name"]

            if m["kind"] == "FUNCTION" or self.context["emit_procedures_as"] == "functions":
                # Build a select call with NULLs
                null_params = ", ".join(["NULL" for _ in m["params"]]) if m["params"] else ""
                lines.append(f"SELECT {tgt_schema}.{fname}({null_params});")
            else:
                # Procedure call
                null_params = ", ".join(["NULL" for _ in m["params"]]) if m["params"] else ""
                lines.append(f"CALL {tgt_schema}.{fname}({null_params});")

        return {"sql": "\n".join(lines)}