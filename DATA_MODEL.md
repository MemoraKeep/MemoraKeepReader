# MemoraKeep catalog structure

This reference describes the logical tables in `memorakeep_archive.db` as defined by the client’s schema-version-8 code and its feature-specific extensions. The tables present in a particular archive depend on its format, migrations and import history. SQLite engine tables and internal full-text index segments are omitted.

Each table lists its declared columns, primary key, uniqueness constraints and declared foreign keys. **NN** means an explicit non-null constraint. An equals sign introduces a declared default. Integer primary keys identify rows within their own table. source_device_id records device provenance where present. imported_at records ingestion time; domain-specific date fields retain their own meanings.

## Catalog and protected objects

The business schema version is 8. The protected catalog carries the independent format marker `MKV1`. A media reference of the form `mkvault:<32 hex digits>[.extension]` encodes the 16-byte object_id. The optional suffix is outside the ID. plaintext_bytes is the nonnegative length of the original content. The encrypted payload and its wrapped key live outside the catalog. See [FORMAT.md](FORMAT.md).

### `schema_version`

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `version` | INTEGER | NN |

### `schema_migrations`

Primary key — `id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `id` | TEXT | — |
| `applied_at` | TEXT | NN |
| `checksum` | TEXT | — |

### `vault_format`

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `format` | TEXT | NN |

- Unique — `format`.

### `vault_objects`

Primary key — `object_id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `object_id` | BLOB | — |
| `plaintext_bytes` | INTEGER | NN |

## WhatsApp

Each chat belongs to a WhatsApp account and app type. phone can contain a group or contact JID. A chat has many messages. is_from_me records direction, sender identifies the author when available, and stanza_id is a source identifier. A message may contain media with empty text. Quoted media has a separate reference. Avatars and identity aliases are scoped by account and app type. Account imports record import history; message variants preserve conflicting imported versions.

### `whatsapp_chats`

Primary key — `id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `id` | INTEGER | — |
| `contact_name` | TEXT | — |
| `phone` | TEXT | — |
| `last_message_date` | TEXT | — |
| `app_type` | TEXT | — |
| `source_device_id` | TEXT | — |
| `imported_at` | TEXT | — |
| `whatsapp_account` | TEXT | NN = `''` |

- Unique — `whatsapp_account, app_type, phone`.

### `whatsapp_messages`

Primary key — `id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `id` | INTEGER | — |
| `chat_id` | INTEGER | — |
| `text` | TEXT | — |
| `media_path` | TEXT | — |
| `media_type` | TEXT | — |
| `date` | TEXT | — |
| `is_from_me` | INTEGER | — |
| `status` | TEXT | — |
| `stanza_id` | TEXT | — |
| `starred` | INTEGER | — |
| `sender` | TEXT | — |
| `app_type` | TEXT | — |
| `source_device_id` | TEXT | — |
| `imported_at` | TEXT | — |
| `whatsapp_account` | TEXT | NN = `''` |
| `media_name` | TEXT | — |
| `media_available` | INTEGER | — |
| `quoted_text` | TEXT | — |
| `quoted_media_type` | TEXT | — |
| `quoted_media_path` | TEXT | — |
| `quoted_sender` | TEXT | — |
| `reactions` | TEXT | — |
| `original_whatsapp_account` | TEXT | — |

- Unique — `chat_id, date, text, sender, is_from_me` when `stanza_id IS NULL OR stanza_id=''`.
- Foreign key — `chat_id` → `whatsapp_chats.id` (on delete: set null).

### `whatsapp_account_imports`

Primary key — `id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `id` | INTEGER | — |
| `whatsapp_account` | TEXT | NN |
| `source_device_id` | TEXT | — |
| `source_device_name` | TEXT | — |
| `app_type` | TEXT | — |
| `imported_at` | TEXT | NN |

### `whatsapp_avatars`

Primary key — `id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `id` | INTEGER | — |
| `whatsapp_account` | TEXT | NN |
| `app_type` | TEXT | NN = `'whatsapp'` |
| `jid` | TEXT | NN |
| `path` | TEXT | NN |

- Unique — `whatsapp_account, app_type, jid`.

### `whatsapp_identity_aliases`

Primary key — `whatsapp_account, app_type, jid`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `whatsapp_account` | TEXT | NN |
| `app_type` | TEXT | NN |
| `jid` | TEXT | NN |
| `phone_jid` | TEXT | NN |

