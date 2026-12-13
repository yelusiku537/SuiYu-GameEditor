#!/usr/bin/env python3
"""P1-A01 阶段 01 静态审计（只读，不修改任何基线）。

本脚本复刻 scripts/phase01-check.ps1 中“可离线验证”的判定逻辑，并核对
PHASE01_VERIFICATION.md / COMPATIBILITY_MATRIX.md / README.md / CI workflow
之间的一致性。它不能替代实跑：Ren'Py 的 lint/test 必须由 Windows + 固定 SDK 执行。

用法（仓库根目录）：python3 review-artifacts/p1/P1-A01/audit_phase01.py
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
import urllib.request
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DOCS = ROOT / "docs/compatibility"
EVIDENCE = DOCS / "evidence"
FIXTURES = ROOT / "compatibility-tests/fixtures/renpy/phase01"
CHECK_SCRIPT = ROOT / "scripts/phase01-check.ps1"
WORKFLOW = ROOT / ".github/workflows/phase01.yml"

PIN_SHA = "596c31be88b351de64166276708278a70f24e833be7181e7c37b8c106a0f0fdb"
PIN_VERSION = "8.6.1.26111705"
PIN_COMMIT = "de379eb4f85a4930244786c715e581a1cb3fd374"
PIN_ZIP_URL = "https://www.renpy.org/dl/8.6.1/renpy-8.6.1-sdk.zip"

RESULTS: list[dict] = []


def record(cid: str, title: str, ok: bool, detail: str, level: str = "FAIL") -> None:
    """level='FAIL' 表示不一致即失败；'WARN' 只提示。"""
    status = "PASS" if ok else level
    RESULTS.append({"id": cid, "title": title, "status": status, "detail": detail})
    print(f"[{status}] {cid} {title}\n    {detail}")


def info(cid: str, title: str, detail: str) -> None:
    RESULTS.append({"id": cid, "title": title, "status": "INFO", "detail": detail})
    print(f"[INFO] {cid} {title}\n    {detail}")


def text_of(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_jsonl(path: Path) -> tuple[list[dict], list[str]]:
    """返回 (records, errors)。空行不算错误（脚本会过滤 Trim 后为空的记录）。"""
    records, errors = [], []
    raw = path.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        errors.append("文件带 UTF-8 BOM")
    if b"\r" in raw:
        errors.append("文件含 CR（非 LF 行尾）")
    if raw and not raw.endswith(b"\n"):
        errors.append("文件末尾缺少换行")
    for idx, line in enumerate(raw.decode("utf-8").lstrip("\ufeff").split("\n"), 1):
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError as exc:
            errors.append(f"第 {idx} 行不是合法 JSON: {exc}")
            continue
        if not isinstance(obj, dict):
            errors.append(f"第 {idx} 行不是 JSON 对象")
            continue
        records.append(obj)
    return records, errors


def parse_plan(script: str) -> dict[str, list[str]]:
    """从 phase01-check.ps1 的 $Plan 有序字典解析 fixture -> testcases。"""
    plan: dict[str, list[str]] = {}
    block = script.split("$Plan = [ordered]@{", 1)
    if len(block) != 2:
        raise RuntimeError("未在 phase01-check.ps1 中找到 $Plan = [ordered]@{")
    for line in block[1].split("\n"):
        line = line.strip()
        if line == "}":
            break
        m = re.match(r"'(p01-[0-9a-z-]+)'\s*=\s*@\((.*)\)", line)
        if not m:
            continue
        cases = [c.strip().strip("'") for c in m.group(2).split(",") if c.strip()]
        plan[m.group(1)] = cases
    return plan


def md_sections(md: str) -> dict[str, str]:
    """按 ## / ### 标题切分（标题文本去掉空格）。"""
    out: dict[str, str] = {}
    current = None
    buf: list[str] = []
    for line in md.split("\n"):
        m = re.match(r"^(#{2,3})\s+(.*)$", line)
        if m:
            if current is not None:
                out[current] = "\n".join(buf)
            current = m.group(2).strip()
            buf = []
        elif current is not None:
            buf.append(line)
    if current is not None:
        out[current] = "\n".join(buf)
    return out


def md_tables(md: str) -> list[dict]:
    """解析所有 Markdown 表格，返回 {header:[..], rows:[[..]]}。"""
    tables = []
    lines = md.split("\n")
    i = 0
    while i < len(lines):
        if lines[i].strip().startswith("|") and i + 1 < len(lines) and re.match(
            r"^\s*\|[ \-\|:]+\|\s*$", lines[i + 1]
        ):
            header = [c.strip() for c in lines[i].strip().strip("|").split("|")]
            rows = []
            i += 2
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                rows.append(cells)
                i += 1
            tables.append({"header": header, "rows": rows})
            continue
        i += 1
    return tables


def md_links(md: str) -> list[str]:
    return re.findall(r"\[[^\]]*\]\(([^)]+)\)", md)


def strip_ticks(s: str) -> str:
    return s.replace("`", "").strip()


def base_grade(s: str) -> str:
    s = strip_ticks(s)
    return s.split("（")[0].split("(")[0].strip()


