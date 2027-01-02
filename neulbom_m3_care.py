# -*- coding: utf-8 -*-
"""
늘봄 · 모듈 3 · 재가요양센터 제공일별 통합 관리 (neulbom_m3_care.py, 포트 8893)
================================================================================
- 개인 전용 로컬 호스트(127.0.0.1:8893) 단독 실행 · 수급자/직원 데이터 외부 전송 금지
- 2026년 고시 기준 등급별 월 한도액 · 방문요양(30~240분)/방문목욕 수가 · 본인부담(15%/9%/6%/0%)
  * 중증(1·2등급) 가산(방문요양 시간당 2,000원·일 최대 6,000원 / 방문목욕 1인 3,000원·2인 6,000원)
  * 시행일과 서명을 확인한 수가표만 사용
- 고시 제2025-209호 2026년 개편 평가지표 4개 영역 26개 지표 · 부분점수 폐지(0점위험 필터) · 면담 표본 인원 계산
- 2026년 예시 일정 · 2027년 기준 미검증 · 반기(5종)·분기(2종)·연간/격년 의무일정 알림 & 완료체크 · 5단계 법정서식 날짜 & 0점 연동 사슬 검사
- 로컬 수급자/직원 관리 · 요양보호사 처우개선(선임수당·장기근속장려금·취약지역) & 보수교육 격년제 · 5년 보존 · 종결 1년 폐기 · 10년 감사 이력 · 긴급 대직 매칭 · 자연어 창
================================================================================
"""

import argparse
import json
import os
import re
import threading
import time
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit, parse_qs

import neulbom_core as core
import neulbom_rates as rates

M3_VERSION = "40.5"
DEFAULT_PORT = core.PORTS["m3"]
DB_PATH = core.BASE_DIR / "neulbom_m3_care.sqlite3"
LOCK = threading.Lock()
SERVER_REF = {"server": None}

# 2026년 재가급여 월 한도액 (복지용구 연 160만원 별도)
MONTHLY_LIMITS_2026 = {
    "1등급": 2_512_900,
    "2등급": 2_331_200,
    "3등급": 1_528_200,
    "4등급": 1_409_700,
    "5등급": 1_208_900,
    "인지지원등급": 676_320,
}

# 2026년 방문요양 수가 (2026.01.01.~)
VISIT_CARE_FEE_2026 = {
    30: 17_450,
    60: 25_320,
    90: 34_120,
    120: 43_430,
    150: 50_640,
    180: 57_020,
    210: 63_530,
    240: 70_080,
}

VISIT_BATH_FEE_2026 = {
    "방문목욕(차량내)": 86_480,
    "방문목욕(가정내)": 77_940,
    "방문목욕(차량미이용)": 48_690,
}

COPAY_RATES = {
    "일반(15%)": 0.15,
    "감경40%(9%)": 0.09,
    "감경60%(6%)": 0.06,
    "기초수급(0%)": 0.0,
}

RETENTION_5_FORMS = [
    "장기요양급여제공계획서",
    "욕구사정기록지",
    "표준장기요양이용계획서(계약서)",
    "장기요양급여제공기록지",
    "본인부담금수납대장",
]

# 고시 제2025-209호 · 2026 방문요양 4개 영역 26개 평가지표 (총 100점)
EVAL_INDICATORS_26 = [
    {"no": 1, "area": "기관운영", "title": "운영규정 및 윤리경영", "pts": 4, "zero_risk": False},
    {"no": 2, "area": "기관운영", "title": "인력배치 및 자격기준 준수", "pts": 5, "zero_risk": True},
    {"no": 3, "area": "기관운영", "title": "직원 교육(노인인권·감염·응급)", "pts": 4, "zero_risk": True},
    {"no": 4, "area": "기관운영", "title": "직원 복지·포상 제공(분기 1회)", "pts": 3, "zero_risk": False},
    {"no": 5, "area": "기관운영", "title": "고충처리 및 고충상담 관리", "pts": 3, "zero_risk": False},
    {"no": 6, "area": "기관운영", "title": "개인정보 보호 및 5년 서류 보존", "pts": 4, "zero_risk": True},
    {"no": 7, "area": "기관운영", "title": "감염병 예방 및 위생·안전관리", "pts": 4, "zero_risk": False},
    {"no": 8, "area": "기관운영", "title": "요양보호사 정기 상담(분기 1회)", "pts": 4, "zero_risk": True},
    {"no": 9, "area": "수급자 존중", "title": "수급자 알권리·계약 및 설명의무", "pts": 4, "zero_risk": True},
    {"no": 10, "area": "수급자 존중", "title": "노인학대 예방 및 인권보장(반기 1회)", "pts": 4, "zero_risk": True},
    {"no": 11, "area": "수급자 존중", "title": "수급자 사생활 및 비밀보장", "pts": 3, "zero_risk": False},
    {"no": 12, "area": "수급자 존중", "title": "수급자·보호자 의사존중 및 참여", "pts": 4, "zero_risk": False},
    {"no": 13, "area": "수급자 존중", "title": "본인부담금 수납·영수증 투명관리", "pts": 3, "zero_risk": True},
    {"no": 14, "area": "서비스 제공", "title": "욕구사정(서술형 총평·기피식품)", "pts": 5, "zero_risk": True},
    {"no": 15, "area": "서비스 제공", "title": "위험도평가(낙상·욕창·인지 반기 1회)", "pts": 5, "zero_risk": True},
    {"no": 16, "area": "서비스 제공", "title": "급여제공계획 수립·서명·시작일 통보", "pts": 5, "zero_risk": True},
    {"no": 17, "area": "서비스 제공", "title": "변경 계획 서명·통보 연동 준수", "pts": 4, "zero_risk": True},
    {"no": 18, "area": "서비스 제공", "title": "방문요양 급여제공 및 기록지 작성", "pts": 5, "zero_risk": True},
    {"no": 19, "area": "서비스 제공", "title": "인지활동·기능회복 프로그램(직원교육)", "pts": 4, "zero_risk": False},
    {"no": 20, "area": "서비스 제공", "title": "사례관리 회의(반기 1회·3인 이상)", "pts": 4, "zero_risk": True},
    {"no": 21, "area": "서비스 제공", "title": "응급상황 대응 및 연계 체계", "pts": 3, "zero_risk": False},
    {"no": 22, "area": "서비스 결과", "title": "급여제공 결과평가서(반기 1회)", "pts": 4, "zero_risk": True},
    {"no": 23, "area": "서비스 결과", "title": "수급자 상태변화 모니터링·반영", "pts": 4, "zero_risk": False},
    {"no": 24, "area": "서비스 결과", "title": "현장 시연 및 직원 면담 평가", "pts": 4, "zero_risk": True},
    {"no": 25, "area": "서비스 결과", "title": "수급자·보호자 만족도 조사", "pts": 3, "zero_risk": False},
    {"no": 26, "area": "서비스 결과", "title": "청구 적정성 및 가산·감산 준수", "pts": 2, "zero_risk": True},
]

OBLIGATION_SCHEDULES = [
    {"code": "H1", "cycle": "반기", "title": "노인인권·학대예방 교육 (교육일시 기재)"},
    {"code": "H2", "cycle": "반기", "title": "낙상·욕창·인지 위험도평가 (대면·인지검사 원본)"},
    {"code": "H3", "cycle": "반기", "title": "급여제공 결과평가서 작성 (평가일자·총평·작성자)"},
    {"code": "H4", "cycle": "반기", "title": "사례관리 회의 개최 (3인 이상·직원별 의견)"},
    {"code": "H5", "cycle": "반기", "title": "인지프로그램 관련 직원 교육 실시"},
    {"code": "Q1", "cycle": "분기", "title": "요양보호사 정기 상담 기록"},
    {"code": "Q2", "cycle": "분기", "title": "직원 복지·포상 제공 대장 (2026.01~ 확인)"},
    {"code": "Y1", "cycle": "연간", "title": "인권교육 이수 (센터장 포함 전 직원 매년 4시간 이상)"},
    {"code": "Y2", "cycle": "격년", "title": "요양보호사 보수교육 8시간 (2026년 짝수 출생연도 대상)"},
]


