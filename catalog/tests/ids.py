"""ID 검사의 공통 로직(테스트가 아니다).

`notes/FEATURE_MAP.md`의 기능 표와 테스트 파일 주석의 ID가 서로 맞는지 읽는다.
`catalog/tests/test_2_ids.py` · `reservations/tests/test_3_ids.py`가 가져다 쓴다.
"""

import re
from pathlib import Path

APP = Path(__file__).resolve().parents[2]
MAP_FILE = APP / "notes" / "FEATURE_MAP.md"
APPS = ("catalog", "reservations")

F_FORMAT = re.compile(r"F-(CATALOG|PRICING|PICKUP|COMMON)-(\d{3})")
T_FORMAT = re.compile(r"T-(CATALOG|PRICING|PICKUP|COMMON)-(\d{3})-(FUNC|REG|INT|PERF)-(\d{3})")
DEF_TEST = re.compile(r"^\s*def (test_\w+)\(")
COMMENT_END_ID = re.compile(r"(T-[^\s·]+)\s*$")
LOCKED_FILES = "test_[2-9]_*.py"  # 문제 2 · 3 테스트: 주석 끝에 ID가 있어야 한다


def _cells(line):
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def mapping_rows():
    """기능 표(머리에 「기능 ID」가 있는 표)만 읽어 [(F ID, [(T ID, 테스트 이름)])]을 만든다. 테스트 칸이 빈 행은 건너뛴다."""
    rows, in_table = [], False
    for line in MAP_FILE.read_text(encoding="utf-8").splitlines():
        if not line.strip().startswith("|"):
            in_table = False
            continue
        cells = _cells(line)
        if cells[0] == "기능 ID":
            in_table = True
            continue
        if not in_table or set(line.replace("|", "").strip()) <= set("-: "):
            continue
        if len(cells) < 4 or not cells[3]:
            continue
        tests = []
        for entry in re.split(r"<br\s*/?>", cells[3]):
            entry = entry.strip()
            if not entry:
                continue
            tid, _, name = entry.partition("→")
            tests.append((tid.strip(), name.strip()))
        rows.append((cells[0], tests))
    return rows


def _test_files(app, pattern="test_*.py"):
    return sorted((APP / app / "tests").glob(pattern))


def test_comments(app):
    """문제 2 · 3 테스트 파일의 [(파일 이름, 줄, 테스트 이름, 주석 끝의 T- ID 또는 None)]."""
    found = []
    for file in _test_files(app, LOCKED_FILES):
        if file.stem.endswith("_ids"):
            continue
        lines = file.read_text(encoding="utf-8").splitlines()
        for number, line in enumerate(lines):
            match = DEF_TEST.match(line)
            if not match:
                continue
            above = lines[number - 1].strip() if number else ""
            tid = None
            if above.startswith("#"):
                end = COMMENT_END_ID.search(above)
                tid = end.group(1) if end else None
            found.append((file.name, number + 1, match.group(1), tid))
    return found


def all_test_names():
    """{테스트 이름: [파일 이름…]} — 두 앱의 모든 테스트 파일."""
    names = {}
    for app in APPS:
        for file in _test_files(app):
            for line in file.read_text(encoding="utf-8").splitlines():
                match = DEF_TEST.match(line)
                if match:
                    names.setdefault(match.group(1), []).append(f"{app}/tests/{file.name}")
    return names


def problems(app):
    """어긋난 곳의 문장 목록. 문장은 [형식] · [중복] · [대조]로 시작한다."""
    out = []
    rows = mapping_rows()
    comments = test_comments(app)

    # 형식
    for fid, tests in rows:
        f_match = F_FORMAT.fullmatch(fid)
        if not f_match:
            out.append(f"[형식] 매핑의 기능 ID '{fid}'가 F-(CATALOG|PRICING|PICKUP|COMMON)-NNN 꼴이 아니다")
        for tid, name in tests:
            t_match = T_FORMAT.fullmatch(tid)
            if not t_match:
                out.append(f"[형식] 매핑의 테스트 ID '{tid}'({fid})가 T-DOMAIN-NNN-(FUNC|REG|INT|PERF)-NNN 꼴이 아니다")
            elif f_match and t_match.group(1, 2) != f_match.group(1, 2):
                out.append(f"[형식] 매핑의 테스트 ID '{tid}'의 도메인 · 번호가 그 행의 기능 ID '{fid}'와 다르다")
    for file, line, name, tid in comments:
        if tid is not None and not T_FORMAT.fullmatch(tid):
            out.append(f"[형식] {app}/tests/{file}:{line} {name} 주석 끝의 '{tid}'가 T-DOMAIN-NNN-TYPE-NNN 꼴이 아니다")

    # 중복
    def duplicates(values):
        return sorted({value for value in values if values.count(value) > 1})

    for fid in duplicates([fid for fid, _ in rows]):
        out.append(f"[중복] 매핑의 기능 ID '{fid}'가 두 번 이상 나온다")
    for tid in duplicates([tid for _, tests in rows for tid, _ in tests]):
        out.append(f"[중복] 매핑의 테스트 ID '{tid}'가 두 번 이상 나온다")
    for tid in duplicates([tid for _, _, _, tid in comments if tid]):
        where = ", ".join(f"{file}:{line}" for file, line, _, other in comments if other == tid)
        out.append(f"[중복] {app} 테스트 주석의 ID '{tid}'가 두 번 이상 나온다 ({where})")

    # 대조
    existing = all_test_names()
    mapped = {tid: name for _, tests in rows for tid, name in tests}
    for fid, tests in rows:
        for tid, name in tests:
            if name not in existing:
                out.append(f"[대조] 매핑의 {tid} → {name}: 그 이름의 테스트가 어느 앱에도 없다")
    for file, line, name, tid in comments:
        where = f"{app}/tests/{file}:{line} {name}"
        if tid is None:
            out.append(f"[대조] {where}: 바로 위 주석 끝에 T- ID가 없다")
        elif tid not in mapped:
            out.append(f"[대조] {where}: 주석의 {tid}가 매핑에 없다")
        elif mapped[tid] != name:
            out.append(f"[대조] {where}: 주석의 {tid}는 매핑에서 '{mapped[tid]}'의 ID다")
    in_files = {(name, tid) for _, _, name, tid in comments}
    commented = {name for _, _, name, _ in comments}
    for tid, name in mapped.items():
        if name in commented and (name, tid) not in in_files:
            out.append(f"[대조] 매핑의 {tid} → {name}: 그 테스트의 주석 끝 ID가 {tid}가 아니다")
    return out