def value_match(exp, act) -> bool:
    """镜像 PowerShell Test-ValueMatch：对象允许部分键，数组按位。"""
    if isinstance(exp, bool):
        return isinstance(act, bool) and exp == act
    if exp is None:
        return act is None
    if isinstance(exp, str):
        return isinstance(act, str) and exp == act
    if isinstance(exp, (int, float)):
        return isinstance(act, (int, float)) and not isinstance(act, bool) and exp == act
    if isinstance(exp, list):
        if not isinstance(act, list) or len(exp) != len(act):
            return False
        return all(value_match(e, a) for e, a in zip(exp, act))
    if isinstance(exp, dict):
        if not isinstance(act, dict):
            return False
        for k, v in exp.items():
            if k not in act or not value_match(v, act[k]):
                return False
        return True
    return exp == act


def subsequence_match(actual: list[dict], expected: list[dict]) -> tuple[bool, str]:
    """镜像 Test-Subsequence，返回 (是否命中, 说明)。"""
    i = 0
    for want in expected:
        matched = False
        while i < len(actual):
            have = actual[i]
            i += 1
            if "kind" in want and have.get("kind") != want["kind"]:
                continue
            ok = True
            for k, v in want.items():
                if k == "kind":
                    continue
                if k not in have or not value_match(v, have[k]):
                    ok = False
                    break
            if ok:
                matched = True
                break
        if not matched:
            return False, f"未命中预期记录: {json.dumps(want, ensure_ascii=False, sort_keys=True)}"
    return True, f"{len(expected)} 条预期记录全部按序命中"


def absolutish(value: str) -> bool:
    return bool(re.match(r"^[A-Za-z]:\\", value)) or value.startswith("/") or value.startswith("~")


# ---------------------------------------------------------------- 检查项

def check_inventory(plan: dict[str, list[str]]) -> dict[str, list[str]]:
    fixture_dirs = {p.name for p in FIXTURES.iterdir() if p.is_dir() and p.name != "harness"}
    record("I01", "fixture 目录集合与 $Plan 一致", fixture_dirs == set(plan),
           f"目录 {len(fixture_dirs)} 个 / Plan {len(plan)} 个；"
           f"缺失={sorted(set(plan) - fixture_dirs)} 多余={sorted(fixture_dirs - set(plan))}")

    missing = []
    for fx in plan:
        for rel in ("game/script.rpy", "game/zz_evidence.rpy"):
            if not (FIXTURES / fx / rel).is_file():
                missing.append(f"{fx}/{rel}")
    record("I02", "每个 fixture 具备 game/script.rpy 与 game/zz_evidence.rpy",
           not missing, "缺失: " + (", ".join(missing) if missing else "无"))

    ev_ids = {fx[len("p01-"):] for fx in plan}
    ev_dirs = {p.name for p in EVIDENCE.iterdir() if p.is_dir()}
    record("I03", "evidence 目录集合与 fixture 一一对应", ev_ids == ev_dirs,
           f"目录 {len(ev_dirs)} 个；缺失={sorted(ev_ids - ev_dirs)} 多余={sorted(ev_dirs - ev_ids)}")

    problems = []
    for eid in ev_ids:
        d = EVIDENCE / eid
        for f in ("actual.jsonl", "expected.jsonl", "run.log"):
            if not (d / f).is_file():
                problems.append(f"{eid}/{f} 缺失")
        extra = sorted({p.name for p in d.iterdir()} - {"actual.jsonl", "expected.jsonl", "run.log", "structural.json"})
        if extra:
            problems.append(f"{eid} 多余文件 {extra}")
    if not (EVIDENCE / "01-startup/structural.json").is_file():
        problems.append("01-startup/structural.json 缺失")
    record("I04", "每个 evidence 目录含 actual/expected/run.log（01-startup 另含 structural.json）",
           not problems, "；".join(problems) if problems else "14 组齐全")

    record("I05", "仓库内不存在 PNG 本体（截图只存元数据）", not list(ROOT.rglob("*.png")),
           f"*.png 命中 {len(list(ROOT.rglob('*.png')))} 个")
    return {fx: plan[fx] for fx in plan}


def check_harness(verification: str) -> None:
    harness = FIXTURES / "harness/zz_evidence.rpy"
    h = sha256_of(harness)
    copies = sorted(FIXTURES.glob("*/game/zz_evidence.rpy"))
    bad = [str(p.relative_to(ROOT)) for p in copies if sha256_of(p) != h]
    record("H01", "harness 与全部 fixture 副本逐字节一致", not bad, f"{len(copies)} 份副本；不一致={bad or '无'}")

    claim = re.findall(r"SHA-256\s+([0-9A-Fa-f]{64})", verification)
    ok = bool(claim) and all(c.lower() == h for c in claim)
    record("H02", "验收记录中的 harness SHA-256 与实测一致", ok,
           f"实测 {h}；文档 {claim}")


