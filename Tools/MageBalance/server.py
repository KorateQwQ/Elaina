"""Loopback-only bridge; the HTTP API cannot choose a destination file."""
from __future__ import annotations
import argparse
import json
import math
import os
from pathlib import Path
import re
import tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = ROOT / "ElainaModSkills" / "Data" / "SkillBalance.json"
HTML_PATH = Path(__file__).with_name("index.html")
DPS_SOURCE_PATH = ROOT.parent / "KL" / "Utils" / "KLDpsHelper.cs"
SCHEMA = "elaina-mage-balance-v2"
MAX_BYTES = 64 * 1024

def read_dps_curve(path=DPS_SOURCE_PATH):
    """Read literal KL nodes without evaluating C# or maintaining a second live table."""
    source = Path(path).read_text(encoding="utf-8-sig")
    source = re.sub(r"/\*.*?\*/|//[^\r\n]*", "", source, flags=re.S)
    match = re.search(r"\bfloat\s*\[\s*\]\s+stateDps\s*=\s*\[([^\]]*)\]\s*;", source)
    if match is None:
        raise ValueError("未找到 KL 的 float[] stateDps 数组；需要保留数值字面量数组格式。")
    tokens = match[1].strip().rstrip(",").split(",")
    if len(tokens) != 19:
        raise ValueError("KL DPS 曲线需要 19 个节点（初始值及 18 个阶段）。")
    values = []
    for token in tokens:
        token = token.strip()
        if not re.fullmatch(r"\+?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?[fF]?", token):
            raise ValueError("KL DPS 节点必须是正数常量，不能包含表达式。")
        value = float(token.rstrip("fF"))
        if not math.isfinite(value) or not 1 <= value <= 1000000 or (values and value <= values[-1]):
            raise ValueError("KL DPS 节点必须在 1..1000000 内严格递增，以便页面反推等级。")
        values.append(value)
    return {"path": str(path), "values": values}

def number(obj, key, lo, hi, integer=False):
    value = obj.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not lo <= value <= hi:
        raise ValueError(f"{key} 必须在 {lo}..{hi} 范围内。")
    if integer and value != int(value):
        raise ValueError(f"{key} 必须是整数。")
    return value

def skill_growth(row):
    if "growthStartLevel" in row:
        number(row, "growthStartLevel", 0, 1000, True)
    # Optional v2 fields; legacy files retain the exact phase-based progression.
    mode = row.get("growthMode", "phase")
    if mode not in ("phase", "interval"):
        raise ValueError("growthMode 必须是 phase 或 interval。")
    if "levelInterval" in row:
        number(row, "levelInterval", 1, 1000, True)
    if "maxLevel" in row:
        number(row, "maxLevel", 0, 1000, True)
    if "flight" in row:
        flight = row["flight"]
        if not isinstance(flight, dict):
            raise ValueError("flight 必须是对象。")
        bounds = {"baseSpeed": (1, 40), "learnedSpeedBonus": (0, 5), "speedBonusPerLevel": (0, 1),
                  "boostMultiplier": (1, 3), "boostManaPerSecond": (0, 1000), "holdSeconds": (.05, 2),
                  "dashMultiplier": (1, 5), "dashManaCost": (0, 10000), "dashSeconds": (1 / 60, 1),
                  "dashCooldownSeconds": (.1, 60), "handlingPercent": (1, 100), "dashRecoverySeconds": (1 / 60, .5)}
        for key, (lo, hi) in bounds.items():
            if key in flight:
                number(flight, key, lo, hi)
        if flight.get("dashCooldownSeconds", 1) < flight.get("dashSeconds", .4):
            raise ValueError("冲刺冷却不能短于冲刺持续时间。")

def ratio_curve(row, hi=5):
    """Optional [[level, coefficient], ...]; hi is 5 for DPS ratios and 200 for K."""
    curve = row.get("ratioCurve")
    if curve is None:
        return
    if not isinstance(curve, list) or len(curve) > 16:
        raise ValueError("ratioCurve 必须是最多 16 项的数组。")
    previous = 0
    for point in curve:
        if not isinstance(point, list) or len(point) != 2:
            raise ValueError("ratioCurve 的每项必须是 [等级, 倍率]。")
        level = number({"level": point[0]}, "level", 1, 1000, True)
        number({"ratio": point[1]}, "ratio", 0, hi)
        if level <= previous:
            raise ValueError("ratioCurve 等级必须严格递增。")
        previous = level

LOADOUT_STAGES = 18
TOKEN = r"[A-Za-z][A-Za-z0-9_]{0,63}"

