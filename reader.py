"""Read MemoraKeep V1 archives. See FORMAT.md for the wire format."""
import argparse
import ctypes as C
from ctypes.util import find_library
from contextlib import contextmanager
import getpass
import json
import os
from pathlib import Path
import re
import struct
import sys
import tempfile

P = C.c_void_p
U = C.c_ulonglong
I = C.c_int


def require(ok, message):
    if not ok:
        raise ValueError(message)


def bind(lib, name, result, *args):
    fn = getattr(lib, name)
    fn.restype, fn.argtypes = result, args
    return fn


def library(option, name):
    path = str(Path(option).resolve(strict=True)) if option else find_library(name)
    require(path, f"Supply the path to the {name} shared library")
    return C.CDLL(path)


class Sodium:
    def __init__(self, lib):
        require(bind(lib, "sodium_init", I)() >= 0, "libsodium initialization failed")
        self.decrypt = bind(lib, "crypto_aead_xchacha20poly1305_ietf_decrypt", I,
                            P, C.POINTER(U), P, P, U, P, U, P, P)
        self.kdf = bind(lib, "crypto_kdf_derive_from_key", I, P, C.c_size_t, U, P, P)
        self.pwhash = bind(lib, "crypto_pwhash", I, P, U, P, U, P, U, C.c_size_t, I)

    def derive(self, key, context):
        out = C.create_string_buffer(32)
        require(self.kdf(out, 32, 1, context, key) == 0, "Key derivation failed")
        return out.raw

    def open(self, record, ad, key):
        require(len(record) >= 40, "Truncated encrypted record")
        out = C.create_string_buffer(len(record) - 39)
        size = U()
        require(self.decrypt(out, C.byref(size), None, record[24:], len(record)-24,
                             ad, len(ad), record[:24], key) == 0, "Authentication failed")
        return out.raw[:size.value]


def small(path, sizes):
    with path.open("rb") as stream:
        data = stream.read(max(sizes) + 1)
    require(len(data) in sizes, f"Invalid size for {path.name}")
    return data


def unlock(sodium, folder, recovery):
    root = small(folder / "memorakeep.vault", (112, 288))
    vault = root[8:24]
    mode = root[24]
    require(root[:8] == b"MKVV0001" and mode in (0, 1) and
            len(root) == (288 if mode else 112) and root[25:32] == bytes(7)
            and any(root[32:40]), "Unsupported root header")
    if not mode:
        master = root[40:72]
    elif recovery:
        secret = bytes.fromhex(getpass.getpass("Recovery key (hex): "))
        require(len(secret) == 32, "Expected 64 hex digits")
        master = sodium.open(root[176:248], b"MKRV0001"+vault, sodium.derive(secret, b"MKRCV001"))
    else:
        slot = root[40:176]
        ops, memory = struct.unpack_from("<QQ", slot, 24)
        require(slot[:24] == b"MKKV0001"+vault and slot[56:64] == struct.pack("<Q", 2)
                and 2 <= ops <= 10 and 64 << 20 <= memory <= 512 << 20, "Invalid password slot")
        password = getpass.getpass("Vault password: ").encode()
        require(0 < len(password) <= 512 and bytes(1) not in password, "Invalid password length or encoding")
        key = C.create_string_buffer(32)
        require(sodium.pwhash(key, 32, password, len(password), slot[40:56], ops, memory, 2)
                == 0, "Argon2id failed")
        master = sodium.open(slot[64:], slot[:64], key.raw)
    sodium.open(root[-40:], root[:-40], sodium.derive(master, b"MKROOT01"))
    return vault, master


def validate_catalog(query):
    versions = query("SELECT version FROM schema_version LIMIT 2")
    require(len(versions) == 1 and type(versions[0]["version"]) is int
            and 1 <= versions[0]["version"] <= 8, "Unsupported or ambiguous catalog schema")
    marker_tables = query("SELECT name FROM sqlite_master WHERE type IN ('table','view') "
                          "AND lower(name) IN ('vault_format','vault_development_format')")
    for row in marker_tables:
        table = row["name"].lower()
        require(not query(f"SELECT 1 FROM {table} WHERE format='MKVDEV01' LIMIT 1"),
                "Unsupported development catalog")
    require(query("SELECT format FROM vault_format WHERE format='MKV1' LIMIT 2") ==
            [{"format": "MKV1"}], "Missing or ambiguous V1 catalog marker")


