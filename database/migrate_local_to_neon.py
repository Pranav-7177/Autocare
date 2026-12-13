"""Safe local PostgreSQL -> Neon PostgreSQL migration script for AutoCare.

IMPORTANT:
- Reads from the local database using database.db_connection without modifying local data or schema.
- Connects to Neon PostgreSQL strictly via explicit NEON_* environment variables (never hardcoded).
- Preserves primary-key IDs (OVERRIDING SYSTEM VALUE), foreign keys, and sequence states.
- Temporarily disables trg_deduct_used_part_stock during parts_used copy so stock is not double-deducted.
- Runs inside a single transaction on Neon and rolls back automatically on any error.
"""

from __future__ import annotations

import argparse
import os
from typing import Any
from urllib.parse import urlparse

import psycopg2
from psycopg2 import sql

from database.db_connection import LOCAL_DB_HOSTS, get_connection as get_local_connection

# Strict topological order respecting all 18 foreign-key dependencies across 14 tables
MIGRATION_TABLES: list[tuple[str, str]] = [
    ("users", "user_id"),
    ("customers", "customer_id"),
    ("parts", "part_id"),
    ("mechanics", "mechanic_id"),
    ("vehicles", "vehicle_id"),
    ("job_cards", "job_id"),
    ("stock_movements", "movement_id"),
    ("inspections", "inspection_id"),
    ("repair_estimates", "estimate_id"),
    ("job_assignments", "assignment_id"),
    ("parts_used", "usage_id"),
    ("invoices", "invoice_id"),
    ("approvals", "approval_id"),
    ("payments", "payment_id"),
]


def _validate_neon_host(host: str) -> None:
    """Ensure the migration destination is a hosted remote server (never localhost)."""
    normalized = (host or "").strip().lower()
    if not normalized or normalized in LOCAL_DB_HOSTS:
        raise ValueError(
            "Destination host must be a remote Neon PostgreSQL host, not localhost."
        )


def _open_local_readonly():
    """Open local source connection and enforce session-level READ ONLY mode."""
    conn = get_local_connection()
    if conn is None:
        raise ConnectionError("Unable to connect to local PostgreSQL database.")
    conn.set_session(readonly=True)
    return conn


def get_neon_connection():
    """Create a direct SSL-enabled connection to Neon using explicit NEON_* environment variables."""
    neon_url = os.getenv("NEON_DATABASE_URL", "").strip()
    if neon_url:
        parsed = urlparse(neon_url)
        _validate_neon_host(parsed.hostname or "")
        if "sslmode=" not in neon_url:
            sep = "&" if "?" in neon_url else "?"
            neon_url = f"{neon_url}{sep}sslmode=require"
        return psycopg2.connect(neon_url, connect_timeout=10)

    host = os.getenv("NEON_DB_HOST", "").strip()
    database = os.getenv("NEON_DB_NAME", "").strip()
    user = os.getenv("NEON_DB_USER", "").strip()
    password = os.getenv("NEON_DB_PASSWORD", "").strip()
    port_raw = os.getenv("NEON_DB_PORT", "5432").strip()
    sslmode = os.getenv("NEON_DB_SSLMODE", "require").strip() or "require"

    missing = [
        name
        for name, val in (
            ("NEON_DB_HOST", host),
            ("NEON_DB_NAME", database),
            ("NEON_DB_USER", user),
            ("NEON_DB_PASSWORD", password),
        )
        if not val
    ]
    if missing:
        raise ValueError(
            "Missing Neon connection configuration. Set NEON_DATABASE_URL or: "
            + ", ".join(missing)
        )

    _validate_neon_host(host)
    return psycopg2.connect(
        host=host,
        port=int(port_raw),
        database=database,
        user=user,
        password=password,
        sslmode=sslmode,
        connect_timeout=10,
    )


def _get_table_columns(cur, table_name: str) -> list[str]:
    """Fetch column names in ordinal order for a public table."""
    cur.execute(
        """
        SELECT column_name
        FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = %s
        ORDER BY ordinal_position;
        """,
        (table_name,),
    )
    return [row[0] for row in cur.fetchall()]


def _verify_destination_schema(neon_cur) -> None:
    """Confirm all 14 AutoCare tables already exist in the Neon destination database."""
    neon_cur.execute(
        """
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = 'public' AND table_type = 'BASE TABLE';
        """
    )
    existing = {row[0] for row in neon_cur.fetchall()}
    expected = [t for t, _ in MIGRATION_TABLES]
    missing = [t for t in expected if t not in existing]
    if missing:
        raise RuntimeError(
            "Neon destination is missing schema tables. Apply database/schema.sql first. Missing: "
            + ", ".join(missing)
        )


def print_local_summary() -> None:
    """Read-only inspection summary of local source tables (no Neon connection required)."""
    local_conn = _open_local_readonly()
    try:
        with local_conn.cursor() as cur:
            print("Proposed migration order and current local row counts:")
            for idx, (table_name, pk_col) in enumerate(MIGRATION_TABLES, start=1):
                cur.execute(
                    sql.SQL("SELECT COUNT(*), COALESCE(MAX({pk}), 0) FROM {tbl};").format(
                        pk=sql.Identifier(pk_col),
                        tbl=sql.Identifier(table_name),
                    )
                )
                cnt, max_id = cur.fetchone()
                print(f"  {idx:2d}. {table_name:<18} (PK: {pk_col:<14}) -> rows={cnt}, max_id={max_id}")
    finally:
        local_conn.close()