def _ensure_column(conn, table: str, col: str, col_def: str) -> None:
    cols = {r["name"] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()}
    if col not in cols:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {col} {col_def}")


def _init_db() -> None:
    now = time.strftime("%Y-%m-%d %H:%M:%S")
    with core.make_sqlite_conn(DB_PATH) as conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS beneficiaries(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                grade TEXT NOT NULL,
                start_date TEXT NOT NULL,
                status TEXT DEFAULT '이용중',
                end_date TEXT DEFAULT '',
                dispose_due_date TEXT DEFAULT '',
                forms_json TEXT DEFAULT '{}',
                created_at TEXT
            )"""
        )
        conn.execute(
            """CREATE TABLE IF NOT EXISTS staff(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                role TEXT DEFAULT '요양보호사',
                status TEXT DEFAULT '대직가능',
                assigned_count INTEGER DEFAULT 0,
                years_service REAL DEFAULT 0.0,
                birth_year INTEGER DEFAULT 1970,
                senior_edu INTEGER DEFAULT 0,
                rural_area INTEGER DEFAULT 0,
                monthly_hours INTEGER DEFAULT 60,
                created_at TEXT
            )"""
        )
        _ensure_column(conn, "staff", "years_service", "REAL DEFAULT 0.0")
        _ensure_column(conn, "staff", "birth_year", "INTEGER DEFAULT 1970")
        _ensure_column(conn, "staff", "senior_edu", "INTEGER DEFAULT 0")
        _ensure_column(conn, "staff", "rural_area", "INTEGER DEFAULT 0")
        _ensure_column(conn, "staff", "monthly_hours", "INTEGER DEFAULT 60")

        conn.execute(
            """CREATE TABLE IF NOT EXISTS eval_status(
                no INTEGER PRIMARY KEY,
                status TEXT DEFAULT '미점검',
                updated_at TEXT
            )"""
        )
        conn.execute(
            """CREATE TABLE IF NOT EXISTS schedule_checks(
                code TEXT PRIMARY KEY,
                done INTEGER DEFAULT 0,
                done_date TEXT DEFAULT ''
            )"""
        )
        conn.execute(
            """CREATE TABLE IF NOT EXISTS audit_logs(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                action TEXT,
                detail TEXT,
                created_at TEXT
            )"""
        )
        conn.execute(
            """CREATE TABLE IF NOT EXISTS care_settings(
                k TEXT PRIMARY KEY,
                v TEXT
            )"""
        )
        for ind in EVAL_INDICATORS_26:
            conn.execute(
                "INSERT OR IGNORE INTO eval_status(no, status, updated_at) VALUES (?, '미점검', ?)",
                (ind["no"], now),
            )
        for sch in OBLIGATION_SCHEDULES:
            conn.execute(
                "INSERT OR IGNORE INTO schedule_checks(code, done, done_date) VALUES (?, 0, '')",
                (sch["code"],),
            )
        if conn.execute("SELECT COUNT(*) FROM staff").fetchone()[0] == 0:
            for nm, st, cnt, yrs, by, sedu in [
                ("김영희 선생", "대직가능", 1, 5.5, 1968, 1),
                ("박정숙 선생", "근무가능", 2, 2.0, 1971, 0),
                ("이순자 선생", "대직가능", 0, 7.2, 1966, 1),
            ]:
                conn.execute(
                    "INSERT INTO staff(name, role, status, assigned_count, years_service, birth_year, senior_edu, rural_area, monthly_hours, created_at) VALUES (?, '요양보호사', ?, ?, ?, ?, ?, 0, 80, ?)",
                    (nm, st, cnt, yrs, by, sedu, now),
                )
        conn.execute("INSERT OR IGNORE INTO care_settings(k, v) VALUES ('staff_count', '12')")
        conn.execute("INSERT OR IGNORE INTO care_settings(k, v) VALUES ('prev_eval_pass', '0')")
        conn.commit()


def _log_audit(action: str, detail: str) -> None:
    """개인정보를 제외한 비식별 감사 이력(10년 보관 기준) 기록."""
    now = time.strftime("%Y-%m-%d %H:%M:%S")
    with core.make_sqlite_conn(DB_PATH) as conn:
        conn.execute("INSERT INTO audit_logs(action, detail, created_at) VALUES (?, ?, ?)", (action, detail, now))
        conn.commit()


def calc_staff_allowances(years_service: float, birth_year: int, senior_edu: bool, rural_area: bool, monthly_hours: int, check_year=None) -> dict:
    """2026년 7월 시행 요양보호사 처우개선 수당(방문형 기준) 및 격년제 보수교육 대상 판별."""
    yrs = max(0.0, float(years_service or 0.0))
    check_year=check_year or rates.today().year
    try:
        day,row=rates.select()
        pay=(row or {}).get("staff_pay")
        if not row and day.year==2026 and day.month>=7:
            pay={"1":50000,"3":110000,"5":130000,"7":150000,"senior":150000,"rural":50000}
    except Exception:
        pay=None
    band=next((n for n in (7,5,3,1) if yrs>=n),0)
    longevity=pay[str(band)] if pay and band else 0
    longevity_band=f"{band}년 이상" if pay else "수당표 미확인"
    senior_pay=pay["senior"] if pay and yrs>=5 and senior_edu else 0
    rural_pay=pay["rural"] if pay and rural_area and int(monthly_hours or 0)>=60 else 0
    total_allowance = longevity + senior_pay + rural_pay
    by = int(birth_year or 1970)
    edu_due = (by % 2) == (check_year % 2)
    return {
        "longevity_pay": longevity,
        "longevity_band": longevity_band,
        "senior_pay": senior_pay,
        "rural_pay": rural_pay,
        "total_allowance": total_allowance if pay else None,
        "edu_due": edu_due,
        "edu_note": f"{check_year}년 보수교육 대상({'짝수' if check_year % 2 == 0 else '홀수'} 출생연도 8시간)" if edu_due else f"{check_year}년 보수교육 비대상(차기 연도)",
    }


def calculate_care_fee(
    grade: str,
    service_type: str,
    minutes: int,
    sessions_per_month: int,
    copay_type: str,
    extra_rate_pct: float = 0.0,
    severe_add: bool = False,
    bath_workers: int = 2,
    year=None, service_date=None,
) -> dict:
    try:
        day, row = rates.select(year, service_date)
    except ValueError as e:
        return {"ok":False, "error":str(e)}
    except Exception:
        return {"ok":False, "error":"수가표 검증 실패 · 모듈 6을 확인하세요."}
    yr = str(day.year)
    limits_map = row["limits"] if row else MONTHLY_LIMITS_2026
    bath = row["bath"] if row else VISIT_BATH_FEE_2026
    care = {int(k):v for k,v in row["care"].items()} if row else VISIT_CARE_FEE_2026
    adds = row["extra"] if row else {"60":2000,"120":4000,"180":6000,"bath_worker":3000}
    if grade not in limits_map or copay_type not in COPAY_RATES:
        return {"ok":False,"error":"등급 또는 부담 유형을 확인하세요."}
    if service_type not in bath and (service_type!="방문요양" or minutes not in care):
        return {"ok":False,"error":"지원되지 않는 서비스 또는 시간입니다."}
    limit = limits_map[grade]
    cnt = max(1, min(31, int(sessions_per_month or 20)))

    is_bath = service_type in bath
    if is_bath:
        base_unit = bath[service_type]
        unit_desc = service_type
        used_mins = 60
    else:
        used_mins = min(care.keys(), key=lambda m: abs(m - int(minutes or 180)))
        base_unit = care[used_mins]
        unit_desc = f"방문요양 {used_mins}분"

    extra = max(0.0, min(60.0, float(extra_rate_pct or 0.0)))
    unit_fee = int(round(base_unit * (1.0 + extra / 100.0)))

    # 고시 기준 중증(1·2등급) 가산: 월 한도액 제외 & 수급자 본인부담 0원(전액 공단 부담)
    # - 방문요양: 60분~120분 미만 2,000원 / 120분~180분 미만 4,000원 / 180분 이상 6,000원 (60분 미만 0원)
    # - 방문목욕(60분 이상): 요양보호사 1인 3,000원 / 2인 6,000원
    severe_unit_add = 0
    if severe_add and grade in ("1등급", "2등급"):
        if is_bath:
            w = 2 if int(bath_workers or 2) >= 2 else 1
            severe_unit_add = adds["bath_worker"] * w
        else:
            if used_mins >= 180:
                severe_unit_add = adds["180"]
            elif used_mins >= 120:
                severe_unit_add = adds["120"]
            elif used_mins >= 60:
                severe_unit_add = adds["60"]
            else:
                severe_unit_add = 0

    base_total = unit_fee * cnt
    severe_total = severe_unit_add * cnt
    total = base_total + severe_total
    rate = row["copay_bp"][copay_type.split("(")[0]]/10000 if row else COPAY_RATES[copay_type]
    covered = min(base_total, limit)
    excess = max(0, base_total - limit)
    copay_covered = int(round(covered * rate))
    copay = copay_covered + excess
    nhis_pay = (covered - copay_covered) + severe_total

    note = (f'{row["notice"]} · 시행 {row["start"]} · 보험료율 {row["insurance_bp100"]/10000:g}% · {row["source"]}'
            if row else "2026년 내장 예시 · 실제 청구 전 공식 기준 확인 필요")
    state = core.read_json_safe(rates.ROOT/"status.json",{})
    if state.get("success")!=rates.today().isoformat() or "실패" in state.get("message",""):
        note += " · 최신 자료 확인 안 됨"
    return {
        "service_date":day.isoformat(), "copay_percent": round(rate*100, 4),
        "ok": True,
        "year": yr,
        "grade": grade,
        "service": unit_desc,
        "monthly_limit": limit,
        "unit_fee": unit_fee,
        "severe_unit_add": severe_unit_add,
        "severe_total": severe_total,
        "sessions": cnt,
        "extra_rate_pct": extra,
        "total_fee": total,
        "excess": excess,
        "copay": copay,
        "nhis_pay": nhis_pay,
        "limit_over": excess > 0,
        "note": note,
    }


def validate_legal_dates(
    assess_date: str,
    plan_date: str,
    confirm_date: str,
    notify_date: str,
    start_date: str,
    has_narrative_and_food: bool = True,
    has_cist_original: bool = True,
    has_change_sign_notify: bool = True,
) -> dict:
    labels = [
        ("욕구사정일", assess_date),
        ("계획서 작성일", plan_date),
        ("수급자 확인일", confirm_date),
        ("공단 통보일", notify_date),
        ("급여 시작일", start_date),
    ]
    parsed = []
    for lb, val in labels:
        try:
            parsed.append((lb, datetime.strptime((val or "").strip(), "%Y-%m-%d")))
        except Exception:
            return {"ok": False, "error": f"{lb} 날짜는 YYYY-MM-DD 형식이어야 합니다."}

    issues = []
    for i in range(len(parsed) - 1):
        lb1, d1 = parsed[i]
        lb2, d2 = parsed[i + 1]
        if d2 < d1:
            issues.append(f"{lb2}({d2.strftime('%Y-%m-%d')})이 {lb1}({d1.strftime('%Y-%m-%d')})보다 빠릅니다.")
    if not has_narrative_and_food:
        issues.append("[0점위험] 욕구사정 서술형 총평 및 기피식품 기재 누락")
    if not has_cist_original:
        issues.append("[0점위험] 위험도평가 인지검사(CIST/K-MMSE) 원본 보관 누락")
    if not has_change_sign_notify:
        issues.append("[0점위험] 변경 계획 서명 및 급여 시작일까지 통보 미완료")

    ok = len(issues) == 0
    _log_audit("LEGAL_DATE_CHECK", f"result={'PASS' if ok else 'FAIL'} issues={len(issues)}")
    return {
        "ok": ok,
        "issues": issues,
        "message": "예시 날짜·입력 항목 점검 통과 · 법정 적합성은 별도 확인" if ok else "⚠️ " + " / ".join(issues),
    }


def _interview_sample_count(staff_count: int) -> int:
    if staff_count >= 30:
        return 4
    if staff_count >= 10:
        return 3
    return 2


def get_care_state() -> dict:
    with core.make_sqlite_conn(DB_PATH) as conn:
        bens = [dict(r) for r in conn.execute("SELECT * FROM beneficiaries ORDER BY id DESC").fetchall()]
        for b in bens:
            try:
                b["forms"] = json.loads(b.get("forms_json") or "{}")
            except Exception:
                b["forms"] = {}
        staff_raw = [dict(r) for r in conn.execute("SELECT * FROM staff ORDER BY assigned_count ASC, id ASC").fetchall()]
        staff = []
        for s in staff_raw:
            al = calc_staff_allowances(
                s.get("years_service") or 0.0,
                s.get("birth_year") or 1970,
                bool(s.get("senior_edu")),
                bool(s.get("rural_area")),
                s.get("monthly_hours",60),
            )
            staff.append({**s, **al})
        ev_map = {r["no"]: r["status"] for r in conn.execute("SELECT no, status FROM eval_status").fetchall()}
        sch_map = {r["code"]: dict(r) for r in conn.execute("SELECT code, done, done_date FROM schedule_checks").fetchall()}
        audits = [dict(r) for r in conn.execute("SELECT * FROM audit_logs ORDER BY id DESC LIMIT 20").fetchall()]
        cfg_rows = {r["k"]: r["v"] for r in conn.execute("SELECT k, v FROM care_settings").fetchall()}

    staff_cnt = int(cfg_rows.get("staff_count") or 12)
    prev_pass = cfg_rows.get("prev_eval_pass") == "1"
    eval_list = []
    score = 0
    zero_risk_pending = 0
    for ind in EVAL_INDICATORS_26:
        st = ev_map.get(ind["no"], "미점검")
        if st == "충족":
            score += ind["pts"]
        elif ind["zero_risk"]:
            zero_risk_pending += 1
        eval_list.append({**ind, "status": st})

    sched_list = []
    undone_sched = 0
    for s in OBLIGATION_SCHEDULES:
        row = sch_map.get(s["code"], {"done": 0, "done_date": ""})
        done = bool(row.get("done"))
        if not done:
            undone_sched += 1
        sched_list.append({**s, "done": done, "done_date": row.get("done_date") or ""})

    return {
        "ok": True,
        "version": M3_VERSION,
        "beneficiaries": bens,
        "staff": staff,
        "eval_indicators": eval_list,
        "eval_score": score,
        "zero_risk_pending": zero_risk_pending,
        "staff_count": staff_cnt,
        "interview_sample": _interview_sample_count(staff_cnt),
        "prev_eval_pass": prev_pass,
        "schedules": sched_list,
        "undone_schedules": undone_sched,
        "audit_logs": audits,
        "retention_5_forms": RETENTION_5_FORMS,
    }


def add_beneficiary(name: str, grade: str, start_date: str, forms: dict | None = None) -> dict:
    nm = (name or "").strip()
    if not nm:
        return {"ok": False, "error": "수급자 성명을 입력하세요."}
    sd = (start_date or "").strip() or time.strftime("%Y-%m-%d")
    f_obj = forms or {k: False for k in RETENTION_5_FORMS}
    now = time.strftime("%Y-%m-%d %H:%M:%S")
    with core.make_sqlite_conn(DB_PATH) as conn:
        conn.execute(
            "INSERT INTO beneficiaries(name, grade, start_date, status, forms_json, created_at) VALUES (?, ?, ?, '이용중', ?, ?)",
            (nm, grade or "4등급", sd, json.dumps(f_obj, ensure_ascii=False), now),
        )
        conn.commit()
    _log_audit("BEN_ADD", f"grade={grade or '4등급'} start={sd}")
    return {"ok": True, "message": f"수급자 등록 완료 (로컬 DB 전용 저장 · {grade or '4등급'})"}


def end_beneficiary(ben_id: int, end_date: str = "") -> dict:
    ed = (end_date or "").strip() or time.strftime("%Y-%m-%d")
    try:
        dt = datetime.strptime(ed, "%Y-%m-%d")
    except Exception:
        return {"ok": False, "error": "종결일은 YYYY-MM-DD 형식이어야 합니다."}
    dispose_due = (dt + timedelta(days=365)).strftime("%Y-%m-%d")
    with core.make_sqlite_conn(DB_PATH) as conn:
        cur = conn.execute("SELECT id FROM beneficiaries WHERE id=?", (int(ben_id),)).fetchone()
        if not cur:
            return {"ok": False, "error": "해당 수급자를 찾을 수 없습니다."}
        conn.execute(
            "UPDATE beneficiaries SET status='종결', end_date=?, dispose_due_date=? WHERE id=?",
            (ed, dispose_due, int(ben_id)),
        )
        conn.commit()
    _log_audit("BEN_END", f"id={ben_id} end={ed} dispose_due={dispose_due}")
    return {"ok": True, "dispose_due_date": dispose_due, "message": f"종결 처리 완료 (1년 후 폐기예정일: {dispose_due})"}


def toggle_ben_form(ben_id: int, form_name: str) -> dict:
    with core.make_sqlite_conn(DB_PATH) as conn:
        row = conn.execute("SELECT forms_json FROM beneficiaries WHERE id=?", (int(ben_id),)).fetchone()
        if not row:
            return {"ok": False, "error": "수급자를 찾을 수 없습니다."}
        try:
            f = json.loads(row["forms_json"] or "{}")
        except Exception:
            f = {}
        f[form_name] = not bool(f.get(form_name))
        conn.execute("UPDATE beneficiaries SET forms_json=? WHERE id=?", (json.dumps(f, ensure_ascii=False), int(ben_id)))
        conn.commit()
    return {"ok": True, "forms": f}


def add_staff(
    name: str,
    status: str = "대직가능",
    years_service: float = 0.0,
    birth_year: int = 1970,
    senior_edu: bool = False,
    rural_area: bool = False,
    monthly_hours: int = 60,
) -> dict:
    nm = (name or "").strip()
    if not nm:
        return {"ok": False, "error": "직원 이름을 입력하세요."}
    now = time.strftime("%Y-%m-%d %H:%M:%S")
    yrs = max(0.0, min(50.0, float(years_service or 0.0)))
    by = max(1940, min(2010, int(birth_year or 1970)))
    mh = max(0, min(300, int(monthly_hours or 0)))
    with core.make_sqlite_conn(DB_PATH) as conn:
        conn.execute(
            "INSERT INTO staff(name, role, status, assigned_count, years_service, birth_year, senior_edu, rural_area, monthly_hours, created_at) VALUES (?, '요양보호사', ?, 0, ?, ?, ?, ?, ?, ?)",
            (nm, status if status in ("대직가능", "근무가능", "휴무") else "대직가능", yrs, by, 1 if senior_edu else 0, 1 if rural_area else 0, mh, now),
        )
        conn.commit()
    al = calc_staff_allowances(yrs, by, senior_edu, rural_area, mh)
    _log_audit("STAFF_ADD", f"status={status} yrs={yrs}")
    if al["total_allowance"] is None:
        return {"ok": True, "message":"직원 등록 완료 · 수당표 미확인"}
    return {"ok": True, "message": f"직원 [{nm}] 등록 완료 (예상 처우수당 월 {al['total_allowance']:,}원)"}


def assign_emergency_sub(reason: str = "결원 긴급 대직") -> dict:
    with core.make_sqlite_conn(DB_PATH) as conn:
        cand = conn.execute(
            "SELECT * FROM staff WHERE status IN ('대직가능', '근무가능') ORDER BY (CASE WHEN status='대직가능' THEN 0 ELSE 1 END), assigned_count ASC, id ASC LIMIT 1"
        ).fetchone()
        if not cand:
            return {"ok": False, "error": "현재 대직 또는 근무 가능한 직원이 없습니다."}
        conn.execute("UPDATE staff SET assigned_count = assigned_count + 1 WHERE id=?", (cand["id"],))
        conn.commit()
    _log_audit("SUB_ASSIGN", f"staff_id={cand['id']} reason={reason}")
    return {
        "ok": True,
        "staff_name": cand["name"],
        "message": f"🚨 긴급 대직 자동 배정 완료: [{cand['name']}] (사유: {reason})",
    }


def update_eval_item(no: int, status: str) -> dict:
    if status not in ("미점검", "충족", "누락(0점위험)"):
        return {"ok": False, "error": "유효하지 않은 점검 상태입니다."}
    now = time.strftime("%Y-%m-%d %H:%M:%S")
    with core.make_sqlite_conn(DB_PATH) as conn:
        conn.execute("UPDATE eval_status SET status=?, updated_at=? WHERE no=?", (status, now, int(no)))
        conn.commit()
    _log_audit("EVAL_UPDATE", f"no={no} status={status}")
    return {"ok": True, "message": f"지표 {no}번 → [{status}] 반영"}


def toggle_schedule(code: str) -> dict:
    today = time.strftime("%Y-%m-%d")
    with core.make_sqlite_conn(DB_PATH) as conn:
        row = conn.execute("SELECT done FROM schedule_checks WHERE code=?", (code,)).fetchone()
        if not row:
            return {"ok": False, "error": "일정 코드를 찾을 수 없습니다."}
        new_done = 0 if row["done"] else 1
        conn.execute("UPDATE schedule_checks SET done=?, done_date=? WHERE code=?", (new_done, today if new_done else "", code))
        conn.commit()
    _log_audit("SCHED_TOGGLE", f"code={code} done={new_done}")
    return {"ok": True, "message": f"의무일정 [{code}] {'완료 기록(' + today + ')' if new_done else '미완료 복원'}"}


def save_eval_meta(staff_count: int, prev_eval_pass: bool) -> dict:
    sc = max(1, min(500, int(staff_count or 12)))
    with core.make_sqlite_conn(DB_PATH) as conn:
        conn.execute("INSERT OR REPLACE INTO care_settings(k, v) VALUES ('staff_count', ?)", (str(sc),))
        conn.execute("INSERT OR REPLACE INTO care_settings(k, v) VALUES ('prev_eval_pass', ?)", ("1" if prev_eval_pass else "0",))
        conn.commit()
    return {"ok": True, "interview_sample": _interview_sample_count(sc), "message": f"기관 종사자 {sc}명 기준 면담 표본 {_interview_sample_count(sc)}명 반영"}


def run_nl_care(cmd: str) -> dict:
    q = (cmd or "").strip()
    if not q:
        return {"ok": False, "reply": "명령을 입력하세요."}
    st = get_care_state()
    if "계산" in q or "수가" in q:
        g = "3등급" if "3등급" in q else ("1등급" if "1등급" in q else ("2등급" if "2등급" in q else ("5등급" if "5등급" in q else ("인지" if "인지" in q else "4등급"))))
        m_min = re.search(r"(\d+)\s*분", q)
        m_cnt = re.search(r"(\d+)\s*회", q)
        mins = int(m_min.group(1)) if m_min else 180
        cnt = int(m_cnt.group(1)) if m_cnt else 20
        svc = "방문목욕(차량내)" if "목욕" in q else "방문요양"
        years = re.findall(r"(?<!\d)(\d{4})(?!\d)", q)
        if len(years)>1:
            return {"ok":True,"reply":"한 번에 한 제공일을 입력하세요."}
        yr = years[0] if years else None
        date_match = re.search(r"(\d{4})[-./년]\s*(\d{1,2})[-./월]\s*(\d{1,2})",q)
        provided = "-".join(x.zfill(2) for x in date_match.groups()) if date_match else None
        if g=="인지": g="인지지원등급"
        sev = ("중증" in q) or (g in ("1등급", "2등급") and "가산" in q)
        bw = 1 if ("1인" in q and "목욕" in q) else 2
        r = calculate_care_fee(g, svc, mins, cnt, "일반(15%)", 0.0, severe_add=sev, bath_workers=bw, year=yr, service_date=provided)
        if not r["ok"]:
            return {"ok":True,"reply":r["error"]}
        return {
            "ok": True,
            "reply": f"[{r['year']}년 · {r['grade']} · {r['service']} {r['sessions']}회] 월한도 {r['monthly_limit']:,}원 | 총수가 {r['total_fee']:,}원(중증가산 회당 {r['severe_unit_add']:,}원) | 본인부담 {r['copay']:,}원 (초과 {r['excess']:,}원) · {r['note']}",
        }
    if "처우" in q or "수당" in q or "보수교육" in q:
        due_names = [s["name"] for s in st["staff"] if s.get("edu_due")]
        return {
            "ok": True,
            "reply": f"현재 수당 기준은 직원 목록에서 확인하세요. 보수교육 대상: {due_names}",
        }
    if "날짜" in q or "서식" in q:
        return {
            "ok": True,
            "reply": "5단계 순서: 욕구사정일 ≤ 계획서 작성일 ≤ 확인일 ≤ 통보일 ≤ 급여 시작일. (2026 연동 사슬: 서술형 총평·기피식품, 인지검사 원본 보관, 변경 계획 서명·시작일까지 통보 필수)",
        }
    if "평가지표" in q or "점수" in q:
        return {
            "ok": True,
            "reply": f"2026 방문요양 26개 지표 예상 점수: {st['eval_score']}/100점 | 0점위험 미점검·누락 {st['zero_risk_pending']}건 | 면담 표본 {st['interview_sample']}명 (종사자 {st['staff_count']}명 기준)",
        }
    if "반기" in q or "분기" in q or "일정" in q:
        undone = [f"{s['code']}({s['cycle']}): {s['title']}" for s in st["schedules"] if not s["done"]]
        return {
            "ok": True,
            "reply": f"미완료 의무일정 {len(undone)}건: " + (" / ".join(undone[:4]) if undone else "전체 완료!"),
        }
    if "폐기" in q or "종결" in q:
        ended = [f"{b['name']}(종결 {b['end_date']} → 폐기 {b['dispose_due_date']})" for b in st["beneficiaries"] if b["status"] == "종결"]
        return {
            "ok": True,
            "reply": f"종결 수급자 1년 후 폐기 예정 {len(ended)}건: " + (", ".join(ended[:4]) if ended else "없음"),
        }
    if "대직" in q:
        r = assign_emergency_sub("자연어 긴급 대직")
        return {"ok": r.get("ok", False), "reply": r.get("message") or r.get("error")}
    return {
        "ok": True,
        "reply": "지원 명령 예: '3등급 방문요양 180분 20회 계산', '2027년 1등급 계산', '요양보호사 수당 보수교육', '법정서식 날짜 규칙', '2026 평가지표 점수', '반기 의무 일정', '종결 수급자 폐기 현황', '긴급 대직 추천'",
    }


HTML_M3 = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>늘봄 · 모듈 3 재가요양센터 통합관리</title>
<style>{core.COMMON_CSS}
.tabs{{display:flex;gap:6px;flex-wrap:wrap;margin:10px 0}}
.tab{{background:#162238;color:#cbd5e1;border:1px solid #2c3e5e;border-radius:8px;padding:7px 12px;cursor:pointer;font-size:13px}}
.tab.active{{background:#2563eb;color:#fff;border-color:#3b82f6;font-weight:700}}
.pill-ok{{color:#4ade80;font-weight:700}} .pill-warn{{color:#f87171;font-weight:700}}
</style></head><body><div class="wrap"><details class="panel"><summary>여가 활동 · 큰 그림 맞추기</summary>
<p>모듈 7 → 그림 보드 퍼즐 → 그림책 → 추억의 고향 → 큰 조각 → 시작 순으로 선택하세요. 막히면 셈에게 도움을 요청하세요.</p>
<p>요양기록은 게임에 전달하지 않습니다. 공용 기기에서는 기본 그림을 사용하세요. 게임 기록과 내 사진은 같은 사용자 계정에 남습니다.</p>
<button type="button" onclick="if(window.parent!==window)window.parent.postMessage('neulbom-puzzle',location.protocol+'//'+location.hostname+':8890');else window.open(location.protocol+'//'+location.hostname+':8890/','_blank','noopener')">늘봄 허브에서 게임 열기</button></details>
<div class="topbar"><div class="row"><strong>🏥 늘봄 · 모듈 3 재가요양센터 제공일별 통합관리 (v{M3_VERSION})</strong>
<span class="badge" style="color:#4ade80">로컬 SQLite 전용 · 개인정보 외부전송 차단</span>
<span id="top-score" class="badge">예상점수: -</span>
<span id="top-sched" class="badge">미완료 일정: -</span></div>
<div class="row"><button type="button" onclick="document.getElementById('help-modal').hidden=false">📘 도우미(F1)</button>
<label class="badge"><input id="tip-enabled" type="checkbox" checked> 풍선도움말</label></div></div>

<div class="tabs">
<button type="button" class="tab active" onclick="swTab('t-calc',this)">🧮 수가·중증가산·날짜</button>
<button type="button" class="tab" onclick="swTab('t-eval',this)">🏅 2026 평가지표 26종</button>
<button type="button" class="tab" onclick="swTab('t-sched',this)">📅 반기·분기·교육 일정</button>
<button type="button" class="tab" onclick="swTab('t-ben',this)">👥 수급자·직원처우·대직</button>
</div>

<div id="t-calc" class="tab-pane">
<div class="grid-2">
<div class="panel"><strong>🧮 제공일별 장기요양 수가 · 월 한도액 · 중증가산 계산기</strong>
<details><summary>2027년 발표 자료 · 1·2등급 월 한도액과 보험료율</summary><p>2027년 보건복지부 발표 참고값 · 재가급여 월 한도액 1등급 2,891,400원, 2등급 2,682,300원. 장기요양보험료율은 소득 대비 0.9994%, 건강보험료 대비 13.90%입니다. 보험료율은 서비스 본인부담률과 다릅니다.</p><p>참고용이며 아래 계산에 자동 적용되지 않습니다. <a href="https://www.mohw.go.kr/board.es?act=view&amp;bid=0027&amp;list_no=1492396&amp;mid=a10503000000" target="_blank" rel="noopener">보건복지부 발표 원문</a></p></details>
<p id="rate-coverage" role="status">제공일 기준 수가 확인 중</p>
<p>모듈 6 → 전체 확인에서 수가표와 검증 환경을 확인하세요. <a href="{rates.LAW}" target="_blank" rel="noopener">공식 고시 보기</a></p>
<div class="row" style="margin:8px 0">
<label>제공일 <input type="date" id="c-date" required></label>
<select id="c-grade"><option>1등급</option><option>2등급</option><option>3등급</option><option selected>4등급</option><option>5등급</option><option>인지지원등급</option></select>
<select id="c-svc" onchange="document.getElementById('c-min').disabled=this.value!=='방문요양';document.getElementById('c-bw').disabled=this.value==='방문요양'">
<option value="방문요양">방문요양</option><option>방문목욕(차량내)</option><option>방문목욕(가정내)</option><option>방문목욕(차량미이용)</option></select>
<select id="c-min"><option value="30">30분</option><option value="60">60분</option><option value="90">90분</option><option value="120">120분</option><option value="150">150분</option><option value="180" selected>180분</option><option value="210">210분</option><option value="240">240분</option></select>
<select id="c-bw" disabled title="목욕 인원"><option value="2" selected>목욕 2인</option><option value="1">목욕 1인</option></select></div>
<div class="row" style="margin-bottom:8px">
<input id="c-cnt" type="number" value="20" min="1" max="31" style="width:68px" title="월 이용 횟수">
<select id="c-rate"><option value="일반(15%)">일반</option><option value="감경40%(9%)">감경40%</option><option value="감경60%(6%)">감경60%</option><option value="기초수급(0%)">기초수급</option></select>
<label class="badge">가산(%) <input id="c-ext" type="number" value="0" min="0" max="60" style="width:56px"></label>
<label class="badge" title="제공일 기준 가산"><input id="c-sev" type="checkbox"> 중증(1·2등급) 가산</label>
<button type="button" class="primary" onclick="calcFee()">계산</button></div>
<div id="fee-out" class="badge" style="display:block;line-height:1.6">계산 대기 중</div>
<div style="font-size:11.5px;color:var(--muted);margin-top:6px">※ 실전 청구 및 RFID 태그 전송은 공단 스마트장기요양 전산과 병행하세요.</div></div>

<div class="panel"><p>2027년 법정서식 적합성은 미검증입니다. 아래 항목은 2026년 예시의 날짜 순서만 점검합니다.</p><strong>📋 5단계 법정서식 날짜 & 2026년 0점 연동 사슬 검사</strong>
<div class="row" style="margin:8px 0">
<label class="badge">욕구사정 <input id="d-1" type="date" value="2026-12-01"></label>
<label class="badge">계획작성 <input id="d-2" type="date" value="2026-12-02"></label>
<label class="badge">확인 <input id="d-3" type="date" value="2026-12-03"></label>
<label class="badge">통보 <input id="d-4" type="date" value="2026-12-04"></label>
<label class="badge">급여시작 <input id="d-5" type="date" value="2026-12-05"></label></div>
<div class="row" style="margin-bottom:8px">
<label class="badge"><input id="chk-nar" type="checkbox" checked> 서술형 총평·기피식품</label>
<label class="badge"><input id="chk-cist" type="checkbox" checked> 인지검사(CIST/MMSE) 원본</label>
<label class="badge"><input id="chk-chg" type="checkbox" checked> 변경계획 서명·통보</label>
<button type="button" class="green" onclick="chkDate()">연동 사슬 검증</button></div>
<div id="date-out" class="badge" style="display:block">검증 대기 중</div></div>
</div></div>

<div id="t-eval" class="tab-pane" hidden>
<div class="panel">
<div class="row" style="justify-content:space-between;margin-bottom:8px">
<div class="row"><strong>🏅 2026년 연습용 지표 · 2027년 평가 기준 미검증</strong>
<label class="badge"><input id="flt-zero" type="checkbox" onchange="renderEval()"> ⚠️ 0점위험만 보기</label></div>
<div class="row">
<label class="badge">종사자 수 <input id="meta-staff" type="number" value="12" min="1" style="width:60px"></label>
<label class="badge"><input id="meta-prev" type="checkbox"> 직전평가 충족(전산연계 경감)</label>
<button type="button" onclick="saveMeta()">표본 계산</button>
<span id="meta-out" class="badge">면담 표본: -</span></div></div>
<div style="max-height:380px;overflow:auto"><table><tr><th>번호</th><th>영역</th><th>지표명</th><th>배점</th><th>0점위험</th><th>상태 변경</th></tr><tbody id="eval-rows"></tbody></table></div>
</div></div>

<div id="t-sched" class="tab-pane" hidden>
<div class="panel"><strong>📅 2026년 예시 일정 · 2027년 기준 미검증 · 반기(5종) · 분기(2종) · 연간/격년(2종) 의무 일정 알림 및 완료 체크</strong>
<table style="margin-top:8px"><tr><th>코드</th><th>주기</th><th>의무 항목</th><th>상태</th><th>완료일</th><th>처리</th></tr><tbody id="sched-rows"></tbody></table>
</div></div>

<div id="t-ben" class="tab-pane" hidden>
<div class="grid-2">
<div class="panel"><strong>👵 수급자 등록 · 5년 의무보존 5종 · 종결 1년 폐기</strong>
<div class="row" style="margin:8px 0">
<input id="b-name" placeholder="수급자 성명" style="width:120px">
<select id="b-grade"><option>1등급</option><option>2등급</option><option>3등급</option><option selected>4등급</option><option>5등급</option><option>인지지원등급</option></select>
<input id="b-date" type="date" value="2026-12-23">
<button type="button" class="primary" onclick="addBen()">등록</button></div>
<div id="ben-box" style="max-height:260px;overflow:auto"></div></div>

<div class="panel"><strong>🧑‍⚕️ 요양보호사 처우개선(현재 기준) · 보수교육 · 긴급 대직</strong>
<div class="row" style="margin:8px 0">
<input id="s-name" placeholder="성명" style="width:88px">
<select id="s-st"><option>대직가능</option><option>근무가능</option><option>휴무</option></select>
<label class="badge">근속(년) <input id="s-yrs" type="number" value="3" step="0.5" min="0" style="width:48px"></label>
<label class="badge">출생연도 <input id="s-by" type="number" value="1970" min="1940" max="2010" style="width:58px"></label></div>
<div class="row" style="margin-bottom:8px">
<label class="badge"><input id="s-sedu" type="checkbox"> 선임승급교육</label>
<label class="badge"><input id="s-rur" type="checkbox"> 취약지역(월60h+)</label>
<button type="button" onclick="addStaff()">직원 등록</button>
<button type="button" class="danger" onclick="assignSub()">🚨 긴급 대직 매칭</button></div>
<div id="staff-box" style="max-height:130px;overflow:auto;margin-bottom:8px"></div>
<strong>📜 10년 비식별 감사 이력 (최근 20건)</strong>
<div id="audit-box" style="max-height:95px;overflow:auto;margin-top:4px"></div></div>
</div></div>

<div class="panel" style="margin-top:12px"><strong>💬 대화형 자연어 실행 창</strong>
<div class="row" style="margin-top:8px">
<input id="nl-q" style="flex:1" placeholder="예: 3등급 방문요양 180분 20회 계산, 2027년 1등급 계산, 요양보호사 수당 보수교육, 법정서식 날짜 규칙" onkeydown="if(event.key==='Enter')askNl()">
<button type="button" class="primary" onclick="askNl()">실행</button></div>
<div id="nl-out" class="badge" style="display:block;margin-top:8px">자연어 질의를 입력해 주세요.</div></div>
</div>

<script>{core.COMMON_TIP_AND_HELP_JS}
let STATE={{eval_indicators:[],schedules:[],beneficiaries:[],staff:[],audit_logs:[],retention_5_forms:[]}};
function hdr(){{return {{'Content-Type':'application/json'}};}}
function swTab(id,btn){{document.querySelectorAll('.tab-pane').forEach(p=>p.hidden=true);document.querySelectorAll('.tab').forEach(b=>b.classList.remove('active'));document.getElementById(id).hidden=false;btn.classList.add('active');}}
async function loadState(){{
  const d=await apiJson('/api/m3/state',{{headers:hdr()}});
  STATE=d;
  document.getElementById('top-score').textContent=`예상점수: ${{d.eval_score}}/100 (0점위험 ${{d.zero_risk_pending}}건)`;
  document.getElementById('top-sched').textContent=`미완료 일정: ${{d.undone_schedules}}건`;
  document.getElementById('meta-staff').value=d.staff_count;
  document.getElementById('meta-prev').checked=Boolean(d.prev_eval_pass);
  document.getElementById('meta-out').textContent=`면담 표본: ${{d.interview_sample}}명`+(d.prev_eval_pass?' (전산연계 경감 적용)':'');
  renderEval(); renderSched(); renderBen(); renderStaff();
}}
function renderEval(){{
  const onlyZero=document.getElementById('flt-zero').checked;
  const rows=(STATE.eval_indicators||[]).filter(x=>!onlyZero||x.zero_risk);
  document.getElementById('eval-rows').innerHTML=rows.map(x=>`<tr><td>${{x.no}}</td><td>${{esc(x.area)}}</td><td>${{esc(x.title)}}</td><td>${{x.pts}}</td><td>${{x.zero_risk?'<span class="pill-warn">⚠️ 위험</span>':'-'}}</td><td><select onchange="updEval(${{x.no}},this.value)"><option ${{x.status==='미점검'?'selected':''}}>미점검</option><option ${{x.status==='충족'?'selected':''}}>충족</option><option ${{x.status==='누락(0점위험)'?'selected':''}}>누락(0점위험)</option></select></td></tr>`).join('');
}}
function renderSched(){{
  document.getElementById('sched-rows').innerHTML=(STATE.schedules||[]).map(s=>`<tr><td>${{esc(s.code)}}</td><td>${{esc(s.cycle)}}</td><td>${{esc(s.title)}}</td><td class="${{s.done?'pill-ok':'pill-warn'}}">${{s.done?'✅ 완료':'⏳ 미완료'}}</td><td>${{esc(s.done_date||'-')}}</td><td><button type="button" onclick="togSched('${{esc(s.code)}}')">완료체크</button></td></tr>`).join('');
}}
function renderBen(){{
  const fList=STATE.retention_5_forms||[];
  document.getElementById('ben-box').innerHTML='<table><tr><th>성명</th><th>등급</th><th>상태/폐기예정</th><th>5년보존 5종</th><th>관리</th></tr>'+(STATE.beneficiaries||[]).map(b=>{{
    const chk=fList.map(fn=>`<label style="margin-right:6px;font-size:11px"><input type="checkbox" ${{b.forms&&b.forms[fn]?'checked':''}} onchange="togForm(${{b.id}},'${{esc(fn)}}')">${{esc(fn.slice(0,4))}}</label>`).join('');
    const stTxt=b.status==='종결'?`종결(폐기:${{esc(b.dispose_due_date)}})`:`이용중(${{esc(b.start_date)}})`;
    return `<tr><td><b>${{esc(b.name)}}</b></td><td>${{esc(b.grade)}}</td><td>${{stTxt}}</td><td>${{chk}}</td><td>${{b.status==='이용중'?`<button type="button" class="danger" onclick="endBen(${{b.id}})">종결</button>`:'-'}}</td></tr>`;
  }}).join('')+'</table>';
}}
function renderStaff(){{
  document.getElementById('staff-box').innerHTML='<table><tr><th>성명</th><th>상태/배정</th><th>근속/처우수당</th><th>보수교육</th></tr>'+(STATE.staff||[]).map(s=>`<tr><td>${{esc(s.name)}}</td><td>${{esc(s.status)}}(${{s.assigned_count}})</td><td>${{s.years_service||0}}년 / ${{s.total_allowance==null?'수당표 미확인':Number(s.total_allowance).toLocaleString()+'원'}}</td><td class="${{s.edu_due?'pill-warn':''}}">${{s.edu_due?'대상':'비대상'}}</td></tr>`).join('')+'</table>';
  document.getElementById('audit-box').innerHTML='<table><tr><th>시각</th><th>행동</th><th>상세(비식별)</th></tr>'+(STATE.audit_logs||[]).map(a=>`<tr><td>${{esc(a.created_at)}}</td><td>${{esc(a.action)}}</td><td>${{esc(a.detail)}}</td></tr>`).join('')+'</table>';
}}
document.getElementById('c-date').value=new Date(Date.now()+32400000).toISOString().slice(0,10);
const serviceDay=document.getElementById('c-date');
let serial=0;
async function showCoverage(){{
 const date=serviceDay.value, out=document.getElementById('rate-coverage');
 const token=++serial;
 document.getElementById('fee-out').textContent='';
 out.textContent='제공일 확인 중';
 if(!date){{out.textContent='제공일을 입력하세요.';return;}}
 try{{
  const d=await apiJson('/api/m3/rate-status?day='+encodeURIComponent(date));
  if(token===serial)out.textContent=d.rate.message;
 }}catch(e){{if(token===serial)out.textContent='수가표 확인 실패 · 모듈 6에서 확인하세요.';}}
}}
serviceDay.addEventListener('change',showCoverage);
window.addEventListener('focus',()=>{{if(document.getElementById('fee-out').textContent==='')showCoverage();}});
showCoverage();
async function calcFee(){{const requested=serviceDay.value;try{{if(!document.getElementById('c-date').value)throw Error('제공일을 입력하세요.');const d=await apiJson('/api/m3/calc',{{method:'POST',headers:hdr(),body:JSON.stringify({{service_date:document.getElementById('c-date').value,grade:document.getElementById('c-grade').value,service_type:document.getElementById('c-svc').value,minutes:Number(document.getElementById('c-min').value),sessions:Number(document.getElementById('c-cnt').value),copay_type:document.getElementById('c-rate').value,extra_rate_pct:Number(document.getElementById('c-ext').value||0),severe_add:document.getElementById('c-sev').checked,bath_workers:Number(document.getElementById('c-bw').value||2)}})}});if(requested!==serviceDay.value)return;const sevTxt=d.severe_unit_add>0?`중증가산 회당 ${{Number(d.severe_unit_add).toLocaleString()}}원(총 ${{Number(d.severe_total||0).toLocaleString()}}원·한도제외·본인부담 0원)`:'중증가산 0원';document.getElementById('fee-out').textContent=`[${{d.year}}년 · ${{d.grade}} · ${{d.service}} ${{d.sessions}}회] 월한도 ${{d.monthly_limit.toLocaleString()}}원 | 총수가 ${{d.total_fee.toLocaleString()}}원(${{sevTxt}}) | 공단 ${{d.nhis_pay.toLocaleString()}}원 | 본인부담 ${{d.copay.toLocaleString()}}원 (초과 ${{d.excess.toLocaleString()}}원)`+' · 적용 부담률 '+d.copay_percent+'%'+(d.note?' | '+d.note:'');}}catch(e){{if(requested===serviceDay.value)document.getElementById('fee-out').textContent=e.message;}}}}
async function chkDate(){{const d=await apiJson('/api/m3/check_dates',{{method:'POST',headers:hdr(),body:JSON.stringify({{assess:document.getElementById('d-1').value,plan:document.getElementById('d-2').value,confirm:document.getElementById('d-3').value,notify:document.getElementById('d-4').value,start:document.getElementById('d-5').value,nar:document.getElementById('chk-nar').checked,cist:document.getElementById('chk-cist').checked,chg:document.getElementById('chk-chg').checked}})}});document.getElementById('date-out').textContent=d.message;toast(d.message);loadState();}}
async function updEval(no,st){{const d=await apiJson('/api/m3/eval_update',{{method:'POST',headers:hdr(),body:JSON.stringify({{no,status:st}})}});toast(d.message);loadState();}}
async function togSched(code){{const d=await apiJson('/api/m3/sched_toggle',{{method:'POST',headers:hdr(),body:JSON.stringify({{code}})}});toast(d.message);loadState();}}
async function saveMeta(){{const d=await apiJson('/api/m3/eval_meta',{{method:'POST',headers:hdr(),body:JSON.stringify({{staff_count:Number(document.getElementById('meta-staff').value||12),prev_eval_pass:document.getElementById('meta-prev').checked}})}});toast(d.message);loadState();}}
async function addBen(){{const d=await apiJson('/api/m3/ben_add',{{method:'POST',headers:hdr(),body:JSON.stringify({{name:document.getElementById('b-name').value,grade:document.getElementById('b-grade').value,start_date:document.getElementById('b-date').value}})}});toast(d.message);document.getElementById('b-name').value='';loadState();}}
async function endBen(id){{const d=await apiJson('/api/m3/ben_end',{{method:'POST',headers:hdr(),body:JSON.stringify({{id}})}});toast(d.message);loadState();}}
async function togForm(id,form_name){{await apiJson('/api/m3/ben_form',{{method:'POST',headers:hdr(),body:JSON.stringify({{id,form_name}})}});loadState();}}
async function addStaff(){{const d=await apiJson('/api/m3/staff_add',{{method:'POST',headers:hdr(),body:JSON.stringify({{name:document.getElementById('s-name').value,status:document.getElementById('s-st').value,years_service:Number(document.getElementById('s-yrs').value||0),birth_year:Number(document.getElementById('s-by').value||1970),senior_edu:document.getElementById('s-sedu').checked,rural_area:document.getElementById('s-rur').checked}})}});toast(d.message);document.getElementById('s-name').value='';loadState();}}
async function assignSub(){{try{{const d=await apiJson('/api/m3/sub_assign',{{method:'POST',headers:hdr(),body:JSON.stringify({{reason:'긴급 결원 대직'}})}});toast(d.message);loadState();}}catch(e){{toast(e.message);}}}}
async function askNl(){{const q=document.getElementById('nl-q').value.trim();if(!q)return;const d=await apiJson('/api/m3/nl',{{method:'POST',headers:hdr(),body:JSON.stringify({{cmd:q}})}});document.getElementById('nl-out').textContent=d.reply;}}
loadState();
</script></body></html>"""