def loadouts(c):
    """Optional per-stage recommended gear; ids are page keys, mapped to items by the mod."""
    rows = c.get("loadouts")
    if rows is None:
        return
    if not isinstance(rows, list) or len(rows) != LOADOUT_STAGES:
        raise ValueError(f"loadouts 必须是 {LOADOUT_STAGES} 项的数组。")
    for index, row in enumerate(rows, 1):
        if not isinstance(row, dict) or row.get("stage") != index or isinstance(row.get("stage"), bool):
            raise ValueError(f"loadouts 第 {index} 项的 stage 必须是 {index}。")
        name = row.get("name")
        if not isinstance(name, str) or not name.strip() or len(name.encode("utf-16-le")) // 2 > 64:
            raise ValueError("配装名称不能为空或超过 64 字符。")
        if not isinstance(row.get("armor"), str) or not re.fullmatch(TOKEN, row["armor"]):
            raise ValueError("配装护甲 ID 无效。")
        if row.get("slots") not in (5, 6, 7) or isinstance(row.get("slots"), bool):
            raise ValueError("配装饰品槽必须是 5、6 或 7。")
        items = row.get("items")
        if not isinstance(items, list) or len(items) != 7:
            raise ValueError("配装饰品必须是 7 项的数组。")
        for item in items:
            if not isinstance(item, dict) or not all(isinstance(item.get(k), str) and re.fullmatch(TOKEN, item[k]) for k in ("id", "prefix")):
                raise ValueError("配装饰品 ID 或前缀无效。")
            # vPrefix: page-only vanilla comparison prefix, optional for older files; the mod ignores it.
            if "vPrefix" in item and not (isinstance(item["vPrefix"], str) and re.fullmatch(TOKEN, item["vPrefix"])):
                raise ValueError("配装饰品原版前缀无效。")
        mana = number(row, "baseMana", 20, 200, True)
        if mana % 20:
            raise ValueError("基础魔力必须是 20 的倍数（魔力水晶）。")
        life = number(row, "maxLife", 100, 500, True)
        if life % 20 if life <= 400 else life % 5:
            raise ValueError("最大生命 400 以内按 20、之后按 5 一档。")

def validate_payload(payload):
    if not isinstance(payload, dict) or payload.get("schema") != SCHEMA:
        raise ValueError("不支持的配置格式。")
    c = payload.get("configuration")
    if not isinstance(c, dict) or c.get("version") != 2:
        raise ValueError("配置版本无效。")
    number(c, "rate", 0, 20)
    if "occupyRatio" not in c:
        c["occupyRatio"] = 0
    number(c, "occupyRatio", 0, 5)
    progression = c.get("progression")
    if not isinstance(progression, dict): raise ValueError("progression 缺失。")
    number(progression, "phaseSize", 1, 20, True)
    number(progression, "previewLevel", 1, 1000, True)
    loadouts(c)
    rows = c.get("skills")
    if not isinstance(rows, list) or len(rows) > 32:
        raise ValueError("skills 必须是最多 32 项的数组。")
    basics = c.get("basicAttacks")
    if not isinstance(basics, list) or not 1 <= len(basics) <= 32:
        raise ValueError("basicAttacks 必须是 1–32 项的数组。")
    basic_ids = set()
    for row in basics:
        if not isinstance(row, dict):
            raise ValueError("普攻必须是对象。")
        key, name = row.get("id"), row.get("name")
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_.-]{0,63}", key) or key in basic_ids:
            raise ValueError("普攻 ID 无效或重复。")
        if not isinstance(name, str) or not name.strip() or len(name.encode("utf-16-le")) // 2 > 64:
            raise ValueError("普攻名称不能为空或超过 64 字符。")
        basic_ids.add(key)
        number(row, "ratio", 0, 5)
        ratio_curve(row)
        number(row, "cost", 0, 10000)
        number(row, "interval", .05, 10)
        number(row, "shots", 1, 100, True)
        number(row, "unlockStageCap", 1, 1000, True)
        number(row, "unlockLevel", 1, 1000, True)
        number(row, "levelsPerPhase", 1, 10, True)
        skill_growth(row)
    if not isinstance(c.get("selectedBasicAttackId"), str) or c["selectedBasicAttackId"] not in basic_ids:
        raise ValueError("参考普攻 ID 无效。")
    ids = set()
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("技能必须是对象。")
        key, name = row.get("id"), row.get("name")
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_.-]{0,63}", key) or key in ids or key in basic_ids:
            raise ValueError("技能 ID 无效或与普攻重复；普通攻击使用独立参数。")
        if not isinstance(name, str) or not name.strip() or len(name.encode("utf-16-le")) // 2 > 64:
            raise ValueError("技能名称不能为空或超过 64 字符。")
        ids.add(key)
        if "basicShotId" in row:
            if not isinstance(row["basicShotId"], str) or row["basicShotId"] not in basic_ids:
                raise ValueError("basicShotId 必须指向已有普攻。")
            number(row, "shotMultiplier", 0, 5)
        elif "shotMultiplier" in row:
            raise ValueError("shotMultiplier 缺少 basicShotId。")
        for field in ("energyCost", "energyBudget"):
            if field in row:
                number(row, field, 0, 8, True)
        if "energyEfficiency" in row:
            number(row, "energyEfficiency", 0, 200)
        if "durationSeconds" in row:
            number(row, "durationSeconds", 1, 600)
        number(row, "cost", 0, 10000)
        if "costPercent" not in row:
            row["costPercent"] = 0
        number(row, "costPercent", 0, 100)
        if row["costPercent"] > 0 and not row["cost"]:
            raise ValueError("百分比投入需要正的固定消耗。")
        number(row, "cd", .1, 600)
        if "ratio" in row:
            number(row, "ratio", 0, 5)
        if "cdRatio" not in row:
            row["cdRatio"] = 1
        number(row, "cdRatio", 0, 1)
        number(row, "k", 0, 200)
        ratio_curve(row, 5 if "ratio" in row else 200)
        number(row, "cast", 0, 60)
        number(row, "shots", 1, 100, True)
        number(row, "unlockStageCap", 1, 1000, True)
        number(row, "unlockLevel", 1, 1000, True)
        number(row, "levelsPerPhase", 1, 10, True)
        skill_growth(row)
    return {"schema": SCHEMA, "configuration": c}