def check_jsonl(plan: dict[str, list[str]]) -> dict[str, dict]:
    loaded: dict[str, dict] = {}
    problems, unsorted_ph, subseq_fail = [], [], []
    for fx, cases in plan.items():
        eid = fx[len("p01-"):]
        actual, a_err = load_jsonl(EVIDENCE / eid / "actual.jsonl")
        expected, e_err = load_jsonl(EVIDENCE / eid / "expected.jsonl")
        for e in a_err:
            problems.append(f"{eid}/actual.jsonl: {e}")
        for e in e_err:
            problems.append(f"{eid}/expected.jsonl: {e}")
        for idx, rec in enumerate(actual + expected, 1):
            if list(rec.keys()) != sorted(rec.keys()):
                unsorted_ph.append(f"{eid}#{idx}")
        ok, msg = subsequence_match(actual, expected)
        if not ok:
            subseq_fail.append(f"{eid}: {msg}")
        loaded[eid] = {"actual": actual, "expected": expected, "cases": cases}

    record("S01", "全部 JSONL 为合法 UTF-8/LF/JSON 对象", not problems,
           "；".join(problems) if problems else "28 个文件全部可解析")
    record("S02", "JSONL 键顺序符合 README §3「键排序」", not unsorted_ph,
           "乱序记录: " + (", ".join(unsorted_ph[:8]) if unsorted_ph else "无"))
    record("S03", "expected.jsonl 是 actual.jsonl 的有序子序列（复刻检查脚本第⑥步）",
           not subseq_fail, "；".join(subseq_fail) if subseq_fail else "14/14 命中")
    return loaded


def check_run_logs(plan: dict[str, list[str]], loaded: dict[str, dict]) -> None:
    probs, shot_names_all = [], set()
    for fx, cases in plan.items():
        eid = fx[len("p01-"):]
        log = text_of(EVIDENCE / eid / "run.log")
        kv = {}
        for line in log.split("\n"):
            if ":" in line and not line.startswith(" "):
                k, v = line.split(":", 1)
                kv[k.strip()] = v.strip()
        actual = loaded[eid]["actual"]
        kinds = Counter(r.get("kind") for r in actual)
        shots = [r["name"] for r in actual if r.get("kind") == "screenshot"]
        shot_names_all.update(shots)

        if kv.get("fixture") != fx:
            probs.append(f"{eid}: fixture={kv.get('fixture')}")
        if kv.get("lint_exit") != "0":
            probs.append(f"{eid}: lint_exit={kv.get('lint_exit')}")
        if kv.get("engine_version") != PIN_VERSION:
            probs.append(f"{eid}: engine_version={kv.get('engine_version')}")
        if kv.get("reference_commit") != PIN_COMMIT:
            probs.append(f"{eid}: reference_commit={kv.get('reference_commit')}")
        if PIN_SHA not in kv.get("sdk", ""):
            probs.append(f"{eid}: sdk 行未含固定 SHA")
        if [c.strip() for c in kv.get("testcases", "").split(",")] != cases:
            probs.append(f"{eid}: testcases={kv.get('testcases')} != {cases}")
        if kv.get("total_records") != str(len(actual)):
            probs.append(f"{eid}: total_records={kv.get('total_records')} != {len(actual)}")
        try:
            logged_kinds = json.loads(kv.get("record_kinds", "{}"))
        except json.JSONDecodeError:
            logged_kinds = None
        if logged_kinds != dict(kinds):
            probs.append(f"{eid}: record_kinds 不符（log={logged_kinds} 实测={dict(kinds)}）")
        logged_shots = [s.strip() for s in kv.get("screenshots", "").split(",") if s.strip()]
        if logged_shots != shots:
            probs.append(f"{eid}: screenshots={logged_shots} != {shots}")

    record("L01", "run.log 的 fixture/testcases/记录数/种类/截图与 actual.jsonl 一致",
           not probs, "；".join(probs) if probs else "14/14 一致")

    bad = []
    for eid, data in loaded.items():
        for rec in data["actual"]:
            if rec.get("kind") != "screenshot":
                continue
            for key, typ in (("name", str), ("present", bool), ("bytes", int), ("sha256", str)):
                if key not in rec or not isinstance(rec[key], typ):
                    bad.append(f"{eid}: screenshot 缺/错 {key}")
            if rec.get("present") is not True:
                bad.append(f"{eid}: present={rec.get('present')}")
            if isinstance(rec.get("bytes"), int) and rec["bytes"] <= 0:
                bad.append(f"{eid}: bytes={rec['bytes']}")
            if not re.fullmatch(r"[0-9a-f]{64}", str(rec.get("sha256", ""))):
                bad.append(f"{eid}: sha256 形状非法")
    record("L02", "截图记录含 name/present/bytes/sha256（矩阵 §2 承诺）", not bad,
           "；".join(sorted(set(bad))[:6]) if bad else f"共 {len(shot_names_all)} 条截图记录")


def check_evidence_paths(loaded: dict[str, dict]) -> None:
    bad = []
    for eid, data in loaded.items():
        for rec in data["actual"]:
            f = rec.get("file")
            if isinstance(f, str):
                if not f.startswith("game/") or f.endswith("zz_evidence.rpy"):
                    bad.append(f"{eid}: file={f}")
            for k, v in rec.items():
                if isinstance(v, str) and absolutish(v):
                    bad.append(f"{eid}: 绝对路径 {k}={v}")
    record("P01", "轨迹中 file 仅限 game/ 且不含 zz_evidence.rpy，字段无绝对路径", not bad,
           "；".join(sorted(set(bad))[:6]) if bad else "全部为仓库相对路径")