### `whatsapp_message_variants`

Primary key — `id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `id` | INTEGER | — |
| `message_id` | INTEGER | NN |
| `text` | TEXT | NN |
| `media_path` | TEXT | NN |
| `source_device_id` | TEXT | — |
| `imported_at` | TEXT | — |

- Unique — `message_id, text, media_path`.
- Foreign key — `message_id` → `whatsapp_messages.id` (on delete: cascade).

### `whatsapp_ios_transfers`

Primary key — `id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `id` | INTEGER | — |
| `whatsapp_account` | TEXT | NN |
| `app_type` | TEXT | NN = `'whatsapp'` |
| `data_fingerprint` | TEXT | NN |
| `backup_path` | TEXT | NN |
| `chats` | INTEGER | = `0` |
| `messages` | INTEGER | = `0` |
| `media` | INTEGER | = `0` |
| `created_at` | TEXT | NN |

- Unique — `whatsapp_account, app_type, data_fingerprint`.

## Contacts

One contact can have multiple independently labeled phone numbers, email addresses and postal addresses, and multiple photo rows. Each child belongs to one contact.

### `contacts`

Primary key — `id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `id` | INTEGER | — |
| `first_name` | TEXT | — |
| `last_name` | TEXT | — |
| `middle_name` | TEXT | — |
| `organization` | TEXT | — |
| `note` | TEXT | — |
| `birthday` | TEXT | — |
| `source_device_id` | TEXT | — |
| `imported_at` | TEXT | — |
| `source_device_name` | TEXT | — |

### `contact_phones`

Primary key — `id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `id` | INTEGER | — |
| `contact_id` | INTEGER | NN |
| `label` | TEXT | — |
| `value` | TEXT | — |

- Foreign key — `contact_id` → `contacts.id` (on delete: cascade).

### `contact_emails`

Primary key — `id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `id` | INTEGER | — |
| `contact_id` | INTEGER | NN |
| `label` | TEXT | — |
| `value` | TEXT | — |

- Foreign key — `contact_id` → `contacts.id` (on delete: cascade).

### `contact_addresses`

Primary key — `id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `id` | INTEGER | — |
| `contact_id` | INTEGER | NN |
| `label` | TEXT | — |
| `value` | TEXT | — |

- Foreign key — `contact_id` → `contacts.id` (on delete: cascade).

### `contact_photos`

Primary key — `id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `id` | INTEGER | — |
| `contact_id` | INTEGER | NN |
| `photo_path` | TEXT | — |

- Foreign key — `contact_id` → `contacts.id` (on delete: cascade).

## iMessage and SMS

Handles represent messaging addresses. Messages retain a direct chat_id; sms_message_chats also records many-to-many conversation membership. Participants belong to chats. The attachment association records order in position. A single attachment_path also exists on the message. Apple payload fields retain original bytes where available. reply_to_guid and associated_guid are source identifiers.

### `sms_chats`

Primary key — `id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `id` | INTEGER | — |
| `guid` | TEXT | — |
| `room_name` | TEXT | — |
| `source_device_id` | TEXT | — |
| `source_device_name` | TEXT | — |

### `sms_handles`

Primary key — `id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `id` | INTEGER | — |
| `handle` | TEXT | NN |
| `service` | TEXT | — |
| `source_device_id` | TEXT | — |
| `source_device_name` | TEXT | — |

- Unique — `handle, service`.

### `sms_messages`

Primary key — `id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `id` | INTEGER | — |
| `handle_id` | INTEGER | — |
| `chat_id` | INTEGER | — |
| `text` | TEXT | — |
| `date` | TEXT | — |
| `date_read` | TEXT | — |
| `date_delivered` | TEXT | — |
| `is_from_me` | INTEGER | — |
| `service` | TEXT | — |
| `attachment_path` | TEXT | — |
| `source_device_id` | TEXT | — |
| `imported_at` | TEXT | — |
| `source_device_name` | TEXT | — |
| `guid` | TEXT | — |
| `subject` | TEXT | — |
| `body_status` | TEXT | — |
| `original_text` | TEXT | — |
| `attributed_body` | BLOB | — |
| `payload_data` | BLOB | — |
| `summary_info` | BLOB | — |
| `reply_to_guid` | TEXT | — |
| `associated_guid` | TEXT | — |
| `associated_type` | INTEGER | = `0` |
| `item_type` | INTEGER | = `0` |
| `group_action` | INTEGER | = `0` |
| `group_title` | TEXT | — |
| `date_edited` | TEXT | — |
| `date_retracted` | TEXT | — |
| `has_attachments` | INTEGER | = `0` |
| `reply_metadata_known` | INTEGER | = `0` |