def verify_counts(local_conn, neon_conn) -> list[dict[str, Any]]:
    """Compare source and destination row counts and max PKs across all 14 tables."""
    summary: list[dict[str, Any]] = []
    with local_conn.cursor() as lcur, neon_conn.cursor() as ncur:
        for table_name, pk_col in MIGRATION_TABLES:
            query = sql.SQL("SELECT COUNT(*), COALESCE(MAX({pk}), 0) FROM {tbl};").format(
                pk=sql.Identifier(pk_col),
                tbl=sql.Identifier(table_name),
            )
            lcur.execute(query)
            src_count, src_max = lcur.fetchone()

            ncur.execute(query)
            dst_count, dst_max = ncur.fetchone()

            summary.append(
                {
                    "table": table_name,
                    "pk": pk_col,
                    "local_rows": src_count,
                    "neon_rows": dst_count,
                    "local_max_id": src_max,
                    "neon_max_id": dst_max,
                    "counts_match": src_count == dst_count and src_max == dst_max,
                }
            )
    return summary


def migrate_local_to_neon(*, execute: bool = False) -> None:
    """Copy local AutoCare records to Neon inside a single atomic transaction."""
    if not execute:
        print("DRY-RUN MODE (--execute not passed): no connection to Neon will be opened.")
        print_local_summary()
        return

    local_conn = _open_local_readonly()
    neon_conn = get_neon_connection()
    try:
        with local_conn.cursor() as lcur:
            lcur.execute("SET TRANSACTION READ ONLY;")

            with neon_conn:
                with neon_conn.cursor() as ncur:
                    _verify_destination_schema(ncur)

                    # Disable stock-deduction trigger on parts_used during historical copy
                    ncur.execute("ALTER TABLE parts_used DISABLE TRIGGER trg_deduct_used_part_stock;")
                    try:
                        for table_name, pk_col in MIGRATION_TABLES:
                            cols = _get_table_columns(lcur, table_name)
                            col_ids = sql.SQL(", ").join(sql.Identifier(c) for c in cols)
                            placeholders = sql.SQL(", ").join(sql.Placeholder() for _ in cols)

                            select_stmt = sql.SQL("SELECT {cols} FROM {tbl} ORDER BY {pk} ASC;").format(
                                cols=col_ids,
                                tbl=sql.Identifier(table_name),
                                pk=sql.Identifier(pk_col),
                            )
                            lcur.execute(select_stmt)
                            rows = lcur.fetchall()

                            if rows:
                                insert_stmt = sql.SQL(
                                    "INSERT INTO {tbl} ({cols}) OVERRIDING SYSTEM VALUE "
                                    "VALUES ({vals}) ON CONFLICT ({pk}) DO NOTHING;"
                                ).format(
                                    tbl=sql.Identifier(table_name),
                                    cols=col_ids,
                                    vals=placeholders,
                                    pk=sql.Identifier(pk_col),
                                )
                                ncur.executemany(insert_stmt, rows)
                                print(f"Migrated {table_name}: processed {len(rows)} source row(s).")
                            else:
                                print(f"Migrated {table_name}: 0 rows (skipped empty table).")

                            # Synchronize identity sequence on Neon to match copied MAX(pk)
                            ncur.execute(
                                sql.SQL(
                                    "SELECT setval("
                                    "pg_get_serial_sequence(%s, %s), "
                                    "COALESCE((SELECT MAX({pk}) FROM {tbl}), 1), "
                                    "(SELECT MAX({pk}) IS NOT NULL FROM {tbl})"
                                    ");"
                                ).format(pk=sql.Identifier(pk_col), tbl=sql.Identifier(table_name)),
                                (table_name, pk_col),
                            )
                    finally:
                        ncur.execute("ALTER TABLE parts_used ENABLE TRIGGER trg_deduct_used_part_stock;")

        print("\nVerification comparison (local vs. Neon):")
        results = verify_counts(local_conn, neon_conn)
        for item in results:
            status = "MATCH" if item["counts_match"] else "MISMATCH"
            print(
                f"  [{status}] {item['table']:<18} "
                f"local={item['local_rows']} (max={item['local_max_id']}) | "
                f"neon={item['neon_rows']} (max={item['neon_max_id']})"
            )
    except Exception:
        neon_conn.rollback()
        raise
    finally:
        local_conn.close()
        neon_conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Safely migrate AutoCare data from local PostgreSQL to Neon PostgreSQL."
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--execute",
        action="store_true",
        help="Execute the transactional migration against Neon using NEON_* env vars.",
    )
    mode.add_argument(
        "--verify-only",
        action="store_true",
        help="Compare local and Neon row counts without modifying any data.",
    )
    args = parser.parse_args()

    if args.verify_only:
        local_conn = _open_local_readonly()
        neon_conn = get_neon_connection()
        try:
            for item in verify_counts(local_conn, neon_conn):
                status = "MATCH" if item["counts_match"] else "MISMATCH"
                print(
                    f"  [{status}] {item['table']:<18} "
                    f"local={item['local_rows']} (max={item['local_max_id']}) | "
                    f"neon={item['neon_rows']} (max={item['neon_max_id']})"
                )
        finally:
            local_conn.close()
            neon_conn.close()
        return

    migrate_local_to_neon(execute=args.execute)


if __name__ == "__main__":
    main()
