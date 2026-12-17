# -*- coding: utf-8 -*-
"""기록 CSV 를 읽어 분류별로 묶어 보는 프로그램.

실행
    python3 main.py

주의
    이 코드는 어딘가 고장나 있습니다. 어디가 왜 고장났는지 찾는 것이
    13주차의 첫 번째 일입니다. 고치기 전에 「명세」부터 복원하세요.
"""
import csv
from datetime import date
import os

import config


def 읽기(경로):
    """CSV 파일을 읽어 사전 목록으로 돌려준다."""
    행들 = []
    with open(경로, encoding="utf-8") as f:
        for 행 in csv.DictReader(f):
            행들.append(행)
    return 행들


def 시간_변환(원값):
    """정수 문자열 또는 'HH:MM~HH:MM' 시간 구간을 시간(숫자)으로 바꾼다."""
    문자열 = 원값.strip()
    if "~" in 문자열:
        부분 = 문자열.split("~")
        if len(부분) != 2:
            raise ValueError("잘못된 시간 구간 형식")
        시작시, 시작분 = map(int, 부분[0].strip().split(":"))
        종료시, 종료분 = map(int, 부분[1].strip().split(":"))
        if not (0 <= 시작시 <= 23 and 0 <= 시작분 <= 59):
            raise ValueError("잘못된 시작 시각")
        if not (0 <= 종료시 <= 23 and 0 <= 종료분 <= 59):
            raise ValueError("잘못된 종료 시각")
        차이분 = (종료시 * 60 + 종료분) - (시작시 * 60 + 시작분)
        if 차이분 < 0:
            차이분 += 24 * 60
        return 차이분 // 60 if 차이분 % 60 == 0 else 차이분 / 60
    return int(문자열)


def 정제(행들, 설정):
    """쓸 수 없는 행을 걸러 내고 (날짜, 분류, 수치) 목록으로 바꾼다."""
    남김 = []
    버림 = {"수치가 비어 있음": 0, "숫자가 아님": 0, "범위 밖": 0}

    for 행 in 행들:
        분류 = 행[설정["분류열"]]
        원값 = 행[설정["수치열"]]

        if 원값 is None or 원값.strip() == "":
            버림["수치가 비어 있음"] += 1
            continue

        try:
            값 = 시간_변환(원값)
        except ValueError:
            버림["숫자가 아님"] += 1
            continue

        if 값 < 0 or 값 > 설정["최댓값"]:
            버림["범위 밖"] += 1
            continue

        남김.append((행[설정["날짜열"]], 분류, 값))

    return 남김, 버림


def 묶기(남김, 방식):
    """(날짜, 분류, 값) 목록을 분류별로 묶어 합계 · 건수 · 최댓값 사전을 만든다."""
    결과 = {}
    for _, 분류, 값 in 남김:
        if 방식 == "합계":
            결과[분류] = 결과.get(분류, 0) + 값
        elif 방식 == "건수":
            결과[분류] = 결과.get(분류, 0) + 1
        elif 방식 == "최댓값":
            if 분류 not in 결과 or 값 > 결과[분류]:
                결과[분류] = 값
        else:
            raise ValueError("지원하지 않는 집계 방식: %s" % 방식)
    return 결과


def 표_출력(제목, 결과, 단위):
    """분류별 집계 사전을 값이 큰 순서대로 정렬해 화면에 출력한다."""
    print()
    print("[%s]" % 제목)
    for 분류 in sorted(결과, key=lambda k: -결과[k]):
        print("  %-12s %10s %s" % (분류, format(결과[분류], ","), 단위))


def 분석하고_출력하기(남김, 설정):
    """분류별 합계 · 건수 · 최댓값과 전체 평균을 화면에 찍는다."""
    단위 = 설정["단위"]

    표_출력("분류별 합계", 묶기(남김, "합계"), 단위)
    표_출력("분류별 건수", 묶기(남김, "건수"), "건")
    표_출력("분류별 최댓값", 묶기(남김, "최댓값"), 단위)

    print()
    if len(남김) > 0:
        전체합 = sum(값 for _, _, 값 in 남김)
        print("전체 평균: %.1f %s" % (전체합 / len(남김), 단위))
    else:
        print("전체 평균: 분석할 행이 없습니다")