- Foreign key — `chat_id` → `sms_chats.id` (on delete: set null).
- Foreign key — `handle_id` → `sms_handles.id` (on delete: set null).

### `sms_chat_participants`

Primary key — `chat_id, address`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `chat_id` | INTEGER | NN |
| `address` | TEXT | NN |

- Foreign key — `chat_id` → `sms_chats.id` (on delete: cascade).

### `sms_message_chats`

Primary key — `message_id, chat_id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `message_id` | INTEGER | NN |
| `chat_id` | INTEGER | NN |

- Foreign key — `chat_id` → `sms_chats.id` (on delete: cascade).
- Foreign key — `message_id` → `sms_messages.id` (on delete: cascade).

### `sms_attachments`

Primary key — `id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `id` | INTEGER | — |
| `source_device_id` | TEXT | NN |
| `source_id` | TEXT | NN |
| `guid` | TEXT | — |
| `original_path` | TEXT | — |
| `filename` | TEXT | — |
| `mime_type` | TEXT | — |
| `file_path` | TEXT | — |
| `status` | TEXT | — |
| `total_bytes` | INTEGER | — |
| `is_sticker` | INTEGER | — |
| `file_bytes` | INTEGER | = `0` |

- Unique — `source_device_id, source_id`.

### `sms_message_attachments`

Primary key — `message_id, attachment_id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `message_id` | INTEGER | NN |
| `attachment_id` | INTEGER | NN |
| `position` | INTEGER | — |

- Foreign key — `attachment_id` → `sms_attachments.id` (on delete: cascade).
- Foreign key — `message_id` → `sms_messages.id` (on delete: cascade).

### `sms_import_reports`

Primary key — `id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `id` | INTEGER | — |
| `source_device_id` | TEXT | — |
| `backup_path` | TEXT | — |
| `imported_at` | TEXT | — |
| `source_db_path` | TEXT | — |
| `messages` | INTEGER | — |
| `parsed_bodies` | INTEGER | — |
| `unparsed_bodies` | INTEGER | — |
| `attachments` | INTEGER | — |
| `saved_attachments` | INTEGER | — |
| `missing_attachments` | INTEGER | — |
| `failed_attachments` | INTEGER | — |
| `orphan_messages` | INTEGER | — |
| `multiple_chats` | INTEGER | — |
| `linked_attachments` | INTEGER | = `0` |
| `saved_linked_attachments` | INTEGER | = `0` |
| `unlinked_attachments` | INTEGER | = `0` |

## LINE

Importer-created tables. Within an account, line_messages.chat corresponds to line_chats.mid. Message details and sender identities share the message’s three-part key. sender_mid corresponds to a contact mid within the same account. media and preview are separate references; metadata contains binary source data.

### `line_account_profiles`

Primary key — `account`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `account` | TEXT | — |
| `email` | TEXT | — |
| `phone` | TEXT | — |
| `line_id` | TEXT | — |

### `line_chats`

Primary key — `account, mid`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `account` | TEXT | NN |
| `mid` | TEXT | NN |
| `name` | TEXT | — |
| `device` | TEXT | — |

### `line_contacts`

Primary key — `account, mid`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `account` | TEXT | NN |
| `mid` | TEXT | NN |
| `name` | TEXT | — |

### `line_avatars`

Primary key — `account, mid`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `account` | TEXT | NN |
| `mid` | TEXT | NN |
| `path` | TEXT | — |

### `line_messages`

Primary key — `account, chat, source_id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `account` | TEXT | NN |
| `chat` | TEXT | NN |
| `source_id` | TEXT | NN |
| `text` | TEXT | — |
| `sender` | TEXT | — |
| `date` | TEXT | — |
| `type` | INTEGER | — |
| `outgoing` | INTEGER | — |
| `media` | TEXT | — |
| `metadata` | BLOB | — |
| `latitude` | REAL | — |
| `longitude` | REAL | — |

### `line_message_identities`

Primary key — `account, chat, source_id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `account` | TEXT | NN |
| `chat` | TEXT | NN |
| `source_id` | TEXT | NN |
| `sender_mid` | TEXT | — |

