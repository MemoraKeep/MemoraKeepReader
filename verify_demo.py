"""Verify the published sample using the reader's normal command-line parser."""
import argparse
from contextlib import redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile
from unittest.mock import patch

import reader


def check_catalog_profiles():
    # Exercise the logical marker checks independently of the encrypted fixture.
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row

    def query(sql):
        return [dict(row) for row in db.execute(sql)]

    try:
        db.executescript("CREATE TABLE schema_version(version); INSERT INTO schema_version VALUES(8);"
                         "CREATE TABLE vault_format(format TEXT); INSERT INTO vault_format VALUES('MKV1');")
        reader.validate_catalog(query)
        for change in (
            "UPDATE schema_version SET version=9",
            "UPDATE schema_version SET version='8'",
            "INSERT INTO schema_version VALUES(1)",
            "DELETE FROM schema_version",
            "DELETE FROM vault_format",
            "INSERT INTO vault_format VALUES('MKV1')",
            "INSERT INTO vault_format VALUES('MKVDEV01')",
            "CREATE TABLE vault_development_format AS SELECT 'MKVDEV01' AS format",
        ):
            db.execute("SAVEPOINT fixture")
            db.execute(change)
            try:
                reader.validate_catalog(query)
            except ValueError:
                pass
            else:
                raise RuntimeError(f"Invalid catalog accepted after {change}")
            finally:
                db.execute("ROLLBACK TO fixture")
                db.execute("RELEASE fixture")
    finally:
        db.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sodium")
    parser.add_argument("--sqlcipher")
    args = parser.parse_args()
    check_catalog_profiles()
    native = []
    for option, path in vars(args).items():
        if path:
            native.extend(["--" + option, path])
    demo = Path(__file__).resolve().parent / "demo"
    password = "Synthetic interop password only"
    recovery = "8b13921df158f579c0f33cde8f91742533b8533c3fde2561cb69a010a3b29a6e"
    digest = "3947aa5b7810523b8889cf4b835247bb7afc97fd69db4a1269d24e5976c424c9"

    def run(folder, *command, rescue=False):
        argv = ["reader.py", *native, *(["--recovery"] if rescue else []), str(folder), *map(str, command)]
        output = io.StringIO()
        with patch.object(sys, "argv", argv), patch("getpass.getpass", return_value=recovery if rescue else password):
            with redirect_stdout(output):
                reader.main()
        return output.getvalue()

    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp) / "archive"
        shutil.copytree(demo, folder)
        if "demo_notes" not in run(folder, "tables").splitlines():
            raise RuntimeError("Missing demo_notes")
        note = json.loads(run(folder, "rows", "demo_notes"))
        oid = note["attachment"].removeprefix("mkvault:").split(".")[0]
        for rescue in (False, True):
            dest = Path(tmp) / f"sample-{rescue}.bin"
            run(folder, "extract", oid, dest, rescue=rescue)
            if hashlib.sha256(dest.read_bytes()).hexdigest() != digest:
                raise RuntimeError("Sample digest mismatch")
        # Alternate authenticated mode-0 root for this synthetic archive only.
        shutil.copyfile(demo.parent / "tests/fixtures/demo-open.vault", folder / "memorakeep.vault")
        dest = Path(tmp) / "sample-open.bin"
        with patch("getpass.getpass", side_effect=AssertionError("Passwordless root prompted")) as prompt:
            with patch.object(sys, "argv", ["reader.py", *native, str(folder), "extract", oid, str(dest)]):
                reader.main()
            prompt.assert_not_called()
        if hashlib.sha256(dest.read_bytes()).hexdigest() != digest:
            raise RuntimeError("Passwordless sample digest mismatch")
        data = folder / "objects" / oid / "data"
        with data.open("r+b") as stream:
            stream.seek(-1, 2)
            flipped = bytes([stream.read(1)[0] ^ 1])
            stream.seek(-1, 2)
            stream.write(flipped)
        dest = Path(tmp) / "damaged.bin"
        try:
            run(folder, "extract", oid, dest)
        except ValueError as error:
            if str(error) != "Authentication failed" or dest.exists():
                raise
        else:
            raise RuntimeError("Damaged attachment accepted")
    print("PASS: catalog rows, password, recovery and passwordless extraction, digest and damage detection")


if __name__ == "__main__":
    main()