def atomic_save(path, payload):
    data = (json.dumps(validate_payload(payload), ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")
    if len(data) > MAX_BYTES:
        raise ValueError("参数超过 64 KiB，不能保存包含事件日志的试算结果。")
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".SkillBalance-", suffix=".tmp", delete=False) as file:
            temporary = Path(file.name)
            file.write(data)
            file.flush()
            os.fsync(file.fileno())
        os.replace(temporary, path)
        temporary = None
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)

class Handler(BaseHTTPRequestHandler):
    def allowed(self):
        expected = f"127.0.0.1:{self.server.server_port}"
        if self.headers.get("Host") != expected:
            self.reply(403, {"error": "只接受本机编辑器请求。"})
            return False
        origin = self.headers.get("Origin")
        if origin is not None and origin != f"http://{expected}":
            self.reply(403, {"error": "不允许跨站请求。"})
            return False
        return True

    def reply(self, status, body, content_type="application/json; charset=utf-8"):
        data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; connect-src 'self'; img-src 'self' data:")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if not self.allowed(): return
        route = urlsplit(self.path).path
        if route in ("/", "/index.html"):
            self.reply(200, HTML_PATH.read_bytes(), "text/html; charset=utf-8")
        elif route == "/LOADOUT-AUDIT.md":
            self.reply(200, HTML_PATH.with_name("LOADOUT-AUDIT.md").read_bytes(), "text/plain; charset=utf-8")
        elif route == "/favicon.ico":
            self.reply(204, b"", "image/x-icon")
        elif route == "/api/info":
            self.reply(200, {"tool": "elaina-mage-balance", "schema": SCHEMA, "path": str(self.server.config_path), "dpsSource": str(self.server.dps_source_path)})
        elif route == "/api/dps-curve":
            try:
                self.reply(200, read_dps_curve(self.server.dps_source_path))
            except (OSError, ValueError) as error:
                self.reply(422, {"error": str(error)})
        elif route == "/api/skill-balance":
            try:
                if self.server.config_path.stat().st_size > MAX_BYTES: raise ValueError("配置超过 64 KiB。")
                data = validate_payload(json.loads(self.server.config_path.read_text(encoding="utf-8-sig")))
                self.reply(200, {"path": str(self.server.config_path), "data": data})
            except (OSError, ValueError) as error:
                self.reply(422, {"error": str(error)})
        else:
            self.reply(404, {"error": "没有此接口。"})

    def do_PUT(self):
        if not self.allowed(): return
        if urlsplit(self.path).path != "/api/skill-balance":
            self.reply(404, {"error": "没有此接口。"}); return
        if self.headers.get("Content-Type", "").split(";")[0].strip() != "application/json":
            self.reply(415, {"error": "需要 application/json。"}); return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= MAX_BYTES: raise ValueError("请求为空或超过 64 KiB。")
            payload = json.loads(self.rfile.read(length).decode("utf-8-sig"))
            atomic_save(self.server.config_path, payload)
            self.reply(200, {"saved": True, "path": str(self.server.config_path)})
        except (OSError, ValueError) as error:
            self.reply(422, {"error": str(error)})

    def log_message(self, format, *args):
        print(format % args, flush=True)

def make_server(port=8768, config_path=CONFIG_PATH, dps_source_path=DPS_SOURCE_PATH):
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.config_path = Path(config_path).resolve()
    server.dps_source_path = Path(dps_source_path).resolve()
    server.daemon_threads = True
    return server

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8768)
    args = parser.parse_args()
    with make_server(args.port) as server:
        print(f"MageBalance: http://127.0.0.1:{server.server_port}/", flush=True)
        print(f"Fixed JSON: {server.config_path}", flush=True)
        try: server.serve_forever()
        except KeyboardInterrupt: pass
