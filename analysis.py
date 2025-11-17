import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

# 한글 폰트 설정
plt.rcParams['font.family'] = 'AppleGothic'
plt.rcParams['axes.unicode_minus'] = False

print("=" * 80)
print("단식 데이터 분석 시작")
print("=" * 80)

# 1. 데이터 로드
print("\n[1] 데이터 로드 중...")
trck = pd.read_csv('trck.csv')
sleep_data = pd.read_csv('sleep.csv')
meals = pd.read_csv('meals.csv')
exercise = pd.read_csv('exercise.csv')
gk = pd.read_csv('gk.csv')
glucose = pd.read_csv('glucose.csv')
hbts = pd.read_csv('hbts.csv')
supps = pd.read_csv('supps.csv')
readiness = pd.read_csv('readiness.csv')

print(f"✓ trck: {len(trck)} rows")
print(f"✓ sleep: {len(sleep_data)} rows")
print(f"✓ meals: {len(meals)} rows")
print(f"✓ exercise: {len(exercise)} rows")
print(f"✓ gk (glucose/ketone): {len(gk)} rows")
print(f"✓ glucose (continuous): {len(glucose)} rows")
print(f"✓ hbts (habits): {len(hbts)} rows")
print(f"✓ supps: {len(supps)} rows")
print(f"✓ readiness: {len(readiness)} rows")

# 2. 날짜 형식 통일 및 데이터 전처리
print("\n[2] 데이터 전처리 중...")
trck['date'] = pd.to_datetime(trck['DAY'], format='%m/%d/%Y')
hbts['date'] = pd.to_datetime(hbts['DAY'], format='%m/%d/%Y')
supps['date'] = pd.to_datetime(supps['DAY'], format='%m/%d/%Y')
sleep_data['date'] = pd.to_datetime(sleep_data['summary_date'])
readiness['date'] = pd.to_datetime(readiness['summary_date'])

# 단식 여부 확인
trck['is_fasting'] = trck['TAGS'].fillna('').str.contains('fast')

# 3. 메인 데이터프레임 생성 (날짜별로 통합)
print("\n[3] 통합 데이터프레임 생성 중...")

# 실제 컬럼명 확인
print(f"trck columns: {list(trck.columns)}")

# 존재하는 컬럼만 선택
main_cols = ['date', 'WEIGHT (kg)', 'is_fasting']
if 'SLEEP SUBJECTIVE' in trck.columns:
    main_cols.append('SLEEP SUBJECTIVE')
if 'PRODUCTIVITY (SUBJECTIVE)' in trck.columns:
    main_cols.append('PRODUCTIVITY (SUBJECTIVE)')
if 'energy level subjective' in trck.columns:
    main_cols.append('energy level subjective')

main_df = trck[main_cols].copy()

# 컬럼명 통일
if 'SLEEP SUBJECTIVE' in main_df.columns:
    main_df = main_df.rename(columns={'SLEEP SUBJECTIVE': 'SLEEP (SUBJECTIVE)'})

# Sleep 데이터 병합
sleep_cols = ['date', 'total', 'deep', 'rem', 'light', 'hr_average', 'hr_lowest', 'rmssd']
main_df = main_df.merge(sleep_data[sleep_cols], on='date', how='left')

# Readiness 데이터 병합
readiness_cols = ['date', 'score']
main_df = main_df.merge(readiness[readiness_cols], on='date', how='left')

# Habits 데이터 병합
hbts_cols = ['date', 'sitting', 'snacking', 'anxiety levels']
main_df = main_df.merge(hbts[hbts_cols], on='date', how='left')

# 수면 시간을 시간 단위로 변환
main_df['total_sleep_hours'] = main_df['total'] / 3600
main_df['deep_sleep_hours'] = main_df['deep'] / 3600
main_df['rem_sleep_hours'] = main_df['rem'] / 3600

print(f"✓ 통합 데이터: {len(main_df)} rows, {len(main_df.columns)} columns")

# 4. 기초 통계
print("\n" + "=" * 80)
print("[4] 단식 전/중 비교")
print("=" * 80)

fasting_days = main_df[main_df['is_fasting'] == True]
non_fasting_days = main_df[main_df['is_fasting'] == False]

print(f"\n단식일: {len(fasting_days)}일")
print(f"비단식일: {len(non_fasting_days)}일")

# 주요 지표 비교
metrics = {
    'WEIGHT (kg)': '체중 (kg)',
    'SLEEP (SUBJECTIVE)': '주관적 수면 점수',
    'PRODUCTIVITY (SUBJECTIVE)': '생산성 점수',
    'energy level subjective': '에너지 레벨',
    'total_sleep_hours': '총 수면 시간',
    'hr_average': '평균 심박수',
    'rmssd': '심박 변이도 (HRV)',
    'score': '준비도 점수',
    'anxiety levels': '불안 수준'
}

