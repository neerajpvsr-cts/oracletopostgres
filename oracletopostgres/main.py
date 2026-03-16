import argparse
import os
from agents.orchestrator import Orchestrator

def parse_args():
    parser = argparse.ArgumentParser(description="Oracle Package → Postgres Migration (Agentic)")
    parser.add_argument("--input", required=True, help="Path to Oracle package .sql (spec + body)")
    parser.add_argument("--output", required=True, help="Path to output Postgres SQL")
    parser.add_argument("--package-schema-style", default="prefix", choices=["prefix", "pseudo_schema"],
                        help="prefix = hr.pkg_emp_get_x; pseudo_schema = hr_pkg_emp.get_x")
    parser.add_argument("--use-llm", default="false", choices=["true", "false"],
                        help="Set true to use the LLM (requires API setup in llm_client.py)")
    parser.add_argument("--emit-procedures-as", default="functions", choices=["functions", "procedures"],
                        help="Emit Oracle procedures as Postgres functions (void) or Postgres procedures")
    parser.add_argument("--dry-run", action="store_true", help="Don't write file, just print to console")
    return parser.parse_args()

def main():
    args = parse_args()
    with open(args.input, "r", encoding="utf-8") as f:
        oracle_sql = f.read()

    orchestrator = Orchestrator(
        package_schema_style=args.package_schema_style,
        use_llm=True if args.use_llm.lower() == "true" else False,
        emit_procedures_as=args.emit_procedures_as
    )

    plan, pg_sql, report = orchestrator.migrate(oracle_sql)

    if args.dry_run:
        print("=== MIGRATION PLAN ===")
        print(plan)
        print("\n=== GENERATED POSTGRES SQL ===")
        print(pg_sql)
        print("\n=== REPORT ===")
        print(report)
    else:
        os.makedirs(os.path.dirname(args.output), exist_ok=True)
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(pg_sql)
        print(f"[OK] Wrote Postgres SQL to: {args.output}")
        print("=== REPORT ===")
        print(report)

if __name__ == "__main__":
    main()