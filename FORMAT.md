# MemoraKeep V1 reading interface

Source baseline: QtMemoraKeepClient checkout d582ecf, using the working-tree implementations in mkvault/VaultCrypto.cpp, VaultKeyFile.cpp, EncryptedCatalog.cpp, VaultObjectStore.cpp and EncryptedObject.cpp, and mkdata/MkArchiveProtected.cpp. All offsets are zero-based; slices exclude their end. Integers below are unsigned little-endian 64-bit unless stated. Magic and context strings are literal ASCII without terminators. IDs are 16 raw bytes and keys are 32 raw bytes.

A sealed record is a 24-byte nonce followed by libsodium XChaCha20-Poly1305-IETF ciphertext and its 16-byte tag. Authenticate using exactly the associated data (AD) specified below before consuming plaintext. K(context, key) denotes crypto_kdf_derive_from_key with output length 32, subkey ID 1 and the indicated eight-byte context. Concatenation adds no separators.

## Unlock the root

memorakeep.vault starts with MKVV0001, vault ID, a one-byte mode at 24, seven zero bytes and a nonzero generation at 32. Mode 0 is 112 bytes long with the master key at [40,72). Mode 1 is 288 bytes with password slot [40,176) and recovery slot [176,248). For either mode the last 40 bytes seal empty plaintext with K(MKROOT01, master) and all preceding root bytes as AD. Verify this tag after obtaining the master key.

The 136-byte password slot starts with MKKV0001 and the same vault ID. Read operation count at 24 (2–10), memory in bytes at 32 (64–512 MiB), salt at [40,56) and algorithm ID 2 at 56. Derive a 32-byte Argon2id v1.3 key with libsodium crypto_pwhash, the exact UTF-8 password bytes (1–512, no NUL), salt and stored limits. Open the final 72 bytes with that key and slot[0,64) as AD to obtain the master key. Alternatively, hex-decode the recovery secret, derive K(MKRCV001, secret) and open the recovery slot with MKRV0001 || vault ID as AD.

## Read records

Open the 72-byte catalog.keys with K(MKDBWR01, master) and MKDBKEY1 || vault ID as AD. The result is the raw SQLCipher database key. Open memorakeep_archive.db read-only. Before reading any pages, pass the 67 ASCII bytes x' followed by 64 key hex digits and a closing quote to sqlite3_key_v2 for main. Use cipher_compatibility=4, cipher_plaintext_header_size=0, cipher_use_hmac=ON, temp_store=MEMORY and query_only=ON. Check the MKV1 format marker in vault_format. The business schema is versioned separately in schema_version.

The catalog has one integer business schema version (1 through 8) and one `MKV1` marker in `vault_format`. A development marker (`MKVDEV01`) in `vault_format` or `vault_development_format` identifies an unsupported catalog. Business rows can hold a reference of the form `mkvault:<id>` with an optional extension. The lowercase hex ID maps to `objects/<id>/key` and `objects/<id>/data`. Catalog membership is recorded in `vault_objects`. See [the catalog structure](DATA_MODEL.md).

## Read attachment bytes

Open the 72-byte object key file with K(MKOBWR01, master) and MKOBKEY1 || vault ID || object ID as AD. Use the resulting per-object key for every record in data.

| File range | Contents |
| --- | --- |
| [0,40) | MKOV0001, vault ID, object ID. Match both expected IDs. |
| [40,112) | Sealed header. Plaintext is MKOV0001, length, chunk size, chunk count. |
| [112,end) | Consecutive sealed chunks, each with a fresh nonce and tag. |

AD is MKCV0001 || vault ID || object ID || index || plaintext record length. The header uses index 2^64−1 and record length 32. Data chunks start at index zero. Maximum object length is 2^40 bytes. Chunk size is a power of two from 4096 through 1048576. Count is ceiling(length / chunk size), including zero for empty objects. Chunk i starts at 112 + i × (chunk size + 40) and has min(chunk size, length − i × chunk size) plaintext bytes. Verify total file size equals 112 + length + 40 × count and compare length with vault_objects.plaintext_bytes. To read a range, authenticate the header and each intersecting full chunk before slicing the requested plaintext.
