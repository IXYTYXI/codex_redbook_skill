import json
import httpx
import os
import shutil
import subprocess
import zlib
from typing import Any, List
from config.settings import (
    FEISHU_AUTH_MODE,
    FEISHU_LARKCLI_AS,
    FEISHU_BASE_NAME,
    FEISHU_FOLDER_TOKEN,
    FEISHU_APP_ID,
    FEISHU_APP_SECRET,
    FEISHU_APP_TOKEN,
    FEISHU_TABLE_ID,
    FEISHU_API_BASE,
)


ATTACHMENT_FIELDS = {"封面附件", "视频附件", "图片附件"}


class FeishuBitable:
    """Write data to Feishu multidimensional tables (Bitable).

    Reused verbatim from douyin-scraper (our own code); only the record
    converters and table schemas below are adapted to Xiaohongshu fields.
    """

    def __init__(
        self,
        app_id: str = "",
        app_secret: str = "",
        app_token: str = "",
        table_id: str = "",
    ):
        self.app_id = app_id or FEISHU_APP_ID
        self.app_secret = app_secret or FEISHU_APP_SECRET
        self.app_token = app_token or FEISHU_APP_TOKEN
        self.table_id = table_id or FEISHU_TABLE_ID
        self.auth_mode = FEISHU_AUTH_MODE
        self.larkcli_as = FEISHU_LARKCLI_AS or "user"
        self._tenant_token: str = ""
        self._client = httpx.Client(timeout=30.0)
        self._field_id_cache: dict[tuple[str, str], str] = {}

    @property
    def use_lark_cli(self) -> bool:
        return self.auth_mode in ("lark-cli", "lark_cli", "codex")

    def _get_tenant_token(self) -> str:
        if self.use_lark_cli:
            raise RuntimeError("Tenant token is not available in lark-cli auth mode.")
        if self._tenant_token:
            return self._tenant_token
        url = f"{FEISHU_API_BASE}/auth/v3/tenant_access_token/internal"
        resp = self._client.post(
            url, json={"app_id": self.app_id, "app_secret": self.app_secret}
        )
        data = resp.json()
        if data.get("code") != 0:
            raise RuntimeError(
                f"Failed to get Feishu token: {data.get('msg', 'unknown error')}"
            )
        self._tenant_token = data["tenant_access_token"]
        return self._tenant_token

    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self._get_tenant_token()}",
            "Content-Type": "application/json; charset=utf-8",
        }

    def _run_base_cli(self, command: str, *args: str) -> dict:
        if not shutil.which("lark-cli"):
            raise RuntimeError(
                "FEISHU_AUTH_MODE=lark-cli but lark-cli was not found. "
                "Install/configure lark-cli or set FEISHU_AUTH_MODE=app-secret."
            )
        env = os.environ.copy()
        env["LARKSUITE_CLI_NO_UPDATE_NOTIFIER"] = "1"
        env["LARKSUITE_CLI_NO_SKILLS_NOTIFIER"] = "1"
        cmd = ["lark-cli", "base", command, "--as", self.larkcli_as, *args]
        proc = subprocess.run(cmd, text=True, capture_output=True, env=env)
        if proc.returncode != 0:
            detail = (proc.stderr or proc.stdout).strip()
            raise RuntimeError(f"lark-cli base {command} failed: {detail}")
        try:
            return json.loads(proc.stdout)
        except json.JSONDecodeError as exc:
            raise RuntimeError(
                f"lark-cli base {command} returned non-JSON output: {proc.stdout[:500]}"
            ) from exc

    def _find_value(self, obj: Any, keys: set[str]) -> str:
        if isinstance(obj, dict):
            for key, value in obj.items():
                if key in keys and isinstance(value, str) and value:
                    return value
            for value in obj.values():
                found = self._find_value(value, keys)
                if found:
                    return found
        elif isinstance(obj, list):
            for item in obj:
                found = self._find_value(item, keys)
                if found:
                    return found
        return ""

    def _collect_dicts_with_name(self, obj: Any) -> list[dict]:
        out = []
        if isinstance(obj, dict):
            if any(k in obj for k in ("name", "field_name", "table_id")):
                out.append(obj)
            for value in obj.values():
                out.extend(self._collect_dicts_with_name(value))
        elif isinstance(obj, list):
            for item in obj:
                out.extend(self._collect_dicts_with_name(item))
        return out

    def _field_to_cli_json(self, field: dict) -> dict:
        name = field.get("name") or field.get("field_name")
        typ = field.get("type")
        if typ == 2:
            return {"name": name, "type": "number"}
        if typ == 15:
            return {"name": name, "type": "text", "style": {"type": "url"}}
        if typ == 17:
            return {"name": name, "type": "attachment"}
        if isinstance(typ, str):
            converted = dict(field)
            converted["name"] = name
            converted.pop("field_name", None)
            return converted
        return {"name": name, "type": "text"}

    def _lark_cli_fields_for_table(self, name: str) -> list[dict]:
        if name == "小红书笔记":
            return [self._field_to_cli_json(f) for f in self.note_fields()]
        if name == "小红书评论":
            return [self._field_to_cli_json(f) for f in self.comment_fields()]
        if name == "小红书用户":
            return [self._field_to_cli_json(f) for f in self.user_fields()]
        return []

    def _ensure_lark_cli_base(self, first_table_name: str = "小红书笔记") -> None:
        if self.app_token:
            return
        args = [
            "--name",
            FEISHU_BASE_NAME,
            "--time-zone",
            "Asia/Shanghai",
            "--table-name",
            first_table_name,
            "--fields",
            json.dumps(self._lark_cli_fields_for_table(first_table_name), ensure_ascii=False),
        ]
        if FEISHU_FOLDER_TOKEN:
            args.extend(["--folder-token", FEISHU_FOLDER_TOKEN])
        data = self._run_base_cli("+base-create", *args)
        self.app_token = self._find_value(
            data, {"base_token", "created_base_token", "app_token", "bitable_token", "token"}
        )
        if not self.app_token:
            raise RuntimeError(f"Failed to read created Base token from lark-cli output: {data}")
        print(f"[Feishu] Created Base '{FEISHU_BASE_NAME}' with token: {self.app_token}")

    def list_tables(self) -> list:
        if self.use_lark_cli:
            self._ensure_lark_cli_base()
            data = self._run_base_cli(
                "+table-list", "--base-token", self.app_token, "--limit", "100"
            )
            tables = []
            for item in self._collect_dicts_with_name(data):
                table_id = item.get("table_id") or item.get("id")
                name = item.get("name") or item.get("table_name")
                if table_id and name:
                    tables.append({"table_id": table_id, "name": name})
            return tables
        url = f"{FEISHU_API_BASE}/bitable/v1/apps/{self.app_token}/tables"
        resp = self._client.get(url, headers=self._headers())
        data = resp.json()
        if data.get("code") != 0:
            print(f"[Feishu] List tables error: {data.get('msg')}")
            return []
        items = data.get("data", {}).get("items", [])
        return [{"table_id": t["table_id"], "name": t.get("name", "")} for t in items]

    def find_table_by_name(self, name: str) -> str:
        for t in self.list_tables():
            if t["name"] == name:
                return t["table_id"]
        return ""

    def create_table(self, name: str) -> str:
        if self.use_lark_cli:
            if not self.app_token:
                self._ensure_lark_cli_base(name)
                existing = self.find_table_by_name(name)
                if existing:
                    return existing
            fields = self._lark_cli_fields_for_table(name)
            args = ["--base-token", self.app_token, "--name", name]
            if fields:
                args.extend(["--fields", json.dumps(fields, ensure_ascii=False)])
            data = self._run_base_cli("+table-create", *args)
            table_id = self._find_value(data, {"table_id", "created_table_id", "id"})
            if not table_id:
                existing = self.find_table_by_name(name)
                if existing:
                    table_id = existing
            if not table_id:
                raise RuntimeError(f"Failed to create table '{name}': {data}")
            print(f"[Feishu] Created table '{name}' with ID: {table_id}")
            return table_id
        url = f"{FEISHU_API_BASE}/bitable/v1/apps/{self.app_token}/tables"
        resp = self._client.post(
            url, headers=self._headers(), json={"table": {"name": name}}
        )
        data = resp.json()
        if data.get("code") != 0:
            raise RuntimeError(f"Failed to create table: {data.get('msg')}")
        table_id = data["data"]["table_id"]
        print(f"[Feishu] Created table '{name}' with ID: {table_id}")
        return table_id

    def ensure_table(self, table_id: str, name: str, setup_fn) -> str:
        if table_id:
            setup_fn(table_id)
            return table_id
        existing = self.find_table_by_name(name)
        if existing:
            print(f"[Feishu] Reusing existing table '{name}' ({existing})")
            setup_fn(existing)
            return existing
        tid = self.create_table(name)
        setup_fn(tid)
        return tid

    def list_fields(self, table_id: str = "") -> List[str]:
        tid = table_id or self.table_id
        if self.use_lark_cli:
            return [f["name"] for f in self._list_field_metadata_lark_cli(tid) if f.get("name")]
        url = f"{FEISHU_API_BASE}/bitable/v1/apps/{self.app_token}/tables/{tid}/fields"
        resp = self._client.get(url, headers=self._headers())
        data = resp.json()
        if data.get("code") != 0:
            return []
        items = data.get("data", {}).get("items", [])
        return [f.get("field_name", "") for f in items]

    def add_fields(self, fields: List[dict], table_id: str = "") -> None:
        tid = table_id or self.table_id
        existing = set(self.list_fields(tid))
        missing = [f for f in fields if f.get("field_name") not in existing]
        if not missing:
            return
        print(f"[Feishu] Adding {len(missing)} missing field(s) to table {tid}")
        if self.use_lark_cli:
            for f in missing:
                payload = self._field_to_cli_json(f)
                try:
                    self._run_base_cli(
                        "+field-create",
                        "--base-token",
                        self.app_token,
                        "--table-id",
                        tid,
                        "--json",
                        json.dumps(payload, ensure_ascii=False),
                    )
                except RuntimeError as exc:
                    print(f"[Feishu] Add field '{payload.get('name')}' error: {exc}")
            return
        for f in missing:
            url = f"{FEISHU_API_BASE}/bitable/v1/apps/{self.app_token}/tables/{tid}/fields"
            resp = self._client.post(url, headers=self._headers(), json=f)
            data = resp.json()
            if data.get("code") != 0:
                print(f"[Feishu] Add field '{f.get('field_name')}' error: {data.get('msg')}")

    def write_records(self, records: List[dict], table_id: str = "") -> int:
        tid = table_id or self.table_id
        if self.use_lark_cli:
            return self._write_records_lark_cli(records, tid)
        total_written = 0
        for i in range(0, len(records), 500):
            batch = records[i : i + 500]
            url = (
                f"{FEISHU_API_BASE}/bitable/v1/apps/{self.app_token}"
                f"/tables/{tid}/records/batch_create"
            )
            payload = {"records": [{"fields": r} for r in batch]}
            resp = self._client.post(url, headers=self._headers(), json=payload)
            data = resp.json()
            if data.get("code") != 0:
                print(
                    f"[Feishu] Batch write error (batch {i // 500 + 1}): {data.get('msg')}"
                )
            else:
                total_written += len(data.get("data", {}).get("records", []))
        print(f"[Feishu] Written {total_written}/{len(records)} records to table {tid}")
        return total_written

    def _write_records_lark_cli(self, records: List[dict], table_id: str) -> int:
        if not records:
            return 0
        self._ensure_lark_cli_base()
        fields = []
        for record in records:
            plain, _attachments = self._split_attachment_fields(record)
            for key, value in plain.items():
                if key not in fields and not isinstance(value, list):
                    fields.append(key)
        total_written = 0
        for i in range(0, len(records), 200):
            batch = records[i : i + 200]
            rows = []
            attachments_by_row = []
            for record in batch:
                plain, attachments = self._split_attachment_fields(record)
                row = []
                for field in fields:
                    row.append(self._to_lark_cli_cell(plain.get(field)))
                rows.append(row)
                attachments_by_row.append(attachments)
            payload = {"fields": fields, "rows": rows}
            try:
                data = self._run_base_cli(
                    "+record-batch-create",
                    "--base-token",
                    self.app_token,
                    "--table-id",
                    table_id,
                    "--json",
                    json.dumps(payload, ensure_ascii=False),
                )
            except RuntimeError as exc:
                print(f"[Feishu] Batch write error (batch {i // 200 + 1}): {exc}")
                continue
            record_ids = self._extract_record_ids(data)
            self._upload_batch_attachments(table_id, record_ids, attachments_by_row)
            total_written += len(record_ids) or len(batch)
        print(f"[Feishu] Written {total_written}/{len(records)} records to table {table_id}")
        return total_written

    def _split_attachment_fields(self, record: dict) -> tuple[dict, dict[str, list[str]]]:
        plain = {}
        attachments = {}
        for key, value in record.items():
            if key in ATTACHMENT_FIELDS:
                paths = self._normalize_attachment_paths(value)
                if paths:
                    attachments[key] = paths
            else:
                plain[key] = value
        return plain, attachments

    def _normalize_attachment_paths(self, value: Any) -> list[str]:
        if value in ("", None, [], {}):
            return []
        if isinstance(value, str):
            return [value]
        if isinstance(value, dict):
            for key in ("file_path", "local_path", "path"):
                path = value.get(key)
                if isinstance(path, str) and path:
                    return [path]
            return []
        if isinstance(value, list):
            paths = []
            for item in value:
                paths.extend(self._normalize_attachment_paths(item))
            return paths
        return []

    def _upload_batch_attachments(
        self,
        table_id: str,
        record_ids: list[str],
        attachments_by_row: list[dict[str, list[str]]],
    ) -> None:
        if not any(attachments_by_row):
            return
        if len(record_ids) < len(attachments_by_row):
            print("[Feishu] Attachment upload skipped: lark-cli did not return enough record IDs.")
            return
        for record_id, attachments in zip(record_ids, attachments_by_row):
            for field_name, paths in attachments.items():
                self._upload_record_attachments(table_id, record_id, field_name, paths)

    def _upload_record_attachments(
        self, table_id: str, record_id: str, field_name: str, file_paths: list[str]
    ) -> None:
        field_id = self._field_id_for_name(table_id, field_name)
        existing_paths = []
        for file_path in file_paths:
            if os.path.exists(file_path):
                existing_paths.append(file_path)
            else:
                print(f"[Feishu] Attachment file not found, skipped: {file_path}")
        for i in range(0, len(existing_paths), 50):
            chunk = existing_paths[i : i + 50]
            args = [
                "--base-token",
                self.app_token,
                "--table-id",
                table_id,
                "--record-id",
                record_id,
                "--field-id",
                field_id,
            ]
            for file_path in chunk:
                args.extend(["--file", self._path_for_lark_cli(file_path)])
            try:
                self._run_base_cli("+record-upload-attachment", *args)
                print(
                    f"[Feishu] Uploaded {len(chunk)} attachment(s) to {field_name} for {record_id}"
                )
            except RuntimeError as exc:
                print(f"[Feishu] Attachment upload error ({record_id}/{field_name}): {exc}")

    def _path_for_lark_cli(self, file_path: str) -> str:
        if not os.path.isabs(file_path):
            return file_path
        rel = os.path.relpath(file_path, os.getcwd())
        if rel != os.pardir and not rel.startswith(os.pardir + os.sep):
            return rel
        return file_path

    def _field_id_for_name(self, table_id: str, field_name: str) -> str:
        cache_key = (table_id, field_name)
        if cache_key in self._field_id_cache:
            return self._field_id_cache[cache_key]
        for field in self._list_field_metadata_lark_cli(table_id):
            if field.get("name") == field_name and field.get("field_id"):
                self._field_id_cache[cache_key] = field["field_id"]
                return field["field_id"]
        self._field_id_cache[cache_key] = field_name
        return field_name

    def _list_field_metadata_lark_cli(self, table_id: str) -> list[dict[str, str]]:
        self._ensure_lark_cli_base()
        data = self._run_base_cli(
            "+field-list",
            "--base-token",
            self.app_token,
            "--table-id",
            table_id,
            "--limit",
            "200",
        )
        fields = []
        for item in self._collect_dicts_with_name(data):
            name = item.get("name") or item.get("field_name")
            field_id = item.get("field_id") or item.get("id")
            if name:
                fields.append({"name": name, "field_id": field_id or ""})
        return fields

    def _to_lark_cli_cell(self, value: Any) -> Any:
        if value in ("", [], {}):
            return None
        if isinstance(value, dict):
            if "link" in value:
                return value.get("link") or None
            return json.dumps(value, ensure_ascii=False)
        return value

    def _extract_record_ids(self, obj: Any) -> list[str]:
        ids = []
        if isinstance(obj, dict):
            for key, value in obj.items():
                if key in ("record_id", "id") and isinstance(value, str) and value.startswith("rec"):
                    ids.append(value)
                elif key == "record_id_list" and isinstance(value, list):
                    ids.extend([v for v in value if isinstance(v, str)])
                else:
                    ids.extend(self._extract_record_ids(value))
        elif isinstance(obj, list):
            for item in obj:
                ids.extend(self._extract_record_ids(item))
        return ids

    def note_fields(self) -> list[dict]:
        return [
            {"field_name": "笔记ID", "type": 1},
            {"field_name": "作者", "type": 1},
            {"field_name": "作者ID", "type": 1},
            {"field_name": "标题", "type": 1},
            {"field_name": "正文", "type": 1},
            {"field_name": "笔记链接", "type": 15},
            {"field_name": "封面", "type": 15},
            {"field_name": "图片", "type": 1},
            {"field_name": "视频", "type": 15},
            {"field_name": "类型", "type": 1},
            {"field_name": "原始类型", "type": 1},
            {"field_name": "点赞数", "type": 2},
            {"field_name": "收藏数", "type": 2},
            {"field_name": "评论数", "type": 2},
            {"field_name": "分享数", "type": 2},
            {"field_name": "发布时间", "type": 1},
            {"field_name": "话题标签", "type": 1},
            {"field_name": "搜索关键词", "type": 1},
            {"field_name": "爬取时间", "type": 1},
            {"field_name": "封面附件", "type": 17},
            {"field_name": "视频附件", "type": 17},
            {"field_name": "图片附件", "type": 17},
        ]

    def setup_note_table(self, table_id: str = "") -> None:
        self.add_fields(self.note_fields(), table_id)

    def user_fields(self) -> list[dict]:
        return [
            {"field_name": "用户ID", "type": 1},
            {"field_name": "昵称", "type": 1},
            {"field_name": "简介", "type": 1},
            {"field_name": "粉丝数", "type": 2},
            {"field_name": "关注数", "type": 2},
            {"field_name": "获赞与收藏", "type": 2},
            {"field_name": "笔记数", "type": 2},
            {"field_name": "主页链接", "type": 15},
        ]

    def setup_user_table(self, table_id: str = "") -> None:
        self.add_fields(self.user_fields(), table_id)

    def comment_fields(self) -> list[dict]:
        return [
            {"field_name": "评论ID", "type": 1},
            {"field_name": "笔记ID", "type": 1},
            {"field_name": "父评论ID", "type": 1},
            {"field_name": "回复对象", "type": 1},
            {"field_name": "回复对象ID", "type": 1},
            {"field_name": "评论内容", "type": 1},
            {"field_name": "用户昵称", "type": 1},
            {"field_name": "用户ID", "type": 1},
            {"field_name": "点赞数", "type": 2},
            {"field_name": "回复数", "type": 2},
            {"field_name": "发布时间", "type": 1},
            {"field_name": "搜索关键词", "type": 1},
            {"field_name": "爬取时间", "type": 1},
        ]

    def setup_comment_table(self, table_id: str = "") -> None:
        self.add_fields(self.comment_fields(), table_id)

    def upload_file(self, file_path: str, parent_type: str = "bitable_image") -> str:
        if self.use_lark_cli:
            print("[Feishu] lark-cli mode uploads attachments after Base records are created.")
            return ""
        file_size = os.path.getsize(file_path)
        file_name = os.path.basename(file_path)
        token = self._get_tenant_token()
        if file_size <= 20 * 1024 * 1024:
            return self._upload_small(file_path, file_name, file_size, parent_type, token)
        return self._upload_chunked(file_path, file_name, file_size, parent_type, token)

    def _upload_small(self, file_path, file_name, file_size, parent_type, token):
        headers = {"Authorization": f"Bearer {token}"}
        with open(file_path, "rb") as f:
            resp = self._client.post(
                f"{FEISHU_API_BASE}/drive/v1/medias/upload_all",
                headers=headers,
                data={
                    "file_name": file_name,
                    "parent_type": parent_type,
                    "parent_node": self.app_token,
                    "size": str(file_size),
                },
                files={"file": (file_name, f, "application/octet-stream")},
            )
        data = resp.json()
        if data.get("code") != 0:
            print(f"[Feishu] Upload error: {data.get('msg')}")
            return ""
        return data.get("data", {}).get("file_token", "")

    def _upload_chunked(self, file_path, file_name, file_size, parent_type, token):
        headers_json = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json; charset=utf-8",
        }
        headers_upload = {"Authorization": f"Bearer {token}"}
        resp = self._client.post(
            f"{FEISHU_API_BASE}/drive/v1/medias/upload_prepare",
            headers=headers_json,
            json={
                "file_name": file_name,
                "parent_type": parent_type,
                "parent_node": self.app_token,
                "size": file_size,
            },
        )
        data = resp.json()
        if data.get("code") != 0:
            print(f"[Feishu] Upload prepare error: {data.get('msg')}")
            return ""
        upload_id = data["data"]["upload_id"]
        block_size = data["data"]["block_size"]
        block_num = data["data"]["block_num"]
        with open(file_path, "rb") as f:
            for i in range(block_num):
                chunk = f.read(block_size)
                if not chunk:
                    break
                checksum = str(zlib.adler32(chunk) & 0xFFFFFFFF)
                resp = self._client.post(
                    f"{FEISHU_API_BASE}/drive/v1/medias/upload_part",
                    headers=headers_upload,
                    data={
                        "upload_id": upload_id,
                        "seq": str(i),
                        "size": str(len(chunk)),
                        "checksum": checksum,
                    },
                    files={"file": (f"part_{i}", chunk, "application/octet-stream")},
                    timeout=120.0,
                )
                d = resp.json()
                if d.get("code") != 0:
                    print(f"[Feishu] Upload part {i} error: {d.get('msg')}")
                    return ""
        resp = self._client.post(
            f"{FEISHU_API_BASE}/drive/v1/medias/upload_finish",
            headers=headers_json,
            json={"upload_id": upload_id, "block_num": block_num},
        )
        data = resp.json()
        if data.get("code") != 0:
            print(f"[Feishu] Upload finish error: {data.get('msg')}")
            return ""
        return data.get("data", {}).get("file_token", "")

    def close(self):
        self._client.close()


