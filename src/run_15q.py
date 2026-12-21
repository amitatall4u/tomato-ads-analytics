import re
from pathlib import Path
import duckdb

DB_PATH = Path("warehouse/tomato.duckdb")
SQL_PATH = Path("sql/15_questions.sql")
OUT_PATH = Path("docs/answers_15q.md")
README_PATH = Path("README.md")


def parse_queries(sql_text: str):
    pattern = re.compile(r"^--\s*(Q\d+):\s*(.+)$", re.MULTILINE)
    matches = list(pattern.finditer(sql_text))
    queries = []
    for i, m in enumerate(matches):
        qid = m.group(1).strip()
        title = m.group(2).strip()
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(sql_text)
        stmt = sql_text[start:end].strip().rstrip(";")
        if stmt:
            queries.append((qid, title, stmt))
    return queries


def df_to_md_table(cols, rows):
    if not cols:
        return "_No rows returned._"
    header = "| " + " | ".join(str(c) for c in cols) + " |"
    sep = "| " + " | ".join("---" for _ in cols) + " |"
    body = [
        "| " + " | ".join("" if v is None else str(v) for v in r) + " |"
        for r in rows
    ]
    return "\n".join([header, sep] + body)


def main():
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    queries = parse_queries(SQL_PATH.read_text(encoding="utf-8"))

    con = duckdb.connect(str(DB_PATH), read_only=True)
    sections = ["# 15 Business Questions — Answers\n"]
    summary_rows = []

    for qid, title, stmt in queries:
        try:
            cur = con.execute(stmt)
            cols = [d[0] for d in cur.description]
            rows = cur.fetchall()
            table_md = df_to_md_table(cols, rows)
            status = "OK"
            preview = (
                ", ".join(f"{c}={v}" for c, v in zip(cols, rows[0]))
                if rows
                else "0 rows"
            )
            sections.append(f"## {qid}: {title}\n\n{table_md}\n")
        except Exception as exc:
            status = "ERROR"
            preview = str(exc).splitlines()[0]
            sections.append(f"## {qid}: {title}\n\n```text\n{exc}\n```\n")

        summary_rows.append((qid, title, status, preview[:120]))

    con.close()
    OUT_PATH.write_text("\n".join(sections), encoding="utf-8")

    summary_md = df_to_md_table(
        ["Question", "Topic", "Status", "Headline Output"],
        summary_rows,
    )
    block = f"<!-- 15Q_SUMMARY_START -->\n{summary_md}\n<!-- 15Q_SUMMARY_END -->"

    if README_PATH.exists():
        readme = README_PATH.read_text(encoding="utf-8")
        if "<!-- 15Q_SUMMARY_START -->" in readme and "<!-- 15Q_SUMMARY_END -->" in readme:
            readme = re.sub(
                r"<!-- 15Q_SUMMARY_START -->.*?<!-- 15Q_SUMMARY_END -->",
                block,
                readme,
                flags=re.DOTALL,
            )
        else:
            readme = readme.rstrip() + f"\n\n## M2 — 15 Questions Summary\n\n{block}\n"
        README_PATH.write_text(readme, encoding="utf-8")

    print(f"Wrote {OUT_PATH} and updated {README_PATH} ({len(queries)} queries).")


if __name__ == "__main__":
    main()