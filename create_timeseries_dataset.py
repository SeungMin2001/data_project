import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

print("=" * 80)
print("시계열 통합 데이터셋 생성 (혈당 예측용)")
print("=" * 80)

# 1. 데이터 로드
print("\n[1] 데이터 로드 중...")
glucose = pd.read_csv('glucose.csv')
meals = pd.read_csv('meals.csv')
exercise = pd.read_csv('exercise.csv')
trck = pd.read_csv('trck.csv')
sleep_data = pd.read_csv('sleep.csv')
gk = pd.read_csv('gk.csv')

print(f"✓ glucose: {len(glucose)} rows")
print(f"✓ meals: {len(meals)} rows")
print(f"✓ exercise: {len(exercise)} rows")
print(f"✓ trck: {len(trck)} rows")
print(f"✓ sleep: {len(sleep_data)} rows")

# 2. 타임스탬프 파싱
print("\n[2] 타임스탬프 파싱 중...")

# Glucose timestamp
glucose['timestamp'] = pd.to_datetime(glucose['Device Timestamp'], errors='coerce')
glucose = glucose.dropna(subset=['timestamp'])
glucose = glucose.sort_values('timestamp').reset_index(drop=True)

print(f"✓ 전체 glucose 데이터: {len(glucose)} rows")
print(f"  기간: {glucose['timestamp'].min()} ~ {glucose['timestamp'].max()}")

# 연구 기간 확인
trck_start = pd.to_datetime('2020-03-01')
trck_end = pd.to_datetime('2020-06-01')
research_period = glucose[(glucose['timestamp'] >= trck_start) &
                          (glucose['timestamp'] <= trck_end)]
print(f"  연구 기간 (2020-03-01 ~ 2020-06-01): {len(research_period)} rows")

# 전체 데이터 사용 (필터링 하지 않음)

# Meals timestamp
meals['timestamp'] = pd.to_datetime(meals['Time'], errors='coerce')
meals = meals.dropna(subset=['timestamp'])
meals = meals.sort_values('timestamp').reset_index(drop=True)
print(f"✓ meals with timestamp: {len(meals)} rows")

# Exercise timestamp
exercise['timestamp'] = pd.to_datetime(exercise['day time'], errors='coerce')
exercise = exercise.dropna(subset=['timestamp'])
exercise = exercise.sort_values('timestamp').reset_index(drop=True)
print(f"✓ exercise with timestamp: {len(exercise)} rows")

# Daily data
trck['date'] = pd.to_datetime(trck['DAY'], format='%m/%d/%Y')
trck['is_fasting'] = trck['TAGS'].fillna('').str.contains('fast')
sleep_data['date'] = pd.to_datetime(sleep_data['summary_date'])

# 3. Glucose 데이터를 베이스로 시작
print("\n[3] Feature Engineering 중...")

df = glucose[['timestamp', 'Historic Glucose mmol/L']].copy()
df = df.rename(columns={'Historic Glucose mmol/L': 'glucose'})
df = df.dropna(subset=['glucose'])

print(f"✓ 베이스 데이터: {len(df)} rows")

# 날짜 추출
df['date'] = df['timestamp'].dt.date
df['date'] = pd.to_datetime(df['date'])

# 4. 시간 관련 feature
print("\n[4] 시간 관련 feature 추가...")
df['hour'] = df['timestamp'].dt.hour
df['minute'] = df['timestamp'].dt.minute
df['day_of_week'] = df['timestamp'].dt.dayofweek
df['is_weekend'] = df['day_of_week'].isin([5, 6]).astype(int)

# 시간대 분류
def get_time_of_day(hour):
    if 5 <= hour < 12:
        return 'morning'
    elif 12 <= hour < 17:
        return 'afternoon'
    elif 17 <= hour < 22:
        return 'evening'
    else:
        return 'night'

df['time_of_day'] = df['hour'].apply(get_time_of_day)

# 5. 식사 관련 feature
print("\n[5] 식사 관련 feature 추가...")

# 각 glucose 측정 시점에 대해 가장 최근 식사 찾기
df['hours_since_last_meal'] = np.nan
df['minutes_since_last_meal'] = np.nan

for idx, row in df.iterrows():
    current_time = row['timestamp']

    # 현재 시점 이전의 식사 찾기
    past_meals = meals[meals['timestamp'] <= current_time]

    if len(past_meals) > 0:
        last_meal_time = past_meals['timestamp'].max()
        time_diff = (current_time - last_meal_time).total_seconds() / 3600  # hours
        df.at[idx, 'hours_since_last_meal'] = time_diff
        df.at[idx, 'minutes_since_last_meal'] = time_diff * 60

    if idx % 1000 == 0:
        print(f"  처리 중: {idx}/{len(df)} ({idx/len(df)*100:.1f}%)")

print("✓ 식사 feature 완료")

# 6. 운동 관련 feature
print("\n[6] 운동 관련 feature 추가...")

df['hours_since_last_exercise'] = np.nan

for idx, row in df.iterrows():
    current_time = row['timestamp']

    # 현재 시점 이전의 운동 찾기
    past_exercises = exercise[exercise['timestamp'] <= current_time]

    if len(past_exercises) > 0:
        last_exercise_time = past_exercises['timestamp'].max()
        time_diff = (current_time - last_exercise_time).total_seconds() / 3600  # hours
        df.at[idx, 'hours_since_last_exercise'] = time_diff

    if idx % 1000 == 0:
        print(f"  처리 중: {idx}/{len(df)} ({idx/len(df)*100:.1f}%)")