def note_to_feishu_record(note) -> dict:
    return {
        "笔记ID": note.note_id,
        "作者": note.author_nickname,
        "作者ID": note.author_user_id,
        "标题": note.title,
        "正文": note.desc,
        "笔记链接": {"link": note.note_url, "text": "查看笔记"} if note.note_url else "",
        "封面": {"link": note.cover_url, "text": "封面"} if note.cover_url else "",
        "图片": note.image_urls or "",
        "视频": {"link": note.video_url, "text": "播放视频"} if note.video_url else "",
        "类型": note_type_label(note),
        "原始类型": note.note_type,
        "点赞数": note.liked_count,
        "收藏数": note.collected_count,
        "评论数": note.comment_count,
        "分享数": note.share_count,
        "发布时间": note.create_time,
        "话题标签": note.tags,
    }


def note_type_label(note) -> str:
    raw_type = (getattr(note, "note_type", "") or "").strip().lower()
    if raw_type == "video" or getattr(note, "video_url", ""):
        return "视频作品"
    if raw_type == "normal" or getattr(note, "image_urls", "") or getattr(note, "cover_url", ""):
        return "图文作品"
    return raw_type or "未知"


def user_to_feishu_record(user) -> dict:
    return {
        "用户ID": user.user_id,
        "昵称": user.nickname,
        "简介": user.desc,
        "粉丝数": user.fans,
        "关注数": user.follows,
        "获赞与收藏": user.interaction,
        "笔记数": user.note_count,
        "主页链接": {"link": user.homepage_url, "text": user.nickname} if user.homepage_url else "",
    }


def comment_to_feishu_record(comment) -> dict:
    return {
        "评论ID": comment.comment_id,
        "笔记ID": comment.note_id,
        "父评论ID": comment.parent_comment_id,
        "回复对象": comment.reply_to_nickname,
        "回复对象ID": comment.reply_to_user_id,
        "评论内容": comment.content,
        "用户昵称": comment.user_nickname,
        "用户ID": comment.user_id,
        "点赞数": comment.like_count,
        "回复数": comment.sub_comment_count,
        "发布时间": comment.create_time,
    }
