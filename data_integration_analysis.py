import pandas as pd
import numpy as np
from datetime import datetime, timedelta

print("=" * 80)
print("데이터 통합 전략 분석")
print("=" * 80)

# 1. 각 데이터셋의 시간 해상도 확인
print("\n[1] 각 데이터셋의 시간 해상도와 특징")
print("-" * 80)

# trck.csv - 일별 데이터
trck = pd.read_csv('trck.csv')
trck['date'] = pd.to_datetime(trck['DAY'], format='%m/%d/%Y')
print(f"✓ trck.csv (일별 추적)")
print(f"  - 행 수: {len(trck)}")
print(f"  - 시간 해상도: 1일")
print(f"  - 기간: {trck['date'].min()} ~ {trck['date'].max()}")
print(f"  - 데이터: 체중, 식사시간, 주관적 측정")

# sleep.csv - 일별 데이터
sleep_data = pd.read_csv('sleep.csv')
sleep_data['date'] = pd.to_datetime(sleep_data['summary_date'])
print(f"\n✓ sleep.csv (일별)")
print(f"  - 행 수: {len(sleep_data)}")
print(f"  - 시간 해상도: 1일 (밤)")
print(f"  - 기간: {sleep_data['date'].min()} ~ {sleep_data['date'].max()}")
print(f"  - 데이터: 수면 단계, 심박수")

# meals.csv - 식사별 데이터 (하루에 여러 개)
meals = pd.read_csv('meals.csv')
print(f"\n✓ meals.csv (식사 이벤트)")
print(f"  - 행 수: {len(meals)}")
print(f"  - 시간 해상도: 식사 단위 (하루 1~N개)")
print(f"  - 컬럼 예시: {list(meals.columns[:5])}")
if 'Time' in meals.columns:
    print(f"  - Time 컬럼 샘플: {meals['Time'].head(3).tolist()}")

# exercise.csv - 운동별 데이터
exercise = pd.read_csv('exercise.csv')
print(f"\n✓ exercise.csv (운동 이벤트)")
print(f"  - 행 수: {len(exercise)}")
print(f"  - 시간 해상도: 운동 단위")
print(f"  - 컬럼 예시: {list(exercise.columns[:5])}")

# glucose.csv - 연속 측정 (15분마다)
glucose = pd.read_csv('glucose.csv')
print(f"\n✓ glucose.csv (연속 측정)")
print(f"  - 행 수: {len(glucose)}")
print(f"  - 시간 해상도: 약 15분마다")
if 'Device Timestamp' in glucose.columns:
    glucose['timestamp'] = pd.to_datetime(glucose['Device Timestamp'], errors='coerce')
    time_diffs = glucose['timestamp'].diff().dt.total_seconds() / 60
    print(f"  - 평균 측정 간격: {time_diffs.median():.1f}분")
    print(f"  - 기간: {glucose['timestamp'].min()} ~ {glucose['timestamp'].max()}")

# gk.csv - 손가락 채혈 (불규칙)
gk = pd.read_csv('gk.csv')
print(f"\n✓ gk.csv (수동 측정)")
print(f"  - 행 수: {len(gk)}")
print(f"  - 시간 해상도: 불규칙 (수동)")
print(f"  - 컬럼 예시: {list(gk.columns[:5])}")

# hbts.csv - 일별 습관
hbts = pd.read_csv('hbts.csv')
print(f"\n✓ hbts.csv (일별 습관)")
print(f"  - 행 수: {len(hbts)}")
print(f"  - 시간 해상도: 1일")

print("\n" + "=" * 80)
print("[2] 데이터 통합 전략 옵션")
print("=" * 80)