def check_verification(verification: str, plan: dict[str, list[str]], loaded: dict[str, dict]) -> None:
    tables = md_tables(verification)
    fx_table = next((t for t in tables if t["header"][:1] == ["fixture"]), None)
    ev_table = next((t for t in tables if t["header"][:2] == ["行为", "证据目录"]), None)

    if fx_table is None:
        record("V01", "验收记录含逐 fixture 结果表", False, "未找到表头为 fixture 的表格")
    else:
        probs = []
        rows = {strip_ticks(r[0]): r for r in fx_table["rows"]}
        if set(rows) != set(plan):
            probs.append(f"行集合不符：缺失={sorted(set(plan) - set(rows))} 多余={sorted(set(rows) - set(plan))}")
        for fx, cases in plan.items():
            row = rows.get(fx)
            if row is None or len(row) < 5:
                continue
            eid = fx[len("p01-"):]
            n = str(len(loaded[eid]["actual"]))
            if [c.strip() for c in strip_ticks(row[1]).split(",")] != cases:
                probs.append(f"{fx}: testcases 列 {row[1]}")
            if strip_ticks(row[2]) != n:
                probs.append(f"{fx}: 记录数 {row[2]} != actual {n}")
            if strip_ticks(row[3]) != "0" or strip_ticks(row[4]) != "OK":
                probs.append(f"{fx}: lint/结果列 {row[3]}/{row[4]}")
        record("V01", "验收记录 §3 逐 fixture 表与证据一致（名称/用例/记录数/lint/结果）",
               not probs, "；".join(probs) if probs else "14/14 行一致")

    if ev_table is None:
        record("V02", "验收记录含证据路径表", False, "未找到「行为|证据目录」表")
    else:
        probs = []
        for r in ev_table["rows"]:
            m = re.search(r"\]\(([^)]+)\)", r[1])
            if not m or not (DOCS / m.group(1).rstrip("/")).is_dir():
                probs.append(r[1])
        record("V02", "验收记录 §4 证据路径表 14 行且链接可解析",
               len(ev_table["rows"]) == 14 and not probs,
               f"行数 {len(ev_table['rows'])}；无效链接 {probs or '无'}")

    shots_block = verification.split("## 5.", 1)[-1].split("## 6.", 1)[0]
    tail = shots_block.split("自动截图生成于", 1)
    claimed = set(re.findall(r"`([a-z0-9_]+)`", tail[-1].split("\n", 1)[0])) if len(tail) == 2 else set()
    claimed -= {"name", "present", "bytes", "sha256"}
    actual_shots = {r["name"] for d in loaded.values() for r in d["actual"] if r.get("kind") == "screenshot"}
    record("V03", "验收记录 §5.1 声明的 5 个截图名与证据一致", claimed == actual_shots and len(actual_shots) == 5,
           f"文档 {sorted(claimed)}；证据 {sorted(actual_shots)}")


def expand_range(text: str) -> set[str]:
    """把 'B01–B09、B12、B13' 展开为集合。"""
    out: set[str] = set()
    for token in re.split(r"[、，,\s]+", text.strip()):
        token = token.strip()
        m = re.fullmatch(r"(B\d{2})[–\-~](B\d{2})", token)
        if m:
            lo, hi = int(m.group(1)[1:]), int(m.group(2)[1:])
            out.update(f"B{i:02d}" for i in range(lo, hi + 1))
        elif re.fullmatch(r"B\d{2}", token):
            out.add(token)
    return out