### `line_message_details`

Primary key — `account, chat, source_id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `account` | TEXT | — |
| `chat` | TEXT | — |
| `source_id` | TEXT | — |
| `rich` | TEXT | — |
| `preview` | TEXT | — |
| `origin` | TEXT | — |

### `line_group_members`

Primary key — `account, chat, mid`. Each row records one member of a LINE group within an account. The `chat` and `mid` values identify the group and member respectively.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `account` | TEXT | NN |
| `chat` | TEXT | NN |
| `mid` | TEXT | NN |
| `role` | TEXT | — |

### `line_group_sync`

Primary key — `account, chat`. This optional table records whether the saved membership list is complete and when its synchronization was recorded.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `account` | TEXT | NN |
| `chat` | TEXT | NN |
| `complete` | INTEGER | NN |
| `synced_at` | TEXT | — |

## Photos, video, audio and files

Each media table has an independent local ID. file_path holds the archive reference, original_path the source location, and original_filename the display filename. file_size is measured in bytes. Documents and compressed files share the files table. media_thumbs maps an original reference to its generated thumbnail.

### `photos`

Primary key — `id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `id` | INTEGER | — |
| `file_path` | TEXT | — |
| `original_filename` | TEXT | — |
| `date_taken` | TEXT | — |
| `width` | INTEGER | — |
| `height` | INTEGER | — |
| `latitude` | REAL | — |
| `longitude` | REAL | — |
| `file_size` | INTEGER | — |
| `source_device_id` | TEXT | — |
| `imported_at` | TEXT | — |
| `subtype` | INTEGER | = `0` |
| `original_path` | TEXT | — |
| `source_device_name` | TEXT | — |
| `category` | TEXT | — |
| `metadata` | TEXT | — |
| `cloud_metadata` | TEXT | — |
| `from_app` | INTEGER | = `0` |

### `videos`

Primary key — `id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `id` | INTEGER | — |
| `file_path` | TEXT | — |
| `original_filename` | TEXT | — |
| `date_taken` | TEXT | — |
| `duration` | REAL | — |
| `width` | INTEGER | — |
| `height` | INTEGER | — |
| `file_size` | INTEGER | — |
| `source_device_id` | TEXT | — |
| `imported_at` | TEXT | — |
| `original_path` | TEXT | — |
| `source_device_name` | TEXT | — |

### `audio`

Primary key — `id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `id` | INTEGER | — |
| `file_path` | TEXT | — |
| `original_filename` | TEXT | — |
| `date_taken` | TEXT | — |
| `duration` | REAL | — |
| `file_size` | INTEGER | — |
| `source` | TEXT | — |
| `source_device_id` | TEXT | — |
| `imported_at` | TEXT | — |
| `original_path` | TEXT | — |
| `source_device_name` | TEXT | — |

### `files`

Primary key — `id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `id` | INTEGER | — |
| `file_path` | TEXT | — |
| `original_filename` | TEXT | — |
| `file_type` | TEXT | — |
| `file_size` | INTEGER | — |
| `date_modified` | TEXT | — |
| `source` | TEXT | — |
| `source_device_id` | TEXT | — |
| `imported_at` | TEXT | — |
| `original_path` | TEXT | — |
| `source_device_name` | TEXT | — |

### `media_thumbs`

Primary key — `source_ref`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `source_ref` | TEXT | — |
| `thumb_ref` | TEXT | NN |

## Notes and calendar

note_attachments.note_id identifies the parent note. Calendar events store start and end separately and preserve the all_day flag. is_system describes the calendar classification.

### `notes`

Primary key — `id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `id` | INTEGER | — |
| `title` | TEXT | — |
| `body` | TEXT | — |
| `creation_date` | TEXT | — |
| `modification_date` | TEXT | — |
| `folder` | TEXT | — |
| `source_device_id` | TEXT | — |
| `imported_at` | TEXT | — |

### `note_attachments`

