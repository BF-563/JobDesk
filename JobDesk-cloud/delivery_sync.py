"""Receive and summarize minimal delivery events from the local JobDesk client."""
from collections import Counter
from datetime import UTC, datetime, timedelta, timezone
import json
import re

from resume_match import LABELS, choose

STATUSES = {"已打招呼", "已投递", "待核实", "投递失败"}
REPLIES = {"waiting":"等待回复", "replied":"已回复", "unverified":"待核实",
           "sign_in":"需重新登录", "browser_closed":"浏览器已关闭"}
HONG_KONG = timezone(timedelta(hours=8))

SCHEMA = """
CREATE TABLE IF NOT EXISTS delivery_sync (
    event_id TEXT PRIMARY KEY,
    job_ref TEXT NOT NULL,
    at TEXT NOT NULL,
    status TEXT NOT NULL,
    payload TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS delivery_sync_job ON delivery_sync(job_ref, at, event_id);
"""


def record(connection, body):
    if not isinstance(body, dict) or set(body)!={"events"} or not isinstance(body.get("events"), list):
        raise ValueError("缺少事件列表")
    events = body["events"]
    if not 1 <= len(events) <= 25:
        raise ValueError("每批需包含 1 到 25 条记录")
    accepted = []
    for event in events:
        if not isinstance(event, dict):
            raise ValueError("事件格式无效")
        fields = {}
        for name, limit in (
            ("event_id", 32), ("job_ref", 160), ("status", 12), ("at", 40),
            ("title", 120), ("company", 120), ("city", 80), ("salary", 60),
        ):
            value = event.get(name, "")
            if not isinstance(value, str) or len(value) > limit:
                raise ValueError("事件字段无效")
            fields[name] = value.strip()
        if not re.fullmatch(r"[a-f0-9]{32}", fields["event_id"]):
            raise ValueError("事件编号无效")
        if not re.fullmatch(r"[A-Za-z0-9_~-]{1,160}", fields["job_ref"]):
            raise ValueError("职位编号无效")
        if set(event)-set(fields):
            raise ValueError("事件含额外字段")
        if fields["status"] in REPLIES:
            if set(event) != {"event_id","job_ref","at","status"}:
                raise ValueError("仅接受回复状态")
            if not connection.execute("SELECT 1 FROM delivery_sync WHERE job_ref=? AND status IN ('已投递','已打招呼','待核实','投递失败')", (fields["job_ref"],)).fetchone():
                raise ValueError("尚无对应投递")
        elif fields["status"] not in STATUSES or not fields["title"]:
            raise ValueError("职位或状态无效")
        instant = datetime.fromisoformat(fields["at"])
        if instant.tzinfo is None or instant > datetime.now(UTC) + timedelta(minutes=5):
            raise ValueError("事件时间需带时区，且不能比服务器时间晚超过五分钟")
        fields["at"] = instant.astimezone(UTC).isoformat(timespec="milliseconds")
        payload = json.dumps(fields, ensure_ascii=False, sort_keys=True)
        event_id = fields["event_id"]
        stored = connection.execute(
            "SELECT payload FROM delivery_sync WHERE event_id=?", (event_id,)
        ).fetchone()
        if stored and stored[0] != payload:
            raise ValueError("事件编号与已保存记录冲突")
        if not stored:
            connection.execute("INSERT INTO delivery_sync VALUES (?,?,?,?,?)",
                               (event_id, fields["job_ref"], fields["at"], fields["status"], payload))
        accepted.append(event_id)
    return {"accepted": accepted}


def summarize(connection):
    replies = {ref: (REPLIES[status], at) for ref,status,at in connection.execute("""
        SELECT job_ref,status,at FROM (
          SELECT job_ref,status,at, ROW_NUMBER() OVER (
            PARTITION BY job_ref ORDER BY (status='replied') DESC, at DESC, rowid DESC
          ) AS pos FROM delivery_sync WHERE status IN ('waiting','replied','unverified','sign_in','browser_closed')
        ) WHERE pos=1
    """)}
    latest = connection.execute("""
        SELECT payload FROM (
            SELECT payload, at, rowid AS sequence, ROW_NUMBER() OVER (
                PARTITION BY job_ref ORDER BY at DESC, rowid DESC
            ) AS position
            FROM delivery_sync WHERE status IN ('已投递','已打招呼','待核实','投递失败')
        ) WHERE position=1 ORDER BY at DESC, sequence DESC
    """)
    counts, roles = Counter(), Counter()
    recent = []
    for (payload,) in latest:
        item = json.loads(payload)
        counts[item["status"]] += 1
        role = choose({"title": item["title"], "jd": ""}, LABELS)["key"]
        roles[role or "other"] += 1
        item["reply"], item["reply_at"] = replies.get(item["job_ref"], ("尚未检查", None))
        recent.append(item)
    counts_by_day = Counter()
    today = datetime.now(HONG_KONG).date()
    first = today - timedelta(days=6)
    lower = datetime.combine(first, datetime.min.time(), tzinfo=HONG_KONG).astimezone(UTC)
    confirmed = connection.execute(
        """SELECT job_ref, at FROM delivery_sync WHERE status='已投递'
        AND at>=? GROUP BY job_ref, at""", (lower.isoformat(timespec="milliseconds"),)
    )
    seen = set()
    for ref, instant in confirmed:
        day = datetime.fromisoformat(instant).astimezone(HONG_KONG).date()
        if (ref, day) not in seen:
            seen.add((ref, day))
            counts_by_day[day] += 1
    days = [first + timedelta(days=index) for index in range(7)]
    return {
        "counts": {name: counts[name] for name in ("已投递", "已打招呼", "待核实", "投递失败")},
        "roles": [{"name": label, "count": roles[key]} for key, label in (*LABELS.items(), ("other", "其他方向"))],
        "days": [{"date": day.isoformat(), "count": counts_by_day[day]} for day in days],
        "recent": recent,
    }
