import re

class VerifierAgent:
    def __init__(self, context):
        self.context = context

    def verify(self, translated):
        issues = []

        # Check duplicate names within schema
        seen = set()
        for m in translated["members"]:
            fq = f"{m['target_schema']}.{m['target_func_name']}"
            sig = (fq, tuple([(p[0], p[1]) for p in m["params"]]))
            if sig in seen:
                issues.append(f"Duplicate function signature: {fq}")
            seen.add(sig)

            # Simple scan for unhandled placeholders
            if "ROW_NUMBER_PLACEHOLDER" in m["body"]:
                issues.append(f"{fq}: ROWNUM mapping requires manual rewrite to ROW_NUMBER() OVER(...)")

        # Ensure schema strategy is present
        if not translated.get("schema_strategy"):
            issues.append("Missing schema strategy emitted statements.")

        status = "OK" if not issues else "WARN"
        return {"status": status, "issues": issues}