Primary key — `id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `id` | INTEGER | — |
| `note_id` | INTEGER | NN |
| `filename` | TEXT | — |
| `file_path` | TEXT | — |
| `identifier` | TEXT | — |
| `uti` | TEXT | — |
| `size_bytes` | INTEGER | = `0` |
| `source_device_id` | TEXT | — |

### `calendar_events`

Primary key — `id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `id` | INTEGER | — |
| `title` | TEXT | — |
| `location` | TEXT | — |
| `start_date` | TEXT | — |
| `end_date` | TEXT | — |
| `description` | TEXT | — |
| `calendar_title` | TEXT | — |
| `is_system` | INTEGER | = `0` |
| `source_device_id` | TEXT | — |
| `imported_at` | TEXT | — |
| `travel_time` | INTEGER | = `0` |
| `all_day` | INTEGER | = `0` |
| `alerts` | TEXT | — |
| `attachments` | TEXT | — |
| `color` | TEXT | — |
| `url` | TEXT | — |
| `source_event_id` | TEXT | — |

## Calls, voicemail and browsing

Call direction 1 denotes incoming and 2 outgoing. is_connected records connection status separately. Voicemail rows have their own audio reference. History records store visits and visit counts; bookmarks store saved URLs and parent folder names.

### `call_history`

Primary key — `id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `id` | INTEGER | — |
| `address` | TEXT | — |
| `date` | TEXT | — |
| `duration` | INTEGER | — |
| `direction` | INTEGER | — |
| `is_connected` | INTEGER | — |
| `source_device_id` | TEXT | — |
| `imported_at` | TEXT | — |
| `source_device_name` | TEXT | — |

### `voicemail`

Primary key — `id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `id` | INTEGER | — |
| `sender` | TEXT | — |
| `date` | TEXT | — |
| `duration` | REAL | — |
| `file_path` | TEXT | — |
| `source_device_id` | TEXT | — |
| `imported_at` | TEXT | — |

### `browser_history`

Primary key — `id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `id` | INTEGER | — |
| `url` | TEXT | — |
| `title` | TEXT | — |
| `visit_time` | TEXT | — |
| `visit_count` | INTEGER | — |
| `source_device_id` | TEXT | — |
| `imported_at` | TEXT | — |
| `source_device_name` | TEXT | — |

### `browser_bookmarks`

Primary key — `id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `id` | INTEGER | — |
| `title` | TEXT | — |
| `url` | TEXT | — |
| `parent_title` | TEXT | — |
| `source_device_id` | TEXT | — |
| `imported_at` | TEXT | — |

## iCloud and reminders

Remote identities are account-scoped. Album membership uses account_id and asset_id and may place one asset in several albums. Drive items store remote hierarchy and local download state separately. Reminder lists belong to accounts, reminders to lists, and alarms and tags to reminders. Device observations may have no coordinates.

### `icloud_accounts`

Primary key — `id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `id` | INTEGER | — |
| `account_tag` | TEXT | NN |
| `display_name` | TEXT | — |
| `masked_email` | TEXT | — |
| `region` | TEXT | — |
| `dsid` | TEXT | — |
| `data_protection` | INTEGER | = `0` |
| `created_at` | TEXT | — |
| `last_sync_at` | TEXT | — |
| `last_status` | TEXT | — |

- Unique — `account_tag`.

### `icloud_assets`

Primary key — `id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `id` | INTEGER | — |
| `account_id` | INTEGER | NN |
| `asset_id` | TEXT | NN |
| `master_id` | TEXT | — |
| `zone` | TEXT | — |
| `kind` | TEXT | — |
| `edit` | INTEGER | = `0` |
| `hidden` | INTEGER | = `0` |
| `deleted` | INTEGER | = `0` |
| `width` | INTEGER | — |
| `height` | INTEGER | — |
| `bytes` | INTEGER | — |
| `local_photo_id` | INTEGER | — |
| `state` | TEXT | — |
| `created_at` | TEXT | — |
| `expunged` | INTEGER | = `0` |
| `original_url` | TEXT | — |
| `edit_url` | TEXT | — |
| `live_url` | TEXT | — |
| `remote_change_tag` | TEXT | — |
| `live_path` | TEXT | — |
| `edit_path` | TEXT | — |

- Unique — `account_id, asset_id`.

### `icloud_asset_albums`