class M3Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        return

    def _reply(self, code: int, body, ctype: str):
        raw = body if isinstance(body, bytes) else str(body).encode("utf-8")
        self.send_response(code)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Type", f"{ctype}; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _json(self, code: int, obj: dict, cookie: str = ""):
        raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Cache-Control", "no-store")
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if not core.check_localhost_request(self):
            return self._json(403, {"ok": False, "error": "127.0.0.1 전용"})
        p = urlsplit(self.path).path
        if p == "/":
            page = core.inject_help_and_tip(HTML_M3, "모듈 3 · 재가요양센터 제공일별 통합관리", [
                "제공일을 선택하세요. 미확정 연도 계산은 차단됩니다.",
                "평가·일정·서식은 2026년 예시입니다. 2027년 지표와 서식 변경 여부는 공식 자료에서 확인하세요.",
                "요양보호사 처우개선(선임수당·장기근속장려금·취약지역)과 격년제 보수교육 대상 판별을 함께 제공합니다.",
                "수급자 종결 1년 후 폐기예정일 자동 산출, 10년 감사 이력 보관, 긴급 대직 매칭 및 자연어 명령창을 지원합니다.",
            ])
            return self._reply(200, page, "text/html")
        if p == "/api/m3/rate-status":
            day=parse_qs(urlsplit(self.path).query).get("day",[""])[0]
            return self._json(200, {"ok":True,"rate":rates.coverage(day or None)})
        if p == "/api/m3/state":
            return self._json(200, get_care_state())
        return self._json(404, {"ok": False, "error": "경로 없음"})

    def do_POST(self):
        if not core.check_localhost_request(self):
            return self._json(403, {"ok": False, "error": "127.0.0.1 전용"})
        p = urlsplit(self.path).path
        try:
            body = core.read_json_body(self)
            if p == "/api/shutdown":
                self._json(200, {"ok": True})
                if SERVER_REF["server"]:
                    threading.Thread(target=SERVER_REF["server"].shutdown, daemon=True).start()
                return
            if p == "/api/m3/calc":
                return self._json(200, calculate_care_fee(
                    body.get("grade", "4등급"),
                    body.get("service_type", "방문요양"),
                    int(body.get("minutes") or 180),
                    int(body.get("sessions") or 20),
                    body.get("copay_type", "일반(15%)"),
                    float(body.get("extra_rate_pct") or 0.0),
                    bool(body.get("severe_add", False)),
                    int(body.get("bath_workers") or 2),
                    body.get("year"), body.get("service_date"),
                ))
            if p == "/api/m3/check_dates":
                return self._json(200, validate_legal_dates(
                    body.get("assess", ""),
                    body.get("plan", ""),
                    body.get("confirm", ""),
                    body.get("notify", ""),
                    body.get("start", ""),
                    bool(body.get("nar", True)),
                    bool(body.get("cist", True)),
                    bool(body.get("chg", True)),
                ))
            if p == "/api/m3/eval_update":
                return self._json(200, update_eval_item(int(body.get("no") or 1), body.get("status", "미점검")))
            if p == "/api/m3/sched_toggle":
                return self._json(200, toggle_schedule(body.get("code", "")))
            if p == "/api/m3/eval_meta":
                return self._json(200, save_eval_meta(int(body.get("staff_count") or 12), bool(body.get("prev_eval_pass"))))
            if p == "/api/m3/ben_add":
                r = add_beneficiary(body.get("name", ""), body.get("grade", "4등급"), body.get("start_date", ""))
                return self._json(200 if r.get("ok") else 400, r)
            if p == "/api/m3/ben_end":
                r = end_beneficiary(int(body.get("id") or 0), body.get("end_date", ""))
                return self._json(200 if r.get("ok") else 400, r)
            if p == "/api/m3/ben_form":
                return self._json(200, toggle_ben_form(int(body.get("id") or 0), body.get("form_name", "")))
            if p == "/api/m3/staff_add":
                r = add_staff(
                    body.get("name", ""),
                    body.get("status", "대직가능"),
                    float(body.get("years_service") or 0.0),
                    int(body.get("birth_year") or 1970),
                    bool(body.get("senior_edu", False)),
                    bool(body.get("rural_area", False)),
                    int(body.get("monthly_hours") or 60),
                )
                return self._json(200 if r.get("ok") else 400, r)
            if p == "/api/m3/sub_assign":
                r = assign_emergency_sub(body.get("reason", "결원 긴급 대직"))
                return self._json(200 if r.get("ok") else 400, r)
            if p == "/api/m3/nl":
                return self._json(200, run_nl_care(body.get("cmd", "")))
            return self._json(404, {"ok": False, "error": "지원하지 않는 API"})
        except Exception as e:
            return self._json(500, {"ok": False, "error": str(e)})


def main() -> None:
    ap = argparse.ArgumentParser(description="늘봄 모듈 3")
    ap.add_argument("--port", type=int, default=DEFAULT_PORT)
    ap.add_argument("--lan", action="store_true")
    args, _ = ap.parse_known_args()
    if args.lan:
        os.environ["NK_LAN_MODE"] = "1"
    _init_db()
    bind_h = core.get_bind_host()
    srv = ThreadingHTTPServer((bind_h, args.port), M3Handler)
    SERVER_REF["server"] = srv
    print(f"늘봄 M3 v{M3_VERSION} listening on {bind_h or 'ALL'}:{args.port}")
    srv.serve_forever()


if __name__ == "__main__":
    main()