print("\n" + "-" * 80)
print(f"{'지표':<25} {'비단식':<15} {'단식':<15} {'변화':<15} {'p-value'}")
print("-" * 80)

comparison_results = []
for col, name in metrics.items():
    if col in main_df.columns:
        non_fast = non_fasting_days[col].dropna()
        fast = fasting_days[col].dropna()

        if len(non_fast) > 0 and len(fast) > 0:
            # t-test
            t_stat, p_value = stats.ttest_ind(non_fast, fast, equal_var=False)

            mean_non_fast = non_fast.mean()
            mean_fast = fast.mean()
            change = mean_fast - mean_non_fast
            change_pct = (change / mean_non_fast * 100) if mean_non_fast != 0 else 0

            significance = "***" if p_value < 0.001 else "**" if p_value < 0.01 else "*" if p_value < 0.05 else ""

            print(f"{name:<25} {mean_non_fast:>8.2f} {mean_fast:>14.2f} {change:>10.2f} ({change_pct:>+5.1f}%)  {p_value:.4f} {significance}")

            comparison_results.append({
                'metric': name,
                'non_fasting_mean': mean_non_fast,
                'fasting_mean': mean_fast,
                'change': change,
                'p_value': p_value,
                'significant': p_value < 0.05
            })

print("-" * 80)
print("유의성: *** p<0.001, ** p<0.01, * p<0.05")

# 5. 상관관계 분석
print("\n" + "=" * 80)
print("[5] 상관관계 분석")
print("=" * 80)

# 상관관계 분석할 컬럼 선택
corr_columns = ['WEIGHT (kg)', 'SLEEP (SUBJECTIVE)', 'PRODUCTIVITY (SUBJECTIVE)',
                'energy level subjective', 'total_sleep_hours', 'deep_sleep_hours',
                'hr_average', 'hr_lowest', 'rmssd', 'score', 'sitting',
                'snacking', 'anxiety levels']

corr_df = main_df[corr_columns].dropna()
print(f"\n상관관계 분석 샘플 수: {len(corr_df)} (결측치 제거 후)")

if len(corr_df) > 10:
    correlation_matrix = corr_df.corr()

    # 강한 상관관계 찾기 (|r| > 0.4, 자기 자신 제외)
    print("\n강한 상관관계 (|r| > 0.4):")
    print("-" * 80)

    strong_corrs = []
    for i in range(len(correlation_matrix.columns)):
        for j in range(i+1, len(correlation_matrix.columns)):
            corr_value = correlation_matrix.iloc[i, j]
            if abs(corr_value) > 0.4:
                var1 = correlation_matrix.columns[i]
                var2 = correlation_matrix.columns[j]

                # p-value 계산
                n = len(corr_df)
                t_stat = corr_value * np.sqrt(n - 2) / np.sqrt(1 - corr_value**2)
                p_value = 2 * (1 - stats.t.cdf(abs(t_stat), n - 2))

                significance = "***" if p_value < 0.001 else "**" if p_value < 0.01 else "*" if p_value < 0.05 else ""

                print(f"{var1:<30} ↔ {var2:<30} r={corr_value:>6.3f}  p={p_value:.4f} {significance}")

                strong_corrs.append({
                    'var1': var1,
                    'var2': var2,
                    'correlation': corr_value,
                    'p_value': p_value
                })

    print("-" * 80)

    # 상관관계 히트맵 저장
    plt.figure(figsize=(14, 12))
    sns.heatmap(correlation_matrix, annot=True, fmt='.2f', cmap='coolwarm',
                center=0, square=True, linewidths=1, cbar_kws={"shrink": 0.8})
    plt.title('변수 간 상관관계 히트맵', fontsize=16, pad=20)
    plt.tight_layout()
    plt.savefig('correlation_heatmap.png', dpi=300, bbox_inches='tight')
    print("\n✓ 상관관계 히트맵 저장: correlation_heatmap.png")
    plt.close()

# 6. 혈당/케톤 분석
print("\n" + "=" * 80)
print("[6] 혈당/케톤 분석 (gk.csv)")
print("=" * 80)

if len(gk) > 0:
    print(f"\n총 측정 횟수: {len(gk)}")
    print(f"\n기초 통계:")
    print("-" * 60)
    print(f"평균 혈당: {gk['glucose (mmol/L)'].mean():.2f} mmol/L")
    print(f"평균 케톤: {gk['ketones'].mean():.2f} mmol/L")
    print(f"평균 GKI: {gk['gki'].mean():.2f}")

    # 식후 시간과의 관계
    if 'hours since last meal' in gk.columns:
        corr_glucose_hours = gk[['glucose (mmol/L)', 'hours since last meal']].corr().iloc[0, 1]
        corr_ketone_hours = gk[['ketones', 'hours since last meal']].corr().iloc[0, 1]

        print(f"\n공복 시간과의 상관관계:")
        print(f"  - 혈당: r={corr_glucose_hours:.3f}")
        print(f"  - 케톤: r={corr_ketone_hours:.3f}")

