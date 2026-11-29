#!/usr/bin/env bash
set -Eeuo pipefail

# 考勤助手云备份 API 一键安装器
# Ubuntu 22.04/24.04, Python stdlib + SQLite + Nginx + existing Let's Encrypt IP cert

IP="121.37.133.217"
APP_DIR="/opt/kaoqin-cloud"
DB_DIR="/var/lib/kaoqin-cloud"
SERVICE="/etc/systemd/system/kaoqin-cloud.service"
NGINX="/etc/nginx/sites-available/default"
CERT_DIR="/etc/letsencrypt/live/attendance-prod"

if [[ "$(id -u)" -ne 0 ]]; then
  echo "请使用 root 账号运行"; exit 1
fi
if [[ ! -s "$CERT_DIR/fullchain.pem" || ! -s "$CERT_DIR/privkey.pem" ]]; then
  echo "未找到 HTTPS 证书：$CERT_DIR"; exit 1
fi

apt-get update -y
apt-get install -y python3 nginx

install -d -m 0750 "$APP_DIR" "$DB_DIR"
cat > "$APP_DIR/server.py" <<'PY'
#!/usr/bin/env python3
import hashlib, json, os, re, sqlite3, threading
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DB = "/var/lib/kaoqin-cloud/backups.sqlite3"
LOCK = threading.RLock()
MAX_BODY = 60 * 1024 * 1024

def now():
    return datetime.now(ZoneInfo("Asia/Shanghai")).isoformat(timespec="seconds")

def connect():
    c = sqlite3.connect(DB, timeout=30)
    c.row_factory = sqlite3.Row
    return c