def check_matrix(matrix: str, verification: str, plan: dict[str, list[str]]) -> dict[str, dict]:
    tables = md_tables(matrix)
    table = next((t for t in tables if t["header"][:2] == ["编号", "行为"]), None)
    if table is None:
        record("M01", "矩阵表 B01–B14", False, "未找到「编号|行为|…」表")
        return {}

    rows = {r[0]: r for r in table["rows"]}
    probs, bad_grade = [], []
    records = {}
    for bid in [f"B{i:02d}" for i in range(1, 15)]:
        row = rows.get(bid)
        if row is None:
            probs.append(f"{bid} 缺行")
            continue
        if len(row) < 7 or any(not c.strip() for c in row):
            probs.append(f"{bid} 存在空列")
            continue
        data = {"行为": row[1], "等级": strip_ticks(row[2]), "证据": row[3],
                "fixture": strip_ticks(row[4]), "阶段": row[5], "详情": row[6]}
        records[bid] = data
        grade = base_grade(row[2])
        if grade not in ("必须兼容", "允许不同", "暂不支持"):
            bad_grade.append(f"{bid}={row[2]}")
        link = re.search(r"\]\(([^)]+)\)", row[3])
        if not link or not (DOCS / link.group(1).rstrip("/")).is_dir():
            probs.append(f"{bid} 证据链接无效")
        fx = strip_ticks(row[4])
        if fx not in plan:
            probs.append(f"{bid} fixture {fx} 不存在")
        elif link and f"/{fx[len('p01-'):]}/" not in link.group(1):
            probs.append(f"{bid} 证据目录与 fixture 不匹配")
        dlink = re.search(r"\]\(([^)]+)\)", row[6])
        if not dlink or not (DOCS / dlink.group(1)).is_file():
            probs.append(f"{bid} 详情文档链接无效")

    record("M01", "矩阵 14 行齐全、7 列非空、链接可解析、fixture 存在", not probs,
           "；".join(probs) if probs else "14/14 行完整")
    record("M02", "矩阵等级取值落在 README §8 词表", not bad_grade, "；".join(bad_grade) or "全部合法")

    stats_line = next((l for l in matrix.split("\n") if l.startswith("统计：")), "")
    claimed = re.findall(r"(必须兼容|允许不同|暂不支持)\s*(\d+)\s*条（([^）]*)）", stats_line)
    got = Counter(base_grade(d["等级"]) for d in records.values())
    calc_ids = {g: {b for b, d in records.items() if base_grade(d["等级"]) == g} for g in got}
    probs = []
    for g, n, ids in claimed:
        if int(n) != got.get(g, 0):
            probs.append(f"{g}: 文档 {n} 条，实际 {got.get(g, 0)} 条")
        if expand_range(ids) != calc_ids.get(g, set()):
            probs.append(f"{g}: 文档编号 {ids} 与实际 {sorted(calc_ids.get(g, []))} 不符")
    total_claim = re.search(r"共\s*(\d+)\s*条", stats_line)
    record("M03", "矩阵统计行（条数与编号区间）与表格一致", not probs and len(records) == 14,
           "；".join(probs) or f"必须兼容 {got.get('必须兼容',0)} / 允许不同 {got.get('允许不同',0)} / "
           f"暂不支持 {got.get('暂不支持',0)}，共 {len(records)} 条；统计行声明共 {total_claim.group(1) if total_claim else '?'} 条")

    # §4 人工观察声明
    sec4 = md_sections(matrix).get("4. 人工观察状态", "")
    doc_issues, missing_sec = [], []
    docs_needed = {re.search(r"\]\(([^)]+)\)", d["详情"]).group(1) for d in records.values()}
    for name in sorted(docs_needed):
        body = text_of(DOCS / name)
        secs = md_sections(body)
        auto = secs.get("自动轨迹 vs 人工观察", "")
        if not auto:
            missing_sec.append(name)
        elif not re.search(r"(未进行|未经|未做|无|没有)[^\n]{0,12}人工|人工[^\n]{0,12}(无|未|没有)", auto):
            doc_issues.append(name)
    record("M04", "矩阵 §4 声明（14 条均未人工确认）在每份行为文档中可核对",
           not missing_sec and not doc_issues,
           f"缺「自动轨迹 vs 人工观察」小节: {missing_sec or '无'}；未写明未人工确认: {doc_issues or '无'}")
    return records


def check_behavior_docs(records: dict[str, dict]) -> None:
    required = ["环境", "上游代码路径与符号", "fixture", "输入序列",
                "预期 vs 实际观察", "限制", "目标兼容等级"]
    missing, grade_mismatch = [], []
    docs = sorted({re.search(r"\]\(([^)]+)\)", d["详情"]).group(1) for d in records.values()})
    for name in docs:
        secs = md_sections(text_of(DOCS / name))
        lack = [h for h in required if h not in secs]
        if lack:
            missing.append(f"{name}: 缺 {lack}")
        body = secs.get("目标兼容等级", "")
        for bid, d in records.items():
            if re.search(r"\]\(([^)]+)\)", d["详情"]).group(1) == name:
                if base_grade(d["等级"]) not in body:
                    grade_mismatch.append(f"{name}({bid}): 文档未写「{base_grade(d['等级'])}」")
    record("D01", "每份行为文档含 README §2 规定的 7 个小节", not missing,
           "；".join(missing) if missing else f"{len(docs)} 份文档齐全")
    record("D02", "行为文档「目标兼容等级」与矩阵等级一致", not grade_mismatch,
           "；".join(grade_mismatch) if grade_mismatch else "全部一致")

    extra = sorted(p.name for p in DOCS.glob("*.md")
                   if p.name not in docs
                   and p.name not in {"README.md", "COMPATIBILITY_MATRIX.md",
                                      "PHASE01_IMPLEMENTATION_PLAN_TREE.md", "PHASE01_VERIFICATION.md"})
    record("D03", "docs/compatibility 下无未登记的行为文档", not extra, f"未登记: {extra or '无'}")