@contextmanager
def catalog(lib, path, key):
    require(not any(Path(str(path)+suffix).exists() for suffix in ("-wal","-journal","-shm")),
            "Use a closed catalog snapshot")
    db = P()
    close = bind(lib, "sqlite3_close", I, P)
    prepare = bind(lib, "sqlite3_prepare_v2", I, P, P, I, C.POINTER(P), P)
    step = bind(lib, "sqlite3_step", I, P)
    finish = bind(lib, "sqlite3_finalize", I, P)
    count = bind(lib, "sqlite3_column_count", I, P)
    kind = bind(lib, "sqlite3_column_type", I, P, I)
    value = bind(lib, "sqlite3_column_blob", P, P, I)
    size = bind(lib, "sqlite3_column_bytes", I, P, I)
    integer = bind(lib, "sqlite3_column_int64", C.c_int64, P, I)
    real = bind(lib, "sqlite3_column_double", C.c_double, P, I)
    name = bind(lib, "sqlite3_column_name", C.c_char_p, P, I)

    def query(sql):
        stmt = P()
        try:
            require(prepare(db, sql.encode(), -1, C.byref(stmt), None) == 0, "Catalog query failed")
            rows = []
            while (rc := step(stmt)) == 100:
                row = {}
                for col in range(count(stmt)):
                    typ = kind(stmt, col)
                    if typ in (3, 4):
                        ptr = value(stmt, col)
                        raw = C.string_at(ptr, size(stmt, col))
                        item = raw.decode("utf-8") if typ == 3 else {"hex": raw.hex()}
                    else:
                        item = integer(stmt,col) if typ == 1 else real(stmt,col) if typ == 2 else None
                    row[name(stmt,col).decode()] = item
                rows.append(row)
            require(rc == 101, "Catalog read failed")
            return rows
        finally:
            finish(stmt)

    try:
        require(bind(lib, "sqlite3_open_v2", I, P, C.POINTER(P), I, P)(
            str(path.resolve()).encode(), C.byref(db), 1, None) == 0, "Cannot open catalog read-only")
        encoded = ("x'" + key.hex() + "'").encode()
        require(bind(lib,"sqlite3_key_v2",I,P,P,P,I)(db,b"main",encoded,67) == 0,"Cannot set catalog key")
        require(query("PRAGMA cipher_version")[0]["cipher_version"].startswith("4."), "SQLCipher 4 required")
        for setting in ("cipher_compatibility=4","cipher_plaintext_header_size=0","cipher_use_hmac=ON",
                        "temp_store=MEMORY","query_only=ON","trusted_schema=OFF"):
            query("PRAGMA "+setting)
        validate_catalog(query)
        yield query
    finally:
        close(db)


def extract(sodium, folder, vault, master, oid, length, dest):
    obj = bytes.fromhex(oid)
    base = folder / "objects" / oid
    key = sodium.open(small(base/"key",(72,)), b"MKOBKEY1"+vault+obj, sodium.derive(master,b"MKOBWR01"))
    with (base/"data").open("rb") as stream:
        require(stream.read(40) == b"MKOV0001"+vault+obj, "Object identity mismatch")
        ad = b"MKCV0001"+vault+obj
        header = sodium.open(stream.read(72), ad+struct.pack("<QQ",2**64-1,32),key)
        magic,total,chunk,n = struct.unpack("<8sQQQ",header)
        require(magic == b"MKOV0001" and total == length and total <= 1 << 40 and 4096 <= chunk <= 1048576
                and chunk & (chunk-1) == 0 and n == (total+chunk-1)//chunk
                and os.fstat(stream.fileno()).st_size == 112+total+40*n,"Invalid object dimensions")
        with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
            staged = Path(tmp)/"export"
            with staged.open("xb") as out:
                for i in range(n):
                    size = min(chunk,total-i*chunk)
                    record = stream.read(size+40)
                    require(len(record) == size+40,"Truncated chunk")
                    out.write(sodium.open(record,ad+struct.pack("<QQ",i,size),key))
            os.link(staged,dest)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--sodium", help="libsodium shared library")
    p.add_argument("--sqlcipher", help="SQLCipher 4 shared library")
    p.add_argument("--recovery", action="store_true")
    p.add_argument("archive", type=Path)
    cmds = p.add_subparsers(dest="command", required=True)
    cmds.add_parser("tables")
    rows = cmds.add_parser("rows")
    rows.add_argument("table")
    rows.add_argument("--limit", type=int, default=10)
    rows.add_argument("--offset", type=int, default=0)
    exp = cmds.add_parser("extract")
    exp.add_argument("id")
    exp.add_argument("destination",type=Path)
    a = p.parse_args()
    folder = a.archive.resolve(strict=True)
    sodium = Sodium(library(a.sodium,"sodium"))
    vault,master = unlock(sodium,folder,a.recovery)
    key = sodium.open(small(folder/"catalog.keys",(72,)),b"MKDBKEY1"+vault,sodium.derive(master,b"MKDBWR01"))
    with catalog(library(a.sqlcipher,"sqlcipher"),folder/"memorakeep_archive.db",key) as query:
        tables = [r["name"] for r in query("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
        if a.command == "tables":
            print(*tables,sep="\n")
        elif a.command == "rows":
            require(a.table in tables and 1 <= a.limit <= 1000 and a.offset >= 0,"Invalid table, limit or offset")
            table = a.table.replace('"','""')
            for row in query(f'SELECT * FROM "{table}" LIMIT {a.limit} OFFSET {a.offset}'):
                print(json.dumps(row))
        else:
            oid = a.id.lower()
            require(re.fullmatch("[0-9a-f]{32}",oid),"Expected a 32-digit object ID")
            entry = query(f"SELECT plaintext_bytes FROM vault_objects WHERE object_id=x'{oid}'")
            require(len(entry)==1,"Object is not registered")
            dest = a.destination.resolve()
            require(folder != dest and folder not in dest.parents,"Choose a destination outside the archive")
            extract(sodium,folder,vault,master,oid,entry[0]["plaintext_bytes"],dest)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, AttributeError, EOFError) as error:
        sys.exit(f"Reader: {error}")