print("✓ 운동 feature 완료")

# 7. 일별 데이터 병합
print("\n[7] 일별 데이터 병합 중...")

# 체중
df = df.merge(trck[['date', 'WEIGHT (kg)', 'is_fasting']], on='date', how='left')

# 수면 데이터
sleep_cols = ['date', 'total', 'deep', 'rem', 'hr_average', 'rmssd']
df = df.merge(sleep_data[sleep_cols], on='date', how='left')

# 수면 시간을 시간 단위로 변환
df['sleep_hours'] = df['total'] / 3600
df['deep_sleep_hours'] = df['deep'] / 3600
df['rem_sleep_hours'] = df['rem'] / 3600

print("✓ 일별 데이터 병합 완료")

# 8. Lag features (이전 혈당 값들)
print("\n[8] Lag features 생성 중...")

# 과거 혈당 값들
df['glucose_lag_1'] = df['glucose'].shift(1)  # 15분 전
df['glucose_lag_4'] = df['glucose'].shift(4)  # 1시간 전
df['glucose_lag_8'] = df['glucose'].shift(8)  # 2시간 전

# 혈당 변화율
df['glucose_change_15min'] = df['glucose'] - df['glucose_lag_1']
df['glucose_change_1hr'] = df['glucose'] - df['glucose_lag_4']

print("✓ Lag features 완료")

# 9. 통계 feature (rolling window)
print("\n[9] Rolling statistics 생성 중...")

# 지난 1시간 혈당 통계
df['glucose_mean_1hr'] = df['glucose'].rolling(window=4, min_periods=1).mean()
df['glucose_std_1hr'] = df['glucose'].rolling(window=4, min_periods=1).std()
df['glucose_min_1hr'] = df['glucose'].rolling(window=4, min_periods=1).min()
df['glucose_max_1hr'] = df['glucose'].rolling(window=4, min_periods=1).max()

print("✓ Rolling statistics 완료")

# 10. 데이터 정리 및 저장
print("\n[10] 데이터 정리 및 저장 중...")

# One-hot encoding for categorical variables
df = pd.get_dummies(df, columns=['time_of_day'], prefix='time')

# 최종 컬럼 선택
feature_cols = [
    'timestamp', 'glucose', 'date',
    # 시간 관련
    'hour', 'minute', 'day_of_week', 'is_weekend',
    'time_morning', 'time_afternoon', 'time_evening', 'time_night',
    # 식사/운동
    'hours_since_last_meal', 'minutes_since_last_meal', 'hours_since_last_exercise',
    # 일별 데이터
    'WEIGHT (kg)', 'is_fasting', 'sleep_hours', 'deep_sleep_hours', 'rem_sleep_hours',
    'hr_average', 'rmssd',
    # Lag features
    'glucose_lag_1', 'glucose_lag_4', 'glucose_lag_8',
    'glucose_change_15min', 'glucose_change_1hr',
    # Rolling stats
    'glucose_mean_1hr', 'glucose_std_1hr', 'glucose_min_1hr', 'glucose_max_1hr'
]

df_final = df[feature_cols].copy()

# 결측치 확인
print("\n결측치 비율:")
missing_pct = (df_final.isnull().sum() / len(df_final) * 100).sort_values(ascending=False)
for col, pct in missing_pct.items():
    if pct > 0:
        print(f"  {col}: {pct:.1f}%")

# 저장
df_final.to_csv('timeseries_dataset.csv', index=False)
print(f"\n✓ 저장 완료: timeseries_dataset.csv")
print(f"  - 행 수: {len(df_final):,}")
print(f"  - 컬럼 수: {len(df_final.columns)}")

# 11. 데이터셋 요약
print("\n" + "=" * 80)
print("데이터셋 요약")
print("=" * 80)

print(f"\n총 샘플 수: {len(df_final):,}")
print(f"\n혈당 통계:")
print(f"  - 평균: {df_final['glucose'].mean():.2f} mmol/L")
print(f"  - 최소: {df_final['glucose'].min():.2f} mmol/L")
print(f"  - 최대: {df_final['glucose'].max():.2f} mmol/L")
print(f"  - 표준편차: {df_final['glucose'].std():.2f} mmol/L")

print(f"\n단식 데이터:")
fasting_count = df_final['is_fasting'].sum()
print(f"  - 단식 중 측정: {fasting_count:,} ({fasting_count/len(df_final)*100:.1f}%)")
print(f"  - 비단식 측정: {len(df_final)-fasting_count:,} ({(len(df_final)-fasting_count)/len(df_final)*100:.1f}%)")

print(f"\n식사 관련:")
meal_data = df_final['hours_since_last_meal'].dropna()
print(f"  - 식사 데이터 있음: {len(meal_data):,} ({len(meal_data)/len(df_final)*100:.1f}%)")
if len(meal_data) > 0:
    print(f"  - 평균 식후 시간: {meal_data.mean():.1f}시간")

print("\n" + "=" * 80)
print("✅ 시계열 데이터셋 생성 완료!")
print("=" * 80)
print("\n다음 단계: 이 데이터로 머신러닝 모델 학습")
print("  - 목표: 혈당(glucose) 예측")
print("  - 샘플 수: {:,}개".format(len(df_final)))
print("  - Feature 수: {}개".format(len(feature_cols) - 3))  # timestamp, glucose, date 제외