def check_links_and_workflow() -> None:
    bad = []
    for md in DOCS.glob("*.md"):
        for target in md_links(text_of(md)):
            if target.startswith(("http://", "https://", "mailto:", "minis://", "#")):
                continue
            path = target.split("#", 1)[0]
            if not path:
                continue
            if not (md.parent / path).exists():
                bad.append(f"{md.name} -> {target}")
    record("D04", "docs/compatibility 内相对链接全部可解析", not bad,
           "；".join(bad) if bad else "全部可解析")

    yml = text_of(WORKFLOW)
    probs = []
    try:
        import yaml  # noqa: PLC0415
        data = yaml.safe_load(yml)
        jobs = data.get("jobs", {})
        if "windows-phase01" not in jobs:
            probs.append("缺少 windows-phase01 job")
    except ImportError:
        probs.append("PyYAML 不可用，仅作文本检查")
    if PIN_SHA not in yml:
        probs.append("workflow 未固定 SDK SHA-256")
    if "renpy-8.6.1-sdk.zip" not in yml:
        probs.append("workflow 未下载 renpy-8.6.1-sdk.zip")
    if "scripts/phase01-check.ps1" not in yml:
        probs.append("workflow 未调用 phase01-check.ps1")
    if "windows-2025" not in yml:
        probs.append("runner 非 windows-2025")
    record("W01", "phase01 CI workflow 引脚与调用关系完整", not probs,
           f"{'；'.join(probs) if probs else 'SHA/下载/脚本/runner 均匹配'}")

    pins = []
    for path in list(DOCS.glob("*.md")) + [ROOT / "P1-MULTI-AGENT-TASK-PLAN.md",
                                          ROOT / "README.md", CHECK_SCRIPT, WORKFLOW]:
        body = text_of(path)
        for m in re.finditer(r"(?i)(sha-?256)[^0-9a-f]{0,40}([0-9a-f]{64})", body):
            ctx = body[max(0, m.start() - 120):m.start()]
            if "SDK" not in ctx and "SDK" not in body[m.start():m.end() + 20]:
                continue  # 截图指纹等非 SDK 引脚
            pins.append((str(path.relative_to(ROOT)), m.group(2).lower()))
    odd = [(f, v) for f, v in pins if v != PIN_SHA and v != sha256_of(FIXTURES / "harness/zz_evidence.rpy")]
    record("C01", "所有 SDK SHA-256 引脚与固定值一致", not odd,
           f"共 {len(pins)} 处；异常 {odd or '无'}")


def check_project_docs(verification: str) -> None:
    status = text_of(ROOT / "docs/PROJECT_STATUS.md")
    rows = [l for l in status.split("\n") if l.startswith("| 01 ") or l.startswith("| **01")]
    phase01_line = rows[0] if rows else ""
    drift = "未开始" in phase01_line
    record("D05", "PROJECT_STATUS 的阶段 01 状态与仓库现状一致",
           not drift,
           f"PROJECT_STATUS 写「{phase01_line.split('|')[3].strip() if phase01_line.count('|') >= 4 else '未找到'}」，"
           f"但 P1 任务书第 1 节称阶段 01 主要工程实现已提交、仅缺验收（属 P1-M01 职权，本任务只记录）",
           level="WARN")

    taskbook = text_of(ROOT / "P1-MULTI-AGENT-TASK-PLAN.md")
    claims = re.findall(r"(\d+)\s*个 Ren'Py fixture、(\d+)\s*组 evidence", taskbook)
    fixtures = len(list(FIXTURES.glob("p01-*")))
    evs = len(list(EVIDENCE.glob("0*")))
    record("D06", "任务书声明的 fixture/evidence 数量与仓库一致",
           claims and all(c == (str(fixtures), str(evs)) for c in claims),
           f"任务书 {claims}；实际 fixture {fixtures} / evidence {evs}")

    sec8 = md_sections(text_of(DOCS / "README.md")).get("8. 兼容等级判定")
    record("D07", "README §8 等级定义存在且含三档", bool(sec8) and all(
        g in sec8 for g in ("必须兼容", "允许不同", "暂不支持")), "§8 三档等级齐全" if sec8 else "未找到 §8")



def check_fixture_sources(plan: dict[str, list[str]], loaded: dict[str, dict]) -> None:
    missing_cases, extra_cases, no_start, no_suite, shot_mismatch = [], [], [], [], []
    for fx, cases in plan.items():
        eid = fx[len("p01-"):]
        body = text_of(FIXTURES / fx / "game/script.rpy")
        defined = re.findall(r"^testcase\s+([A-Za-z0-9_]+):", body, re.M)
        for c in cases:
            if c not in defined:
                missing_cases.append(f"{fx}:{c}")
        if set(defined) - set(cases):
            extra_cases.append(f"{fx}: {sorted(set(defined) - set(cases))}")
        if not re.search(r"^label start:", body, re.M):
            no_start.append(fx)
        if not re.search(r"^testsuite\s", body, re.M):
            no_suite.append(fx)
        shots_decl = re.findall(r'screenshot\s+"([a-z0-9_]+)"', body)
        shots_ev = [r["name"] for r in loaded[eid]["actual"] if r.get("kind") == "screenshot"]
        if shots_decl != shots_ev:
            shot_mismatch.append(f"{fx}: 脚本 {shots_decl} vs 证据 {shots_ev}")

    record("T01", "每个 $Plan testcase 都在 fixture 的 script.rpy 中定义", not missing_cases,
           "缺失: " + (", ".join(missing_cases) if missing_cases else "无（19 个用例全部定义）"))
    record("T02", "fixture 无未纳入 $Plan 的游离 testcase", not extra_cases,
           "；".join(extra_cases) if extra_cases else "无",
           level="WARN")
    record("T03", "每个 fixture 含 label start 与 testsuite 块", not no_start and not no_suite,
           f"缺 label start: {no_start or '无'}；缺 testsuite: {no_suite or '无'}")
    record("T04", "fixture 中声明的截图名与 actual.jsonl 一致", not shot_mismatch,
           "；".join(shot_mismatch) if shot_mismatch else "5 处截图全部对应")

    bad = []
    for eid, data in loaded.items():
        act_kinds = {r.get("kind") for r in data["actual"]}
        for rec in data["expected"]:
            if rec.get("kind") not in act_kinds:
                bad.append(f"{eid}: expected 出现 actual 没有的 kind={rec.get('kind')}")
    record("T05", "expected.jsonl 的记录种类都能在 actual.jsonl 中找到", not bad,
           "；".join(bad) if bad else "14/14 一致")