print("""
┌─────────────────────────────────────────────────────────────────────────┐
│ 옵션 1: 일별(Daily) 통합 - 전통적인 접근                                │
├─────────────────────────────────────────────────────────────────────────┤
│ 기준: 날짜 (하루 단위)                                                   │
│                                                                         │
│ 통합 방법:                                                              │
│  - trck, sleep, hbts, readiness, supps → 날짜로 직접 병합               │
│  - meals → 일별 집계 (총 칼로리, 식사 횟수 등)                          │
│  - exercise → 일별 집계 (총 운동시간, 평균 강도 등)                      │
│  - glucose → 일별 집계 (평균, 최소, 최대, 표준편차, 변화량 등)           │
│  - gk → 날짜별 병합 (없는 날은 NaN)                                      │
│                                                                         │
│ 장점:                                                                   │
│  ✓ 간단하고 직관적                                                      │
│  ✓ 모든 데이터를 하나의 테이블로 통합                                    │
│  ✓ 일별 트렌드 분석에 최적                                               │
│  ✓ 78행 데이터 → 회귀분석, Random Forest 가능                           │
│                                                                         │
│ 단점:                                                                   │
│  ✗ 시간 정보 손실 (식사 타이밍, 혈당 변화 패턴 등)                       │
│  ✗ 연속 혈당 데이터 7,723개 → 78개로 축소됨                             │
│                                                                         │
│ 사용 사례:                                                              │
│  - "단식이 체중/수면/심박수에 미치는 영향"                                │
│  - "일별 생산성과 에너지 레벨 예측"                                       │
│  - "습관과 건강 지표 상관관계"                                           │
└─────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────┐
│ 옵션 2: 시계열(Time-series) 통합 - 이벤트 기반                          │
├─────────────────────────────────────────────────────────────────────────┤
│ 기준: 연속 혈당 측정 시점 (15분마다)                                     │
│                                                                         │
│ 통합 방법:                                                              │
│  - glucose (7,723행)를 베이스로 사용                                     │
│  - 각 glucose 측정 시점마다 다음을 feature로 추가:                       │
│    * 가장 최근 식사까지의 시간 (forward fill)                            │
│    * 가장 최근 운동까지의 시간                                           │
│    * 당일 체중 (forward fill)                                           │
│    * 당일 수면 데이터                                                    │
│    * 단식 여부 (boolean)                                                │
│    * 시간대 (아침/점심/저녁/밤)                                          │
│                                                                         │
│ 장점:                                                                   │
│  ✓ 7,723개 학습 샘플 확보!                                              │
│  ✓ 시간 정보 보존 → 식후 혈당 반응 패턴 학습 가능                        │
│  ✓ LSTM, GRU 같은 시계열 모델 활용 가능                                  │
│  ✓ 실시간 혈당 예측 모델 구축 가능                                       │
│                                                                         │
│ 단점:                                                                   │
│  ✗ Feature engineering 복잡함                                           │
│  ✗ 결측치 처리 필요 (glucose 센서 미착용 기간)                           │
│  ✗ 혈당 이외의 목표 변수는 예측 어려움                                    │
│                                                                         │
│ 사용 사례:                                                              │
│  - "식사 후 혈당 변화 예측"                                              │
│  - "운동이 혈당에 미치는 영향 분석"                                       │
│  - "단식 중 혈당 안정성 분석"                                            │
│  - "개인화된 식단 추천 (혈당 스파이크 최소화)"                            │
└─────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────┐
│ 옵션 3: 하이브리드 접근 - 목적별 통합                                    │
├─────────────────────────────────────────────────────────────────────────┤
│ 여러 개의 데이터셋 생성 (연구 질문에 따라)                               │
│                                                                         │
│ Dataset A: 일별 건강 지표 (78행)                                         │
│  - 목표: 단식 효과, 습관-건강 상관관계                                   │
│  - 통합: 날짜 기준                                                       │
│                                                                         │
│ Dataset B: 혈당 시계열 (7,723행)                                         │
│  - 목표: 혈당 예측, 식후 반응 분석                                       │
│  - 통합: glucose를 베이스로 이벤트 추가                                  │
│                                                                         │
│ Dataset C: 식사 이벤트 (134행)                                           │
│  - 목표: 식단-혈당 관계, 영양소 분석                                     │
│  - 통합: 식사별 데이터 + 해당 시간 혈당 변화                              │
│                                                                         │
│ 장점:                                                                   │
│  ✓ 각 연구 질문에 최적화된 데이터셋                                      │
│  ✓ 데이터 손실 최소화                                                    │
│  ✓ 유연성 높음                                                          │
│                                                                         │
│ 단점:                                                                   │
│  ✗ 관리할 데이터셋이 여러 개                                             │
│  ✗ 코드 복잡도 증가                                                      │
└─────────────────────────────────────────────────────────────────────────┘
""")

print("=" * 80)
print("[3] 추천: 하이브리드 접근")
print("=" * 80)

print("""
연구 질문에 따라 다른 통합 전략을 사용하는 것을 추천합니다:

📊 질문 1: "단식이 전반적인 건강에 미치는 영향은?"
   → 옵션 1 (일별 통합) 사용
   → 체중, 수면, 심박수, 주관적 측정 등 비교

🩸 질문 2: "식사가 혈당에 미치는 영향은?"
   → 옵션 2 (시계열 통합) 사용
   → 연속 혈당 데이터 7,723개 활용
   → 식사 이벤트를 feature로 추가

🍽️ 질문 3: "어떤 음식이 혈당 스파이크를 유발하나?"
   → 옵션 3 (식사 이벤트 중심)
   → 각 식사 전후 혈당 변화 추출

💡 핵심: 하나로 통합하지 말고, 연구 목적에 맞게 여러 view를 만드세요!
""")

print("\n[4] 각 접근법의 샘플 코드 생성할까요?")
print("   1) 일별 통합 데이터셋 생성")
print("   2) 시계열 통합 데이터셋 생성")
print("   3) 하이브리드 (모두 생성)")
