# MemoraKeep Reader

[![Visit the MemoraKeep homepage](https://img.shields.io/badge/MemoraKeep-Homepage-2563EB?style=for-the-badge)](https://www.memorakeep.com/)

MemoraKeep is a desktop app for Windows and macOS that brings phone backups together in a local archive. You can import an existing Finder or iTunes backup, copy media from Android, download iCloud photos, or bring in WhatsApp and LINE backups from Google Drive. A timeline helps you find records from different phones by date.

In the desktop app you can revisit iMessage and SMS conversations, browse photos and videos, print or export chats, save contacts as a VCF file, and transfer supported WhatsApp histories between phones. The [MemoraKeep feature directory](https://www.memorakeep.com/features/) describes supported sources, export formats, and planned features.

**Your data is always yours.** MemoraKeep Reader documents how to read a V1 archive independently. With the files and your unlock credentials, you can inspect catalog records and recover original attachment bytes on your own computer, even years after you stop using MemoraKeep. The demo below walks from a note to its attachment without an account or the desktop app.

## Run the reading demo

Use Python 3.9 or later and two native shared libraries matching your Python architecture: libsodium with Argon2id and XChaCha20-Poly1305 support, and SQLCipher 4 with its SQLite and key APIs exported. The demo uses the Python standard library. On systems with both libraries installed and discoverable by name, run these commands from this directory:

~~~sh
python reader.py demo tables
python reader.py demo rows demo_notes
python reader.py demo rows vault_objects
python reader.py demo extract 7ccc70b6634c7ceaec159b8ca3b3304d sample.bin
~~~

At the password prompt enter **Synthetic interop password only**. The note points to the registered attachment. The recovered sample is 9,500 bytes and has SHA-256 digest `3947aa5b7810523b8889cf4b835247bb7afc97fd69db4a1269d24e5976c424c9`. The root, key slots and encrypted attachment came from the client’s synthetic interoperability fixture. The catalog was built for this demo.

On Windows, or when using a custom installation, supply the library locations before the archive argument. Keep the libraries’ native dependencies available to the operating system. Obtain builds from your trusted package provider or build the upstream projects ([libsodium](https://github.com/jedisct1/libsodium), [SQLCipher](https://github.com/sqlcipher/sqlcipher)). Pass the actual filenames supplied by your distribution. For example:

~~~powershell
python reader.py --sodium C:/libs/libsodium.dll --sqlcipher C:/libs/sqlcipher.dll demo tables
~~~

## Read your archive

The [catalog data model](DATA_MODEL.md) documents table structures, field types, keys, and storage relationships.

1. Close MemoraKeep and copy the complete library folder, including the catalog, root, catalog key and objects directory. Use a consistent closed snapshot. A remaining journal or WAL requires a clean close or a fresh snapshot.
2. Substitute that folder for `demo`. Run `tables` to discover the available data. Use, for example, `rows contacts --limit 20 --offset 0` or `rows sms_messages` if that table exists. Rows are JSON Lines, with SQL NULL represented as null and blobs wrapped as hex. Pagination follows the database scan order.
3. For password-enabled archives, enter the password at the prompt or add `--recovery` before the folder and enter your 64-digit hex recovery key. Open-mode archives unlock automatically. Keep all the key files even when you have a recovery key.
4. To recover a photo or other attachment referenced by `mkvault:<32 hex digits>.ext`, pass those digits to `extract` and choose a new filename outside the archive. The demo verifies the catalog entry, size and every chunk before publishing the file. Use an output directory on a filesystem supporting hard links. The exported file and terminal output contain plaintext.

For a recovery-key walkthrough use the **demo-only** key `8b13921df158f579c0f33cde8f91742533b8533c3fde2561cb69a010a3b29a6e`. For example, run `python reader.py --recovery demo rows demo_notes`.

This demo targets V1 protected libraries. For a legacy plaintext archive, open a closed copy of memorakeep_archive.db read-only with SQLite and follow its stored media paths. DEV01 archives require the original compatible application for export. See [the byte-level interface](FORMAT.md) and [the MIT license](LICENSE).

## Verify a checkout

Run `python verify_demo.py` with the same optional native library paths as the reader. This checks catalog browsing, password, recovery-key and passwordless extraction, the expected digest and rejection of a damaged attachment using a temporary copy of the synthetic sample.

On macOS with Homebrew, install [libsodium](https://formulae.brew.sh/formula/libsodium) and [SQLCipher](https://formulae.brew.sh/formula/sqlcipher), then run the checkout check:

~~~sh
brew install libsodium sqlcipher
python3 verify_demo.py --sodium "$(brew --prefix libsodium)/lib/libsodium.dylib" --sqlcipher "$(brew --prefix sqlcipher)/lib/libsqlcipher.dylib"
~~~