def 기간별_비교(남김, 단위_구분="월별"):
    """(날짜, 분류, 값) 목록을 월별(YYYY-MM) 또는 주별(YYYY-Www)로 묶어 비교 사전을 만든다."""
    비교 = {}
    for 날짜문자열, 분류, 값 in 남김:
        날짜객체 = date.fromisoformat(날짜문자열.strip())
        if 단위_구분 == "월별":
            기간 = 날짜객체.strftime("%Y-%m")
        elif 단위_구분 == "주별":
            연도, 주차, _ = 날짜객체.isocalendar()
            기간 = "%04d-W%02d" % (연도, 주차)
        else:
            raise ValueError("지원하지 않는 기간 구분: %s" % 단위_구분)

        if 기간 not in 비교:
            비교[기간] = {"합계": 0, "건수": 0, "분류별": {}}
        비교[기간]["합계"] += 값
        비교[기간]["건수"] += 1
        비교[기간]["분류별"][분류] = 비교[기간]["분류별"].get(분류, 0) + 값

    return dict(sorted(비교.items()))


def 기간별_비교표_출력(남김, 설정):
    """월별 · 주별 비교표를 화면에 출력한다."""
    단위 = 설정["단위"]
    for 단위_구분 in ("월별", "주별"):
        비교 = 기간별_비교(남김, 단위_구분)
        print()
        print("[%s 비교표]" % 단위_구분)
        if not 비교:
            print("  비교할 데이터가 없습니다")
            continue
        for 기간, 정보 in 비교.items():
            평균 = 정보["합계"] / 정보["건수"]
            세부 = ", ".join(
                "%s %s%s" % (k, format(v, ","), 단위)
                for k, v in sorted(정보["분류별"].items())
            )
            print(
                "  %-8s  %3d건  합계 %6s %s  평균 %4.1f %s  (%s)"
                % (
                    기간,
                    정보["건수"],
                    format(정보["합계"], ","),
                    단위,
                    평균,
                    단위,
                    세부,
                )
            )


def _한글_폰트_선택(font_manager):
    """운영체제에 설치된 한글 폰트 중 사용 가능한 첫 번째 폰트 이름을 반환한다."""
    후보 = ("AppleGothic", "Malgun Gothic", "NanumGothic", "Noto Sans CJK KR")
    설치됨 = {f.name for f in font_manager.fontManager.ttflist}
    for 이름 in 후보:
        if 이름 in 설치됨:
            return 이름
    return None


def 그래프_저장(남김, 설정, 저장경로=None):
    """분류별 합계를 막대그래프 PNG 이미지로 저장하고 경로를 돌려준다."""
    if not 남김:
        print("\n[그래프 저장] 분석할 행이 없어 그래프를 만들지 않았습니다.")
        return None

    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from matplotlib import font_manager
    except ModuleNotFoundError:
        print(
            "\n[그래프 저장] matplotlib 이 설치되어 있지 않습니다. "
            "`pip install -r requirements.txt` 후 다시 실행하세요."
        )
        return None

    폰트 = _한글_폰트_선택(font_manager)
    if 폰트:
        plt.rcParams["font.family"] = 폰트
    plt.rcParams["axes.unicode_minus"] = False

    합계 = 묶기(남김, "합계")
    분류목록 = sorted(합계, key=lambda k: -합계[k])
    값목록 = [합계[k] for k in 분류목록]
    단위 = 설정["단위"]

    if 저장경로 is None:
        저장경로 = os.path.join("output", "%s_분류별_합계.png" % 설정["이름"])
    폴더 = os.path.dirname(저장경로)
    if 폴더:
        os.makedirs(폴더, exist_ok=True)

    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    색상 = ["#3B82F6", "#F59E0B", "#10B981", "#EF4444", "#8B5CF6"]
    막대들 = ax.bar(분류목록, 값목록, color=색상[: len(분류목록)], width=0.52)

    ax.set_title("%s 분류별 합계 (%s)" % (설정["이름"], 단위), fontsize=13, pad=12)
    ax.set_ylabel("합계 (%s)" % 단위)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.set_axisbelow(True)
    ax.set_ylim(0, max(값목록) * 1.18)

    for 막대, 값 in zip(막대들, 값목록):
        ax.text(
            막대.get_x() + 막대.get_width() / 2,
            값 + max(값목록) * 0.025,
            "%s %s" % (format(값, ","), 단위),
            ha="center",
            va="bottom",
            fontsize=10,
        )

    fig.tight_layout()
    fig.savefig(저장경로, dpi=150)
    plt.close(fig)
    print("\n[그래프 저장 완료] %s" % 저장경로)
    return 저장경로


def main():
    설정 = config.설정()
    print("=== %s 분석 ===" % 설정["이름"])

    행들 = 읽기(설정["파일"])
    print("읽은 행 수: %d" % len(행들))

    남김, 버림 = 정제(행들, 설정)
    print("분석할 행 수: %d" % len(남김))
    print("버린 행 수: %d  (%s)" % (
        sum(버림.values()),
        " · ".join("%s %d" % (k, v) for k, v in 버림.items())))

    분석하고_출력하기(남김, 설정)
    기간별_비교표_출력(남김, 설정)
    그래프_저장(남김, 설정)


if __name__ == "__main__":
    main()