def init_db():
    with LOCK, connect() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS user_events (id INTEGER PRIMARY KEY AUTOINCREMENT, event_type TEXT NOT NULL, user_ref TEXT NOT NULL DEFAULT '', phone_masked TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT '', detail TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL)""")
        c.execute("CREATE INDEX IF NOT EXISTS idx_user_events_created ON user_events(id DESC)")
        c.execute("""CREATE TABLE IF NOT EXISTS recovery_accounts (
          code_hash TEXT PRIMARY KEY,
          created_at TEXT NOT NULL,
          last_verified_at TEXT
        )""")
        c.execute("""CREATE TABLE IF NOT EXISTS recovery_attempts (
          ip TEXT NOT NULL,
          attempted_at TEXT NOT NULL
        )""")
        c.execute("CREATE INDEX IF NOT EXISTS idx_recovery_attempts_ip ON recovery_attempts(ip, attempted_at)")
        c.execute("""CREATE TABLE IF NOT EXISTS backup_history (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          code_hash TEXT NOT NULL,
          name TEXT NOT NULL,
          encrypted_data TEXT NOT NULL,
          created_at TEXT NOT NULL
        )""")
        c.execute("CREATE INDEX IF NOT EXISTS idx_history_code ON backup_history(code_hash, id DESC)")
        c.execute("""CREATE TABLE IF NOT EXISTS member_status (
          code_hash TEXT NOT NULL,
          member_id TEXT NOT NULL,
          is_deleted INTEGER NOT NULL DEFAULT 0,
          deleted_at TEXT,
          updated_at TEXT NOT NULL,
          PRIMARY KEY (code_hash, member_id)
        )""")
        c.execute("CREATE INDEX IF NOT EXISTS idx_member_status_code ON member_status(code_hash, is_deleted, deleted_at)")
        # Keep an old-format table as a compatibility landing zone; do not delete it.
        c.execute("""CREATE TABLE IF NOT EXISTS backups (
          code_hash TEXT PRIMARY KEY,
          encrypted_data TEXT NOT NULL,
          created_at TEXT,
          updated_at TEXT
        )""")
        c.commit()

def deletion_deadlines(deleted_at):
    if not deleted_at:
        return {"manualDeleteAllowed": False, "permanentDeleteAllowed": False,
                "manualDeleteAt": None, "permanentDeleteAt": None}
    deleted = datetime.fromisoformat(deleted_at.replace("Z", "+00:00"))
    if deleted.tzinfo is None:
        deleted = deleted.replace(tzinfo=timezone.utc)
    current = datetime.now(timezone.utc)
    manual_at = deleted + __import__("datetime").timedelta(days=30)
    permanent_at = deleted + __import__("datetime").timedelta(days=90)
    return {
        "manualDeleteAllowed": current >= manual_at,
        "permanentDeleteAllowed": current >= permanent_at,
        "manualDeleteAt": manual_at.isoformat(),
        "permanentDeleteAt": permanent_at.isoformat()
    }

def code_hash(code):
    if not isinstance(code, str) or not code.strip() or len(code) > 256:
        raise ValueError("无效的备份识别码")
    return hashlib.sha256(code.strip().encode("utf-8")).hexdigest()

class Handler(BaseHTTPRequestHandler):
    server_version = "KaoQinCloud/1.0"
    def log_message(self, fmt, *args):
        print("%s - %s" % (self.client_address[0], fmt % args), flush=True)
    def send_json(self, status, data):
        raw = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        # Android WebView loads the app from file:// (Origin: null).
        # Wildcard CORS is required for this code-protected backup API.
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Max-Age", "86400")
        self.send_header("Vary", "Origin")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)
    def read_body(self):
        try: n = int(self.headers.get("Content-Length", "0"))
        except ValueError: n = 0
        if n <= 0 or n > MAX_BODY: raise ValueError("请求内容为空或超过 60MB")
        obj = json.loads(self.rfile.read(n).decode("utf-8"))
        if not isinstance(obj, dict): raise ValueError("请求格式错误")
        return obj
    def do_GET(self):
        path = self.path.split("?", 1)[0].rstrip("/")
        if path == "/monitor/traffic":
            expected = "kqm_7c91e5a2b8d34f60_monitor_readonly_2026"
            supplied = self.headers.get("X-Monitor-Token", "")
            if not __import__("hmac").compare_digest(supplied, expected):
                return self.send_json(401, {"success": False, "error": "UNAUTHORIZED"})
            import time, datetime
            rx = tx = 0
            with open("/proc/net/dev", "r", encoding="utf-8") as f:
                for line in f.readlines()[2:]:
                    if ":" not in line: continue
                    iface, values = line.split(":", 1)
                    iface = iface.strip()
                    if iface == "lo": continue
                    fields = values.split()
                    if len(fields) >= 9:
                        rx += int(fields[0]); tx += int(fields[8])
            stamp = now()
            day_key = datetime.datetime.now().astimezone().strftime("%Y-%m-%d")
            month_key = datetime.datetime.now().astimezone().strftime("%Y-%m")
            current_ts = time.time()
            with LOCK, connect() as c:
                c.execute("""CREATE TABLE IF NOT EXISTS monitor_traffic_state (
                    id INTEGER PRIMARY KEY CHECK(id=1), last_rx INTEGER NOT NULL,
                    last_tx INTEGER NOT NULL, last_ts REAL NOT NULL,
                    day_key TEXT NOT NULL, month_key TEXT NOT NULL,
                    day_rx INTEGER NOT NULL DEFAULT 0, day_tx INTEGER NOT NULL DEFAULT 0,
                    month_rx INTEGER NOT NULL DEFAULT 0, month_tx INTEGER NOT NULL DEFAULT 0,
                    tracked_rx INTEGER NOT NULL DEFAULT 0, tracked_tx INTEGER NOT NULL DEFAULT 0
                )""")
                row = c.execute("SELECT * FROM monitor_traffic_state WHERE id=1").fetchone()
                if row is None:
                    c.execute("""INSERT INTO monitor_traffic_state
                        (id,last_rx,last_tx,last_ts,day_key,month_key)
                        VALUES (1,?,?,?,?,?)""", (rx,tx,current_ts,day_key,month_key))
                    delta_rx = delta_tx = elapsed = 0
                    day_rx = day_tx = month_rx = month_tx = tracked_rx = tracked_tx = 0
                else:
                    delta_rx = max(0, rx - row["last_rx"])
                    delta_tx = max(0, tx - row["last_tx"])
                    elapsed = max(0.001, current_ts - row["last_ts"])
                    day_rx = (row["day_rx"] if row["day_key"] == day_key else 0) + delta_rx
                    day_tx = (row["day_tx"] if row["day_key"] == day_key else 0) + delta_tx
                    month_rx = (row["month_rx"] if row["month_key"] == month_key else 0) + delta_rx
                    month_tx = (row["month_tx"] if row["month_key"] == month_key else 0) + delta_tx
                    tracked_rx = row["tracked_rx"] + delta_rx
                    tracked_tx = row["tracked_tx"] + delta_tx
                    c.execute("""UPDATE monitor_traffic_state SET last_rx=?,last_tx=?,last_ts=?,
                        day_key=?,month_key=?,day_rx=?,day_tx=?,month_rx=?,month_tx=?,
                        tracked_rx=?,tracked_tx=? WHERE id=1""",
                        (rx,tx,current_ts,day_key,month_key,day_rx,day_tx,month_rx,month_tx,tracked_rx,tracked_tx))
                c.commit()
            return self.send_json(200, {"success": True, "serverTime": stamp,
                "interfaceRxBytesSinceBoot": rx, "interfaceTxBytesSinceBoot": tx,
                "sampleRxBytes": delta_rx, "sampleTxBytes": delta_tx,
                "rxBytesPerSecond": round(delta_rx / elapsed, 1) if elapsed else 0,
                "txBytesPerSecond": round(delta_tx / elapsed, 1) if elapsed else 0,
                "dayRxBytesObserved": day_rx, "dayTxBytesObserved": day_tx,
                "monthRxBytesObserved": month_rx, "monthTxBytesObserved": month_tx,
                "trackedRxBytes": tracked_rx, "trackedTxBytes": tracked_tx,
                "trackingNote": "按监控采样期间网卡计数器增量累计；首次采样前及采样间隔外的历史不可追溯",
                "billing": {"available": False, "message": "尚未配置华为云账单 API 授权；网卡流量不等于账单计费流量"}})
        if path == "/monitor/resources":
            expected = "kqm_7c91e5a2b8d34f60_monitor_readonly_2026"
            supplied = self.headers.get("X-Monitor-Token", "")
            if not __import__("hmac").compare_digest(supplied, expected):
                return self.send_json(401, {"success": False, "error": "UNAUTHORIZED"})
            import shutil, time
            def read_meminfo():
                values = {}
                with open("/proc/meminfo", "r", encoding="utf-8") as f:
                    for line in f:
                        key, value = line.split(":", 1)
                        parts = value.strip().split()
                        if parts and parts[0].isdigit():
                            values[key] = int(parts[0]) * 1024
                total = values.get("MemTotal", 0)
                available = values.get("MemAvailable", values.get("MemFree", 0))
                used = max(0, total - available)
                return {"totalBytes": total, "usedBytes": used,
                        "availableBytes": available,
                        "usedPercent": round(used * 100 / total, 1) if total else 0}
            def cpu_snapshot():
                with open("/proc/stat", "r", encoding="utf-8") as f:
                    fields = list(map(int, f.readline().split()[1:]))
                idle = fields[3] + (fields[4] if len(fields) > 4 else 0)
                return sum(fields), idle
            cpu1 = cpu_snapshot()
            time.sleep(0.18)
            cpu2 = cpu_snapshot()
            total_delta = max(1, cpu2[0] - cpu1[0])
            idle_delta = max(0, cpu2[1] - cpu1[1])
            cpu_percent = round(max(0, min(100, (1 - idle_delta / total_delta) * 100)), 1)
            disk = shutil.disk_usage("/")
            try:
                with open("/proc/uptime", "r", encoding="utf-8") as f:
                    uptime_seconds = int(float(f.read().split()[0]))
            except Exception:
                uptime_seconds = 0
            return self.send_json(200, {"success": True, "serverTime": now(),
                "cpuPercent": cpu_percent,
                "memory": read_meminfo(),
                "disk": {"totalBytes": disk.total, "usedBytes": disk.used,
                         "freeBytes": disk.free,
                         "usedPercent": round(disk.used * 100 / disk.total, 1) if disk.total else 0},
                "uptimeSeconds": uptime_seconds})
        if path == "/monitor/backups":
            expected = "kqm_7c91e5a2b8d34f60_monitor_readonly_2026"
            supplied = self.headers.get("X-Monitor-Token", "")
            if not __import__("hmac").compare_digest(supplied, expected):
                return self.send_json(401, {"success": False, "error": "UNAUTHORIZED"})
            with LOCK, connect() as c:
                rows = c.execute("""SELECT name, created_at FROM backup_history
                    ORDER BY created_at DESC, id DESC LIMIT 100""").fetchall()
                total = c.execute("SELECT COUNT(*) AS n FROM backup_history").fetchone()["n"]
                legacy_rows = c.execute("""SELECT updated_at, created_at FROM backups
                    WHERE encrypted_data IS NOT NULL AND encrypted_data != ''""").fetchall()
            items = [{"name": r["name"], "createdAt": r["created_at"]} for r in rows]
            for r in legacy_rows:
                stamp = r["updated_at"] or r["created_at"] or ""
                if stamp and not any(x["createdAt"] == stamp for x in items):
                    items.append({"name": "原有云端备份", "createdAt": stamp})
            items.sort(key=lambda x: x["createdAt"], reverse=True)
            return self.send_json(200, {"success": True, "total": int(total) + len(legacy_rows),
                "backups": items[:100], "serverTime": now()})
        if path == "/monitor/users":
            expected = "kqm_7c91e5a2b8d34f60_monitor_readonly_2026"
            supplied = self.headers.get("X-Monitor-Token", "")
            if not __import__("hmac").compare_digest(supplied, expected):
                return self.send_json(401, {"success": False, "error": "UNAUTHORIZED"})
            with LOCK, connect() as c:
                total = c.execute("SELECT COUNT(DISTINCT user_ref) AS n FROM user_events WHERE event_type='register' AND user_ref!=''").fetchone()["n"]
                bound = c.execute("SELECT COUNT(DISTINCT user_ref) AS n FROM user_events WHERE event_type='phone_bound' AND status='success' AND user_ref!=''").fetchone()["n"]
                today = datetime.now().astimezone().date().isoformat()
                today_new = c.execute("SELECT COUNT(DISTINCT user_ref) AS n FROM user_events WHERE event_type='register' AND substr(created_at,1,10)=?", (today,)).fetchone()["n"]
                restored = c.execute("SELECT COUNT(*) AS n FROM user_events WHERE event_type='restore' AND status='success' AND substr(created_at,1,10)=?", (today,)).fetchone()["n"]
                rows = c.execute("SELECT event_type,user_ref,phone_masked,status,detail,created_at FROM user_events ORDER BY id DESC LIMIT 100").fetchall()
            labels = {"register":"用户注册","phone_bound":"手机号绑定","phone_changed":"手机号更换","sms_sent":"短信发送","sms_verified":"短信验证","restore":"云端恢复","recovery_code_created":"恢复码生成","recovery_code_rotated":"恢复码轮换"}
            items = [{"type":r["event_type"],"label":labels.get(r["event_type"],r["event_type"]),"userRef":r["user_ref"],"phone":r["phone_masked"],"status":r["status"],"detail":r["detail"],"createdAt":r["created_at"]} for r in rows]
            return self.send_json(200, {"success":True,"registeredUsers":int(total),"boundUsers":int(bound),"todayRegistered":int(today_new),"todayRestores":int(restored),"events":items,"serverTime":now()})
        if self.path.rstrip("/") in ("", "/health"):
            return self.send_json(200, {"success": True, "service": "考勤助手云服务", "https": "由 Nginx 提供"})
        return self.send_json(404, {"success": False, "error": "NOT_FOUND"})
    def do_POST(self):
        try:
            data = self.read_body()
            path = self.path.split("?", 1)[0].rstrip("/")
            if path == "/recovery/register":
                recovery_code = data.get("recoveryCode")
                rh = code_hash(recovery_code)
                if not re.fullmatch(r"[a-fA-F0-9]{48}", recovery_code or ""):
                    raise ValueError("恢复码格式错误")
                stamp = now()
                with LOCK, connect() as c:
                    row = c.execute("SELECT code_hash FROM recovery_accounts WHERE code_hash=?", (rh,)).fetchone()
                    if not row:
                        c.execute("INSERT INTO recovery_accounts(code_hash,created_at) VALUES(?,?)", (rh,stamp))
                        c.commit()
                return self.send_json(200, {"success": True, "registered": True, "serverTime": stamp})

            if path == "/recovery/verify":
                recovery_code = data.get("recoveryCode")
                rh = code_hash(recovery_code)
                if not re.fullmatch(r"[a-fA-F0-9]{48}", recovery_code or ""):
                    raise ValueError("恢复码格式错误")
                # Nginx proxies requests to localhost; client_address would therefore
                # be 127.0.0.1 for every phone. Use the real address set by our Nginx config.
                ip = (self.headers.get("X-Real-IP") or self.client_address[0]).split(",")[0].strip()
                stamp = now()
                with LOCK, connect() as c:
                    # Parse ISO timestamps numerically; lexical comparison against SQLite datetime text is unsafe.
                    c.execute("DELETE FROM recovery_attempts WHERE julianday(attempted_at) <= julianday('now','-15 minutes')")
                    oldest = c.execute("SELECT attempted_at FROM recovery_attempts WHERE ip=? AND julianday(attempted_at) > julianday('now','-15 minutes') ORDER BY julianday(attempted_at) ASC LIMIT 1", (ip,)).fetchone()
                    attempts = c.execute("SELECT COUNT(*) FROM recovery_attempts WHERE ip=? AND julianday(attempted_at) > julianday('now','-15 minutes')", (ip,)).fetchone()[0]
                    if attempts >= 12:
                        c.commit()
                        retry = 900
                        if oldest:
                            try:
                                first = datetime.fromisoformat(oldest["attempted_at"].replace("Z", "+00:00"))
                                if first.tzinfo is None:
                                    first = first.replace(tzinfo=timezone.utc)
                                retry = max(1, int((first + timedelta(minutes=15) - datetime.now(timezone.utc)).total_seconds()))
                            except Exception:
                                pass
                        return self.send_json(429, {"success":False,"error":"RATE_LIMIT","message":"验证次数较多，请再等一会儿","retryAfterSeconds":retry})
                    c.execute("INSERT INTO recovery_attempts(ip,attempted_at) VALUES(?,?)", (ip,stamp))
                    row = c.execute("SELECT code_hash FROM recovery_accounts WHERE code_hash=?", (rh,)).fetchone()
                    if row:
                        c.execute("UPDATE recovery_accounts SET last_verified_at=? WHERE code_hash=?", (stamp,rh))
                    c.commit()
                if not row:
                    return self.send_json(404, {"success":False,"error":"RECOVERY_NOT_FOUND","message":"恢复码不存在或尚未在旧设备完成云端备份"})
                return self.send_json(200, {"success":True,"verified":True,"serverTime":stamp})

            h = code_hash(data.get("code"))

            if path == "/member/delete":
                member_id = str(data.get("memberId") or "").strip()
                if not member_id or len(member_id) > 128:
                    raise ValueError("无效的成员ID")
                stamp = now()
                with LOCK, connect() as c:
                    old = c.execute(
                        "SELECT is_deleted, deleted_at FROM member_status WHERE code_hash=? AND member_id=?",
                        (h, member_id)
                    ).fetchone()
                    if old and old["is_deleted"]:
                        deleted_at = old["deleted_at"]
                    else:
                        deleted_at = stamp
                        c.execute("""INSERT INTO member_status
                            (code_hash, member_id, is_deleted, deleted_at, updated_at)
                            VALUES (?, ?, 1, ?, ?)
                            ON CONFLICT(code_hash, member_id) DO UPDATE SET
                              is_deleted=1, deleted_at=excluded.deleted_at,
                              updated_at=excluded.updated_at""",
                            (h, member_id, deleted_at, stamp))
                    c.commit()
                return self.send_json(200, {
                    "success": True, "memberId": member_id,
                    "deletedAt": deleted_at, "serverTime": stamp,
                    **deletion_deadlines(deleted_at)
                })

            if path == "/members/status":
                with LOCK, connect() as c:
                    rows = c.execute("""SELECT member_id, is_deleted, deleted_at
                        FROM member_status WHERE code_hash=?""", (h,)).fetchall()
                members = []
                for row in rows:
                    item = {"memberId": row["member_id"],
                            "deleted": bool(row["is_deleted"]),
                            "deletedAt": row["deleted_at"]}
                    item.update(deletion_deadlines(row["deleted_at"]))
                    members.append(item)
                return self.send_json(200, {
                    "success": True, "serverTime": now(), "members": members
                })

            if path == "/members/merge":
                normal_ids = data.get("currentNormalIds", [])
                backup_members = data.get("backupMembers", [])
                if not isinstance(normal_ids, list) or not isinstance(backup_members, list):
                    raise ValueError("成员列表格式错误")
                normal_ids = {str(x).strip() for x in normal_ids
                              if isinstance(x, (str, int)) and str(x).strip()}
                stamp = now()
                with LOCK, connect() as c:
                    # 当前正常成员优先：服务器标记为正常
                    for member_id in normal_ids:
                        c.execute("""INSERT INTO member_status
                            (code_hash, member_id, is_deleted, deleted_at, updated_at)
                            VALUES (?, ?, 0, NULL, ?)
                            ON CONFLICT(code_hash, member_id) DO UPDATE SET
                              is_deleted=0, deleted_at=NULL, updated_at=excluded.updated_at""",
                            (h, member_id, stamp))
                    # 仅对备份中已删除且当前不正常的成员做合并；
                    # 已有服务器删除时间绝不被旧备份覆盖。
                    for item in backup_members:
                        if not isinstance(item, dict):
                            continue
                        member_id = str(item.get("memberId") or "").strip()
                        if not member_id or len(member_id) > 128 or member_id in normal_ids:
                            continue
                        if not item.get("deleted"):
                            # Backup says this member is active: backup state wins
                            # unless the member was already in the pre-restore normal set.
                            c.execute("""INSERT INTO member_status
                                (code_hash, member_id, is_deleted, deleted_at, updated_at)
                                VALUES (?, ?, 0, NULL, ?)
                                ON CONFLICT(code_hash, member_id) DO UPDATE SET
                                  is_deleted=0, deleted_at=NULL, updated_at=excluded.updated_at""",
                                (h, member_id, stamp))
                            continue
                        old = c.execute("""SELECT is_deleted FROM member_status
                            WHERE code_hash=? AND member_id=?""", (h, member_id)).fetchone()
                        if old and old["is_deleted"]:
                            continue
                        c.execute("""INSERT INTO member_status
                            (code_hash, member_id, is_deleted, deleted_at, updated_at)
                            VALUES (?, ?, 1, ?, ?)
                            ON CONFLICT(code_hash, member_id) DO UPDATE SET
                              is_deleted=1, deleted_at=excluded.deleted_at,
                              updated_at=excluded.updated_at""",
                            (h, member_id, stamp, stamp))
                    c.commit()
                    rows = c.execute("""SELECT member_id, is_deleted, deleted_at
                        FROM member_status WHERE code_hash=?""", (h,)).fetchall()
                members = []
                for row in rows:
                    item = {"memberId": row["member_id"],
                            "deleted": bool(row["is_deleted"]),
                            "deletedAt": row["deleted_at"]}
                    item.update(deletion_deadlines(row["deleted_at"]))
                    members.append(item)
                return self.send_json(200, {
                    "success": True, "serverTime": stamp, "members": members
                })

            if path == "/backup":
                payload = data.get("encryptedData", data.get("encrypted_data"))
                if not isinstance(payload, str) or not payload:
                    raise ValueError("缺少 encryptedData")
                name = data.get("name") or data.get("backupName") or (datetime.now().strftime("%Y年%m月") + "考勤备份")
                name = str(name)[:100]
                stamp = now()
                replace_id = data.get("replaceId")
                with LOCK, connect() as c:
                    existing = c.execute("SELECT id,name,created_at FROM backup_history WHERE code_hash=? ORDER BY id DESC LIMIT 5", (h,)).fetchall()
                    if len(existing) >= 5:
                        if replace_id in (None, ""):
                            items = [{"id":r["id"],"name":r["name"],"createdAt":r["created_at"]} for r in existing]
                            return self.send_json(409, {"success":False,"error":"BACKUP_LIMIT","message":"已有五条备份，请选择一条替换","backups":items})
                        try:
                            replace_id = int(replace_id)
                        except (TypeError, ValueError):
                            return self.send_json(400, {"success":False,"error":"INVALID_REPLACE_ID"})
                        owned = c.execute("SELECT id FROM backup_history WHERE code_hash=? AND id=?", (h,replace_id)).fetchone()
                        if not owned:
                            return self.send_json(404, {"success":False,"error":"REPLACE_NOT_FOUND"})
                        c.execute("DELETE FROM backup_history WHERE code_hash=? AND id=?", (h,replace_id))
                    elif replace_id not in (None, ""):
                        return self.send_json(409, {"success":False,"error":"REPLACEMENT_NOT_NEEDED"})
                    c.execute("INSERT INTO backup_history(code_hash,name,encrypted_data,created_at) VALUES(?,?,?,?)", (h,name,payload,stamp))
                    new_id = c.execute("SELECT last_insert_rowid()").fetchone()[0]
                    c.commit()
                return self.send_json(200, {"success": True, "id": new_id, "name": name, "createdAt": stamp})
            if path == "/backups":
                with LOCK, connect() as c:
                    rows = c.execute("SELECT id,name,created_at FROM backup_history WHERE code_hash=? ORDER BY id DESC LIMIT 5", (h,)).fetchall()
                    # Include a legacy single backup in the list if no history has been created yet.
                    legacy = c.execute("SELECT encrypted_data,created_at,updated_at FROM backups WHERE code_hash=?", (h,)).fetchone()
                items = [{"id":r["id"],"name":r["name"],"createdAt":r["created_at"]} for r in rows]
                if not items and legacy:
                    items = [{"id":"legacy","name":"原有云端备份","createdAt":legacy["updated_at"] or legacy["created_at"] or ""}]
                return self.send_json(200, {"success": True, "backups": items, "items": items})
            if path == "/backups/delete":
                backup_id = data.get("id")
                try:
                    backup_id = int(backup_id)
                except (TypeError, ValueError):
                    return self.send_json(400, {"success":False,"error":"INVALID_BACKUP_ID"})
                with LOCK, connect() as c:
                    cur = c.execute("DELETE FROM backup_history WHERE code_hash=? AND id=?", (h, backup_id))
                    c.commit()
                    if cur.rowcount != 1:
                        return self.send_json(404, {"success":False,"error":"BACKUP_NOT_FOUND","message":"备份不存在或已删除"})
                return self.send_json(200, {"success":True,"deleted":True,"id":backup_id})
            if path == "/restore":
                backup_id = data.get("backupId", data.get("backup_id", data.get("id")))
                with LOCK, connect() as c:
                    if backup_id not in (None, "", "legacy"):
                        row = c.execute("SELECT id,name,encrypted_data,created_at FROM backup_history WHERE code_hash=? AND id=?", (h,int(backup_id))).fetchone()
                    elif backup_id == "legacy":
                        row = None
                    else:
                        row = c.execute("SELECT id,name,encrypted_data,created_at FROM backup_history WHERE code_hash=? ORDER BY id DESC LIMIT 1", (h,)).fetchone()
                    if row:
                        result = {"success":True,"id":row["id"],"name":row["name"],"encryptedData":row["encrypted_data"],"createdAt":row["created_at"]}
                    else:
                        legacy = c.execute("SELECT encrypted_data,created_at,updated_at FROM backups WHERE code_hash=?", (h,)).fetchone()
                        if legacy:
                            result = {"success":True,"name":"原有云端备份","encryptedData":legacy["encrypted_data"],"createdAt":legacy["updated_at"] or legacy["created_at"] or ""}
                        else:
                            return self.send_json(404, {"success":False,"error":"NOT_FOUND","message":"没有找到云端备份"})
                return self.send_json(200, result)
            return self.send_json(404, {"success":False,"error":"NOT_FOUND"})
        except (ValueError, TypeError, UnicodeDecodeError, json.JSONDecodeError) as e:
            return self.send_json(400, {"success":False,"error":str(e)})
        except Exception as e:
            print("API error:", repr(e), flush=True)
            return self.send_json(500, {"success":False,"error":"SERVER_ERROR"})
    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Max-Age", "86400")
        self.send_header("Content-Length", "0")
        self.end_headers()

if __name__ == "__main__":
    init_db()
    ThreadingHTTPServer(("127.0.0.1", 8787), Handler).serve_forever()
PY
chmod 0750 "$APP_DIR/server.py"

cat > "$SERVICE" <<'UNIT'
[Unit]
Description=KaoQin Cloud Backup API
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/opt/kaoqin-cloud
ExecStart=/usr/bin/python3 /opt/kaoqin-cloud/server.py
Restart=always
RestartSec=3
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=full
ReadWritePaths=/var/lib/kaoqin-cloud

[Install]
WantedBy=multi-user.target
UNIT

cat > "$NGINX" <<EOF
server {
    listen 80;
    server_name $IP;
    return 301 https://\$host\$request_uri;
}
server {
    listen 443 ssl;
    server_name $IP;
    ssl_certificate $CERT_DIR/fullchain.pem;
    ssl_certificate_key $CERT_DIR/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    client_max_body_size 60m;
    location / {
        proxy_pass http://127.0.0.1:8787;
        proxy_http_version 1.1;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
    }
}
EOF

systemctl daemon-reload
systemctl enable --now kaoqin-cloud
nginx -t
systemctl reload nginx
sleep 2
echo
echo "=== 服务检查 ==="
systemctl is-active kaoqin-cloud
systemctl is-active nginx
curl -fsS "https://$IP/health"
echo
echo "=== 安装完成：HTTPS + 考勤备份 API ==="
echo "API 地址：https://$IP"
echo "接口：POST /backup、POST /backups、POST /restore"