Primary key — `id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `id` | INTEGER | — |
| `account_id` | INTEGER | NN |
| `asset_id` | TEXT | NN |
| `album_id` | TEXT | NN |
| `album_name` | TEXT | — |
| `position` | INTEGER | = `0` |

- Unique — `account_id, asset_id, album_id`.

### `icloud_drive_items`

Primary key — `id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `id` | INTEGER | — |
| `account_id` | INTEGER | NN |
| `drivewsid` | TEXT | NN |
| `parent_id` | TEXT | — |
| `name` | TEXT | — |
| `zone` | TEXT | — |
| `is_dir` | INTEGER | = `0` |
| `size` | INTEGER | — |
| `etag` | TEXT | — |
| `modified_at` | TEXT | — |
| `local_path` | TEXT | — |
| `local_file_id` | INTEGER | — |
| `state` | TEXT | — |
| `synced_at` | TEXT | — |

- Unique — `account_id, drivewsid`.

### `reminder_lists`

Primary key — `id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `id` | INTEGER | — |
| `account_id` | INTEGER | NN |
| `remote_id` | TEXT | NN |
| `title` | TEXT | — |
| `color` | TEXT | — |
| `emblem` | TEXT | — |
| `parent_remote_id` | TEXT | — |
| `sorting` | TEXT | — |
| `deleted` | INTEGER | = `0` |
| `synced_at` | TEXT | — |

- Unique — `account_id, remote_id`.

### `reminders`

Primary key — `id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `id` | INTEGER | — |
| `list_id` | INTEGER | NN |
| `remote_id` | TEXT | NN |
| `title` | TEXT | — |
| `notes` | TEXT | — |
| `completed` | INTEGER | = `0` |
| `completion_date` | TEXT | — |
| `due_date` | TEXT | — |
| `all_day` | INTEGER | = `0` |
| `timezone` | TEXT | — |
| `priority` | INTEGER | = `0` |
| `flagged` | INTEGER | = `0` |
| `parent_remote_id` | TEXT | — |
| `recurrence_json` | TEXT | — |
| `deleted` | INTEGER | = `0` |
| `synced_at` | TEXT | — |

- Unique — `list_id, remote_id`.

### `reminder_alarms`

Primary key — `id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `id` | INTEGER | — |
| `reminder_id` | INTEGER | NN |
| `remote_id` | TEXT | — |
| `trigger_json` | TEXT | — |

### `reminder_tags`

Primary key — `id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `id` | INTEGER | — |
| `reminder_id` | INTEGER | NN |
| `tag` | TEXT | NN |

- Unique — `reminder_id, tag`.

### `icloud_findmy_devices`

Primary key — `id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `id` | INTEGER | — |
| `account_id` | INTEGER | NN |
| `device_id` | TEXT | NN |
| `name` | TEXT | — |
| `model` | TEXT | — |
| `battery` | REAL | — |
| `last_seen` | TEXT | — |
| `location_opt_in` | INTEGER | = `0` |
| `lat` | REAL | — |
| `lon` | REAL | — |
| `accuracy` | REAL | — |
| `updated_at` | TEXT | — |

- Unique — `account_id, device_id`.

## Import, synchronization and maintenance

These tables record source imports, sync checkpoints, downloads, staging and cleanup. An entry in a download queue does not establish that the payload is present.

### `import_records`

Primary key — `id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `id` | INTEGER | — |
| `backup_path` | TEXT | NN |
| `device_id` | TEXT | — |
| `started_at` | TEXT | — |
| `finished_at` | TEXT | — |
| `status` | TEXT | — |
| `module_counts_json` | TEXT | — |

### `icloud_sync_state`

Primary key — `account_id, service, scope`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `account_id` | INTEGER | NN |
| `service` | TEXT | NN |
| `scope` | TEXT | NN = `''` |
| `sync_token` | TEXT | — |
| `last_run_at` | TEXT | — |

### `icloud_sync_jobs`

Primary key — `id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `id` | INTEGER | — |
| `account_id` | INTEGER | NN |
| `mode` | TEXT | NN |
| `services_json` | TEXT | — |
| `status` | TEXT | — |
| `counts_json` | TEXT | — |
| `error` | TEXT | — |
| `started_at` | TEXT | — |
| `finished_at` | TEXT | — |

### `icloud_download_jobs`

Primary key — `id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `id` | INTEGER | — |
| `account_id` | INTEGER | NN |
| `asset_id` | TEXT | NN |
| `kind` | TEXT | NN |
| `url` | TEXT | — |
| `dest_path` | TEXT | — |
| `bytes_total` | INTEGER | = `0` |
| `bytes_done` | INTEGER | = `0` |
| `state` | TEXT | = `'pending'` |
| `attempts` | INTEGER | = `0` |
| `error` | TEXT | — |
| `created_at` | TEXT | — |
| `updated_at` | TEXT | — |

