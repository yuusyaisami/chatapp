# chatapp/core/profile.py
from __future__ import annotations

import json
import os
import re
import uuid
import datetime as dt
from dataclasses import dataclass, asdict, field
from pathlib import Path
from typing import Any, Dict, Optional

SCHEMA_VERSION = 1

def _now_iso() -> str:
    # JSTなどローカルタイムを含めたいなら aware にする
    return dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat()

def default_profile_path(app_name: str = "chatapp") -> Path:
    # Linux/WSL: ~/.config/chatapp/profile.json
    base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    return base / app_name / "profile.json"
class ProfileCommand:
    USERID = "user_id"
    NAME = "name"
    PREFS = "prefs"
@dataclass
class UserProfile:
    schema: int = SCHEMA_VERSION
    user_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    display_name: str = "user"
    created_at: str = field(default_factory=_now_iso)
    prefs: Dict[str, Any] = field(default_factory=dict)

class ProfileStore:
    def __init__(self, path: Optional[Path] = None) -> None:
        self.path = path or default_profile_path()

    def load(self) -> Optional[UserProfile]:
        if not self.path.exists():
            return None
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            # ここで軽くバリデーション（最低限）
            if int(data.get("schema", 0)) != SCHEMA_VERSION:
                # 将来: マイグレーションするならここ
                return None
            return UserProfile(
                schema=int(data["schema"]),
                user_id=str(data["user_id"]),
                display_name=str(data.get("display_name", "user")),
                created_at=str(data.get("created_at", _now_iso())),
                prefs=dict(data.get("prefs", {})),
            )
        except Exception:
            return None

    def save(self, profile: UserProfile) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")

        payload = json.dumps(asdict(profile), ensure_ascii=False, indent=2)
        tmp.write_text(payload, encoding="utf-8")

        # 原子的置換（同一ファイルシステム内）
        os.replace(tmp, self.path)

    def load_or_create(self, *, default_name: str = "user") -> UserProfile:
        p = self.load()
        if p is not None:
            return p
        p = UserProfile(display_name=default_name)
        self.save(p)
        return p

    def load_or_create_with_key(self, key: str, *, default_name: str = "user") -> UserProfile:
        """
        Load or create a profile that is namespaced by `key`.

        The profile file will be stored alongside the main profile as
        `profile-<safe_key>.json`. `key` is sanitized to contain only
        ASCII letters, digits, hyphen and underscore (others replaced by '_').

        Example:
            store.load_or_create_with_key('work', default_name='work-user')
        """
        # sanitize the key to avoid path traversal or odd characters in filenames
        safe_key = re.sub(r'[^A-Za-z0-9_-]', '_', key)
        path = self.path.parent / f"profile-{safe_key}.json"
        store = ProfileStore(path)
        p = store.load()
        if p is not None:
            return p
        p = UserProfile(display_name=default_name)
        store.save(p)
        return p