# 7. 연속 혈당 분석
print("\n" + "=" * 80)
print("[7] 연속 혈당 분석 (glucose.csv)")
print("=" * 80)

if len(glucose) > 0:
    glucose_values = glucose['Historic Glucose mmol/L'].dropna()
    print(f"\n총 측정 횟수: {len(glucose_values):,}")
    print(f"평균 혈당: {glucose_values.mean():.2f} mmol/L")
    print(f"최저 혈당: {glucose_values.min():.2f} mmol/L")
    print(f"최고 혈당: {glucose_values.max():.2f} mmol/L")
    print(f"표준편차: {glucose_values.std():.2f} mmol/L")

    # 혈당 범위별 분포
    print(f"\n혈당 범위 분포:")
    print(f"  - 저혈당 (<3.9): {(glucose_values < 3.9).sum():,} ({(glucose_values < 3.9).sum() / len(glucose_values) * 100:.1f}%)")
    print(f"  - 정상 (3.9-7.8): {((glucose_values >= 3.9) & (glucose_values <= 7.8)).sum():,} ({((glucose_values >= 3.9) & (glucose_values <= 7.8)).sum() / len(glucose_values) * 100:.1f}%)")
    print(f"  - 고혈당 (>7.8): {(glucose_values > 7.8).sum():,} ({(glucose_values > 7.8).sum() / len(glucose_values) * 100:.1f}%)")

# 8. 식사 패턴 분석
print("\n" + "=" * 80)
print("[8] 식사 패턴 분석")
print("=" * 80)

if len(meals) > 0:
    print(f"\n총 식사 기록: {len(meals)}")

    # 칼로리 데이터가 있는 경우
    meals_with_cal = meals[meals['estimated calories'].notna()]
    if len(meals_with_cal) > 0:
        print(f"칼로리 기록된 식사: {len(meals_with_cal)}")
        print(f"평균 칼로리: {meals_with_cal['estimated calories'].mean():.0f} kcal")

        # 영양소 분석
        if 'estimated carb percentage' in meals_with_cal.columns:
            print(f"\n평균 영양소 비율:")
            print(f"  - 탄수화물: {meals_with_cal['estimated carb percentage'].mean():.1f}%")
            print(f"  - 지방: {meals_with_cal['estimated fat percentage'].mean():.1f}%")
            print(f"  - 단백질: {meals_with_cal['estimated protein percentage'].mean():.1f}%")

# 9. 운동 분석
print("\n" + "=" * 80)
print("[9] 운동 분석")
print("=" * 80)

if len(exercise) > 0:
    print(f"\n총 운동 기록: {len(exercise)}")
    print(f"평균 강도: {exercise['intensity'].mean():.2f}/5")
    print(f"평균 난이도: {exercise['subjective level'].mean():.2f}/5")

    # 운동 종류 분포
    print(f"\n운동 종류 (상위 5개):")
    exercise_types = exercise['type'].str.split(',').explode().str.strip().value_counts().head()
    for ex_type, count in exercise_types.items():
        print(f"  - {ex_type}: {count}회")

# 10. 요약 및 인사이트
print("\n" + "=" * 80)
print("[10] 주요 인사이트 요약")
print("=" * 80)

insights = []

# 체중 변화
weight_change = fasting_days['WEIGHT (kg)'].mean() - non_fasting_days['WEIGHT (kg)'].mean()
if abs(weight_change) > 0.5:
    insights.append(f"✓ 단식 중 평균 체중 {abs(weight_change):.1f}kg {'감소' if weight_change < 0 else '증가'}")

# 수면
if 'total_sleep_hours' in main_df.columns:
    sleep_change = fasting_days['total_sleep_hours'].mean() - non_fasting_days['total_sleep_hours'].mean()
    if abs(sleep_change) > 0.3:
        insights.append(f"✓ 단식 중 수면 시간 {abs(sleep_change):.1f}시간 {'증가' if sleep_change > 0 else '감소'}")

# 유의미한 상관관계
if len(strong_corrs) > 0:
    insights.append(f"✓ {len(strong_corrs)}개의 강한 상관관계 발견 (|r| > 0.4)")

# 혈당 안정성
if len(glucose) > 0:
    insights.append(f"✓ 연속 혈당 측정: {len(glucose):,}개 데이터 포인트 수집")
    normal_glucose_pct = ((glucose_values >= 3.9) & (glucose_values <= 7.8)).sum() / len(glucose_values) * 100
    insights.append(f"✓ 정상 혈당 범위 유지율: {normal_glucose_pct:.1f}%")

print("")
for insight in insights:
    print(insight)

print("\n" + "=" * 80)
print("분석 완료!")
print("=" * 80)