def check_doc_fields(records: dict[str, dict]) -> None:
    no_retest, misplaced, no_code, no_fixture = [], [], [], []
    for bid, d in records.items():
        name = re.search(r"\]\(([^)]+)\)", d["详情"]).group(1)
        secs = md_sections(text_of(DOCS / name))
        limit = secs.get("限制", "") + "\n" + secs.get("复测条件", "")
        if "复测" not in limit:
            if "复测" in text_of(DOCS / name):
                misplaced.append(f"{bid}:{name}")
            else:
                no_retest.append(f"{bid}:{name}")
        if not re.search(r"[\w/]+\.py", secs.get("上游代码路径与符号", "")):
            no_code.append(f"{bid}:{name}")
        if d["fixture"] not in secs.get("fixture", ""):
            no_fixture.append(f"{bid}:{name}")
    record("T06", "文档缺失复测条件（README §9）", not no_retest,
           "；".join(no_retest) if no_retest else "无文档完全不写复测条件")
    record("T06b", "复测条件写在「限制/复测条件」小节（README §9 位置要求）", not misplaced,
           ("写在 自动轨迹 vs 人工观察 小节而非 限制/复测条件: " + "；".join(misplaced)) if misplaced
           else "全部写在规定位置", level="WARN")
    record("T07", "每份文档「上游代码路径与符号」指到具体 .py 文件", not no_code,
           "；".join(no_code) if no_code else "13 份文档齐全")
    record("T08", "每份文档「fixture」小节点名对应 fixture 目录", not no_fixture,
           "；".join(no_fixture) if no_fixture else "13 份文档齐全")

    weak = [f"{bid}:{'阶段' in d['阶段']}" for bid, d in records.items()
            if "阶段 1" not in d["阶段"] or len(re.findall(r"阶段", d["阶段"])) < 2]
    record("T09", "矩阵「负责阶段」均含阶段 1 与至少一个下游阶段", not weak,
           "；".join(weak) if weak else "14/14 行齐全")

    vtables = md_tables(text_of(DOCS / "PHASE01_VERIFICATION.md"))
    down = next((t for t in vtables if t["header"][:1] == ["下游阶段"]), None)
    record("T10", "验收记录 §7 下游决策表存在且每行有依据",
           down is not None and len(down["rows"]) >= 6 and all(len(r) >= 3 and all(c.strip() for c in r) for r in down["rows"]),
           f"行数 {len(down['rows']) if down else 0}")



def check_screenshot_claims(loaded: dict[str, dict]) -> None:
    shots = [r for d in loaded.values() for r in d["actual"] if r.get("kind") == "screenshot"]
    bytes_set = {r["bytes"] for r in shots}
    sha_set = {r["sha256"] for r in shots}
    bad_bytes, bad_sha, checked = [], [], 0
    for md in sorted(DOCS.glob("*.md")):
        body = text_of(md)
        for n in re.findall(r"bytes[:：]\s*`?([0-9]+)", body):
            checked += 1
            if int(n) not in bytes_set:
                bad_bytes.append(f"{md.name}: bytes {n} 不在证据 {sorted(bytes_set)}")
        for prefix, suffix in re.findall(r"([0-9a-f]{4,})(?:…|\.\.\.)([0-9a-f]{3,})", body):
            if PIN_SHA.startswith(prefix) or PIN_COMMIT.startswith(prefix):
                continue
            checked += 1
            if not any(h.startswith(prefix) and h.endswith(suffix) for h in sha_set):
                bad_sha.append(f"{md.name}: {prefix}…{suffix} 不匹配任何截图 sha256")
    record("T11", "文档中引用的截图 bytes/sha256 与证据一致", not bad_bytes and not bad_sha,
           "；".join(bad_bytes + bad_sha) if (bad_bytes or bad_sha)
           else f"核对 {checked} 处数值声明，全部与证据一致")