- Unique — `account_id, asset_id, kind`.

### `storage_sessions`

Primary key — `id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `id` | TEXT | — |
| `archive_root` | TEXT | NN |
| `staging_root` | TEXT | NN |
| `state` | TEXT | NN = `'running'` |
| `created_at` | TEXT | NN = `CURRENT_TIMESTAMP` |

- Unique — `staging_root`.

### `storage_cleanup`

Primary key — `id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `id` | INTEGER | — |
| `session_id` | TEXT | NN |
| `source` | TEXT | NN |
| `destination` | TEXT | NN |
| `sha256` | TEXT | NN |
| `bytes` | INTEGER | NN |
| `entity_table` | TEXT | NN |
| `entity_id` | INTEGER | NN |
| `state` | TEXT | NN = `'pending'` |
| `last_error` | TEXT | NN = `''` |

- Unique — `session_id, source`.
- Foreign key — `session_id` → `storage_sessions.id` (on delete: no action).

### `vault_import_sessions`

Primary key — `id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `id` | TEXT | — |
| `root` | TEXT | NN |
| `state` | TEXT | NN = `'pending'` |
| `created_at` | TEXT | NN = `CURRENT_TIMESTAMP` |

## Indexes and derived records

Identity tables associate local entity IDs with device-scoped source identifiers or content hashes. search_docs contains searchable projections of business rows; the item_type determines the meaning of item_id. search_index_state records completion of index creation. Timeline rows can aggregate multiple events. The external-content FTS5 tables search_docs_fts (title, body) and whatsapp_messages_fts (text) use row IDs corresponding to search_docs.doc_id and whatsapp_messages.id respectively.

### `archive_content_keys`

Primary key — `entity_table, entity_id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `entity_table` | TEXT | NN |
| `entity_id` | INTEGER | NN |
| `device_id` | TEXT | NN |
| `sha256` | TEXT | NN |
| `bytes` | INTEGER | NN |

### `archive_identity_pending`

Primary key — `entity_table, entity_id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `entity_table` | TEXT | NN |
| `entity_id` | INTEGER | NN |
| `device_id` | TEXT | NN |
| `bytes` | INTEGER | NN |

### `archive_record_keys`

Primary key — `entity_table, device_id, source_id, entity_id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `entity_table` | TEXT | NN |
| `device_id` | TEXT | NN |
| `source_id` | TEXT | NN |
| `entity_id` | INTEGER | NN |

### `contact_identity_keys`

Primary key — `device_id, identity`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `device_id` | TEXT | NN |
| `identity` | TEXT | NN |
| `contact_id` | INTEGER | NN |

- Foreign key — `contact_id` → `contacts.id` (on delete: cascade).

### `search_docs`

Primary key — `doc_id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `doc_id` | INTEGER | — |
| `item_type` | TEXT | NN |
| `item_id` | INTEGER | NN |
| `device_id` | TEXT | — |
| `device_name` | TEXT | — |
| `title` | TEXT | — |
| `body` | TEXT | — |
| `ts` | TEXT | — |

- Unique — `item_type, item_id`.

### `search_index_state`

Primary key — `version`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `version` | INTEGER | — |

### `timeline_events`

Primary key — `id`.

| Column | Declared type | Constraints / default |
| --- | --- | --- |
| `id` | INTEGER | — |
| `event_type` | TEXT | NN |
| `event_time` | TEXT | NN |
| `title` | TEXT | — |
| `subtitle` | TEXT | — |
| `detail` | TEXT | — |
| `count` | INTEGER | = `1` |
| `size_total` | INTEGER | = `0` |
| `duration_total` | REAL | = `0` |
| `source` | TEXT | — |
| `source_device_id` | TEXT | — |
| `source_device_name` | TEXT | — |
| `imported_at` | TEXT | — |

- Unique — `event_type, event_time, source_device_id`.

Schema sources include `MkArchiveSchema.cpp`, `MkArchiveMigrations.cpp`, the LINE and WhatsApp importers, the search and storage repositories, and `EncryptedCatalog.cpp`.