def check_structural_map() -> None:
    data = json.loads(text_of(EVIDENCE / "01-startup/structural.json"))
    src = text_of(FIXTURES / "p01-01-startup/game/script.rpy").split("\n")
    expect_token = {"label": "label", "define": "define", "screen": "screen", "transform": "transform"}
    probs = []
    if data.get("compile", {}).get("exit") != 0:
        probs.append("compile.exit != 0")
    if "script.rpyc" not in data.get("compile", {}).get("rpyc", []):
        probs.append("compile.rpyc 缺 script.rpyc")
    for kind, entries in (data.get("source_map") or {}).items():
        for name, loc in entries.items():
            if not (isinstance(loc, list) and len(loc) == 2):
                probs.append(f"{kind}/{name} 形状非法")
                continue
            file, line = loc
            if file != "game/script.rpy":
                probs.append(f"{kind}/{name} file={file}")
                continue
            if not (1 <= line <= len(src)):
                probs.append(f"{kind}/{name} line={line} 越界")
                continue
            content = src[line - 1]
            if not content.strip().startswith(expect_token.get(kind, kind)):
                probs.append(f"{kind}/{name} 第 {line} 行不是 {kind} 语句: {content.strip()[:40]}")
            elif f" {name}" not in content:
                probs.append(f"{kind}/{name} 第 {line} 行未出现符号名: {content.strip()[:40]}")
    record("X02", "structural.json 源映射与 fixture 源码逐行对得上", not probs,
           "；".join(probs) if probs else "label/define/screen 条目全部命中真实行")
    info("X03", "structural.json 版本字段",
         f"engine_sdk={data.get('engine_sdk')!r}，engine_version_reported={data.get('engine_version_reported')!r}"
         "（报告值为 null：`run --json-dump` 未回填版本，版本一致性由 run.log/验收记录承担）")


def check_structural_and_env(loaded: dict[str, dict]) -> None:
    path = EVIDENCE / "01-startup/structural.json"
    try:
        data = json.loads(text_of(path))
        keys = sorted(data.keys()) if isinstance(data, dict) else []
        record("X01", "01-startup/structural.json 可解析且非空", bool(keys), f"顶层键: {keys}")
    except json.JSONDecodeError as exc:
        record("X01", "01-startup/structural.json 可解析", False, str(exc))

    import platform
    have_pwsh = any((Path("/usr/bin") / n).exists() for n in ("pwsh", "powershell"))
    have_renpy = bool(list(ROOT.glob("**/renpy.exe")))
    info("ENV1", "本审计执行环境（与固定验收环境不同）",
         f"{platform.platform()}；machine={platform.machine()}；"
         f"pwsh={have_pwsh}；renpy.exe={have_renpy}；"
         "结论：phase01-check.ps1 的实跑（lint/test）在本环境不可执行，本报告不给出实跑通过结论")

    try:
        req = urllib.request.Request(PIN_ZIP_URL, method="HEAD",
                                     headers={"User-Agent": "suiyu-audit/1.0"})
        with urllib.request.urlopen(req, timeout=20) as resp:
            size = resp.headers.get("Content-Length")
            info("ENV2", "固定 SDK 归档可达性探测",
                 f"HEAD {PIN_ZIP_URL} -> HTTP {resp.status}, Content-Length {size} 字节"
                 "（未下载、未校验 SHA；校验需在 Windows/CI 侧执行）")
    except Exception as exc:  # noqa: BLE001
        record("ENV2", "固定 SDK 归档可达性探测", False, f"探测失败: {exc}", level="WARN")


def main() -> int:
    missing = [str(p.relative_to(ROOT)) for p in (CHECK_SCRIPT, WORKFLOW, DOCS, EVIDENCE, FIXTURES) if not p.exists()]
    if missing:
        print(f"仓库结构不完整，缺少: {missing}")
        return 2

    plan = parse_plan(text_of(CHECK_SCRIPT))
    check_inventory(plan)
    verification = text_of(DOCS / "PHASE01_VERIFICATION.md")
    matrix = text_of(DOCS / "COMPATIBILITY_MATRIX.md")
    check_harness(verification)
    loaded = check_jsonl(plan)
    check_run_logs(plan, loaded)
    check_evidence_paths(loaded)
    check_verification(verification, plan, loaded)
    records = check_matrix(matrix, verification, plan)
    check_behavior_docs(records)
    check_fixture_sources(plan, loaded)
    check_doc_fields(records)
    check_links_and_workflow()
    check_project_docs(verification)
    check_screenshot_claims(loaded)
    check_structural_map()
    check_structural_and_env(loaded)

    counts = Counter(r["status"] for r in RESULTS)
    fails = [r for r in RESULTS if r["status"] == "FAIL"]
    warns = [r for r in RESULTS if r["status"] == "WARN"]
    print("\n" + "=" * 72)
    print(f"合计 {len(RESULTS)} 项：PASS {counts.get('PASS', 0)} / FAIL {len(fails)} / "
          f"WARN {len(warns)} / INFO {counts.get('INFO', 0)}")
    for r in fails:
        print(f"  FAIL {r['id']} {r['title']}: {r['detail'][:200]}")
    for r in warns:
        print(f"  WARN {r['id']} {r['title']}: {r['detail'][:200]}")

    out = Path(__file__).with_name("audit-results.json")
    out.write_text(json.dumps({"repo": "SuiYu-GameEditor", "plan": plan,
                               "summary": dict(counts), "checks": RESULTS},
                              ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"结果已写入 {out.relative_to(ROOT)}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
