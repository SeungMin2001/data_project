import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
from sklearn.preprocessing import StandardScaler
import warnings
warnings.filterwarnings('ignore')

# 한글 폰트 설정
plt.rcParams['font.family'] = 'AppleGothic'
plt.rcParams['axes.unicode_minus'] = False

print("=" * 80)
print("혈당 예측 모델 학습 V2 (Data Leakage 제거)")
print("=" * 80)

# 1. 데이터 로드
print("\n[1] 데이터 로드 중...")
df = pd.read_csv('timeseries_dataset.csv')
print(f"✓ 데이터 로드 완료: {len(df):,} rows, {len(df.columns)} columns")

# 2. Feature 선택 (Lag features 제거)
print("\n[2] Feature 선택 (Data Leakage 방지)...")

# Lag features와 rolling stats 제거 (이것들은 미래 정보 포함 가능)
exclude_cols = ['timestamp', 'date', 'glucose',
                'glucose_lag_1', 'glucose_lag_4', 'glucose_lag_8',
                'glucose_change_15min', 'glucose_change_1hr',
                'glucose_mean_1hr', 'glucose_std_1hr',
                'glucose_min_1hr', 'glucose_max_1hr']

feature_cols = [col for col in df.columns if col not in exclude_cols]
target_col = 'glucose'

print(f"✓ 제외된 Feature (Data Leakage 위험): {len(exclude_cols) - 3}")
for col in exclude_cols[3:]:  # timestamp, date, glucose 제외
    print(f"  - {col}")

print(f"\n✓ 사용할 Feature 수: {len(feature_cols)}")
print("✓ 사용할 Features:")
for col in feature_cols:
    print(f"  - {col}")

# 3. 데이터 전처리
print("\n[3] 데이터 전처리 중...")

# 일별 데이터 forward fill
daily_cols = ['WEIGHT (kg)', 'is_fasting', 'sleep_hours', 'deep_sleep_hours',
              'rem_sleep_hours', 'hr_average', 'rmssd']

for col in daily_cols:
    if col in df.columns:
        df[col] = df[col].fillna(method='ffill').fillna(method='bfill')

# 식사/운동 시간은 큰 값으로
event_cols = ['hours_since_last_meal', 'minutes_since_last_meal', 'hours_since_last_exercise']
for col in event_cols:
    if col in df.columns:
        df[col] = df[col].fillna(999)

# NaN 제거
df_clean = df.dropna(subset=feature_cols + [target_col])
print(f"✓ 전처리 후 데이터: {len(df_clean):,} rows")

# 4. Train/Test 분할
print("\n[4] Train/Test 분할 중...")

X = df_clean[feature_cols]
y = df_clean[target_col]

# 시간 순서 유지하며 분할
split_idx = int(len(df_clean) * 0.8)

X_train = X.iloc[:split_idx]
X_test = X.iloc[split_idx:]
y_train = y.iloc[:split_idx]
y_test = y.iloc[split_idx:]

print(f"✓ Train set: {len(X_train):,} samples")
print(f"✓ Test set: {len(X_test):,} samples")

# 5. Feature Scaling
print("\n[5] Feature Scaling 중...")
scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train)
X_test_scaled = scaler.transform(X_test)

# 6. 모델 학습
print("\n[6] 모델 학습 중...")
print("=" * 80)

models = {
    'Linear Regression': LinearRegression(),
    'Random Forest': RandomForestRegressor(n_estimators=200, max_depth=15, random_state=42, n_jobs=-1),
    'Gradient Boosting': GradientBoostingRegressor(n_estimators=200, max_depth=7, learning_rate=0.05, random_state=42)
}

results = {}

for name, model in models.items():
    print(f"\n{name}:")
    print("-" * 60)

    # 학습
    if name == 'Linear Regression':
        model.fit(X_train_scaled, y_train)
        y_pred_train = model.predict(X_train_scaled)
        y_pred_test = model.predict(X_test_scaled)
    else:
        model.fit(X_train, y_train)
        y_pred_train = model.predict(X_train)
        y_pred_test = model.predict(X_test)

    # 평가
    train_rmse = np.sqrt(mean_squared_error(y_train, y_pred_train))
    test_rmse = np.sqrt(mean_squared_error(y_test, y_pred_test))
    train_mae = mean_absolute_error(y_train, y_pred_train)
    test_mae = mean_absolute_error(y_test, y_pred_test)
    train_r2 = r2_score(y_train, y_pred_train)
    test_r2 = r2_score(y_test, y_pred_test)

    print(f"Train RMSE: {train_rmse:.3f} mmol/L")
    print(f"Test RMSE:  {test_rmse:.3f} mmol/L")
    print(f"Train MAE:  {train_mae:.3f} mmol/L")
    print(f"Test MAE:   {test_mae:.3f} mmol/L")
    print(f"Train R²:   {train_r2:.3f}")
    print(f"Test R²:    {test_r2:.3f}")

    results[name] = {
        'model': model,
        'train_rmse': train_rmse,
        'test_rmse': test_rmse,
        'train_mae': train_mae,
        'test_mae': test_mae,
        'train_r2': train_r2,
        'test_r2': test_r2,
        'y_pred_test': y_pred_test
    }

# 7. 최고 모델 선택
print("\n" + "=" * 80)
print("[7] 모델 비교")
print("=" * 80)

best_model_name = min(results.keys(), key=lambda k: results[k]['test_rmse'])
print(f"\n🏆 최고 모델: {best_model_name}")
print(f"   Test RMSE: {results[best_model_name]['test_rmse']:.3f} mmol/L")
print(f"   Test MAE:  {results[best_model_name]['test_mae']:.3f} mmol/L")
print(f"   Test R²:   {results[best_model_name]['test_r2']:.3f}")

best_model = results[best_model_name]['model']

# 8. Feature Importance
if best_model_name in ['Random Forest', 'Gradient Boosting']:
    print("\n[8] Feature Importance (상위 15개)")
    print("-" * 60)

    importances = best_model.feature_importances_
    feature_importance = pd.DataFrame({
        'feature': feature_cols,
        'importance': importances
    }).sort_values('importance', ascending=False)

    print(feature_importance.head(15).to_string(index=False))

    # Feature Importance 시각화
    plt.figure(figsize=(10, 8))
    top_features = feature_importance.head(15)
    plt.barh(range(len(top_features)), top_features['importance'])
    plt.yticks(range(len(top_features)), top_features['feature'])
    plt.xlabel('Importance')
    plt.title(f'Feature Importance - {best_model_name}')
    plt.gca().invert_yaxis()
    plt.tight_layout()
    plt.savefig('feature_importance_v2.png', dpi=300, bbox_inches='tight')
    print("\n✓ Feature Importance 그래프 저장: feature_importance_v2.png")
    plt.close()

# 9. 시각화
print("\n[9] 시각화 생성 중...")

fig, axes = plt.subplots(2, 2, figsize=(15, 10))

# 9-1. Actual vs Predicted
ax1 = axes[0, 0]
ax1.scatter(y_test, results[best_model_name]['y_pred_test'], alpha=0.5)
ax1.plot([y_test.min(), y_test.max()], [y_test.min(), y_test.max()], 'r--', lw=2)
ax1.set_xlabel('실제 혈당 (mmol/L)')
ax1.set_ylabel('예측 혈당 (mmol/L)')
ax1.set_title(f'실제 vs 예측 - {best_model_name}\n(R²={results[best_model_name]["test_r2"]:.3f})')
ax1.grid(True, alpha=0.3)

# 9-2. 시계열 플롯
ax2 = axes[0, 1]
test_indices = range(len(y_test))
ax2.plot(test_indices, y_test.values, label='실제', alpha=0.7, linewidth=1.5)
ax2.plot(test_indices, results[best_model_name]['y_pred_test'], label='예측', alpha=0.7, linewidth=1.5)
ax2.set_xlabel('시간 순서')
ax2.set_ylabel('혈당 (mmol/L)')
ax2.set_title(f'시계열 예측 결과\n(MAE={results[best_model_name]["test_mae"]:.3f} mmol/L)')
ax2.legend()
ax2.grid(True, alpha=0.3)

# 9-3. 잔차 플롯
ax3 = axes[1, 0]
residuals = y_test.values - results[best_model_name]['y_pred_test']
ax3.scatter(results[best_model_name]['y_pred_test'], residuals, alpha=0.5)
ax3.axhline(y=0, color='r', linestyle='--', linewidth=2)
ax3.set_xlabel('예측 혈당 (mmol/L)')
ax3.set_ylabel('잔차 (mmol/L)')
ax3.set_title('잔차 플롯')
ax3.grid(True, alpha=0.3)

# 9-4. 잔차 히스토그램
ax4 = axes[1, 1]
ax4.hist(residuals, bins=30, edgecolor='black', alpha=0.7)
ax4.axvline(x=0, color='r', linestyle='--', linewidth=2)
ax4.set_xlabel('잔차 (mmol/L)')
ax4.set_ylabel('빈도')
ax4.set_title(f'잔차 분포 (평균={residuals.mean():.3f})')
ax4.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig('glucose_prediction_v2.png', dpi=300, bbox_inches='tight')
print("✓ 예측 결과 그래프 저장: glucose_prediction_v2.png")
plt.close()

# 10. 모델 비교 그래프
fig, ax = plt.subplots(1, 1, figsize=(10, 6))

model_names = list(results.keys())
test_rmse_values = [results[name]['test_rmse'] for name in model_names]
test_r2_values = [results[name]['test_r2'] for name in model_names]

x = np.arange(len(model_names))
width = 0.35

ax2 = ax.twinx()
bars1 = ax.bar(x - width/2, test_rmse_values, width, label='RMSE', alpha=0.8, color='coral')
bars2 = ax2.bar(x + width/2, test_r2_values, width, label='R²', alpha=0.8, color='skyblue')

ax.set_xlabel('모델')
ax.set_ylabel('RMSE (mmol/L)', color='coral')
ax2.set_ylabel('R² Score', color='skyblue')
ax.set_title('모델별 성능 비교')
ax.set_xticks(x)
ax.set_xticklabels(model_names)
ax.tick_params(axis='y', labelcolor='coral')
ax2.tick_params(axis='y', labelcolor='skyblue')
ax.grid(True, alpha=0.3, axis='y')

# 범례 합치기
lines1, labels1 = ax.get_legend_handles_labels()
lines2, labels2 = ax2.get_legend_handles_labels()
ax.legend(lines1 + lines2, labels1 + labels2, loc='upper left')

# 값 표시
for i, (rmse, r2) in enumerate(zip(test_rmse_values, test_r2_values)):
    ax.text(i - width/2, rmse + 0.02, f'{rmse:.3f}', ha='center', va='bottom', color='coral')
    ax2.text(i + width/2, r2 + 0.02, f'{r2:.3f}', ha='center', va='bottom', color='skyblue')

plt.tight_layout()
plt.savefig('model_comparison_v2.png', dpi=300, bbox_inches='tight')
print("✓ 모델 비교 그래프 저장: model_comparison_v2.png")
plt.close()

# 11. 최종 요약
print("\n" + "=" * 80)
print("최종 요약")
print("=" * 80)

print(f"\n✅ 학습 완료!")
print(f"\n데이터셋:")
print(f"  - 전체: {len(df_clean):,} samples")
print(f"  - Train: {len(X_train):,} samples")
print(f"  - Test: {len(X_test):,} samples")
print(f"  - Features: {len(feature_cols)}")

print(f"\n최고 모델: {best_model_name}")
print(f"  - Test RMSE: {results[best_model_name]['test_rmse']:.3f} mmol/L")
print(f"  - Test MAE: {results[best_model_name]['test_mae']:.3f} mmol/L")
print(f"  - Test R²: {results[best_model_name]['test_r2']:.3f}")

print(f"\n📊 해석:")
avg_glucose = df_clean['glucose'].mean()
std_glucose = df_clean['glucose'].std()
print(f"  - 평균 혈당: {avg_glucose:.2f} mmol/L")
print(f"  - 혈당 표준편차: {std_glucose:.2f} mmol/L")
print(f"  - 평균 오차율: {results[best_model_name]['test_mae'] / avg_glucose * 100:.1f}%")
print(f"  - RMSE/표준편차 비율: {results[best_model_name]['test_rmse'] / std_glucose:.2f}")
if results[best_model_name]['test_r2'] > 0:
    print(f"  - R² = {results[best_model_name]['test_r2']:.3f} → 모델이 혈당 변동의 {results[best_model_name]['test_r2']*100:.1f}% 설명")
else:
    print(f"  - R² = {results[best_model_name]['test_r2']:.3f} → 모델 성능이 낮음")

print("\n💡 인사이트:")
if results[best_model_name]['test_r2'] > 0.3:
    print("  ✓ 모델이 유의미한 예측력을 보입니다!")
    print("  ✓ 식사 시간, 시간대, 체중, 수면 등이 혈당 예측에 도움이 됩니다.")
else:
    print("  ⚠️ 모델 성능이 낮습니다.")
    print("  → 혈당은 즉각적인 요인(직전 혈당, 최근 식사 내용)에 크게 영향받습니다.")
    print("  → 더 나은 예측을 위해서는 식사 내용, 칼로리, 영양소 정보가 필요합니다.")

print("\n📁 생성된 파일:")
print("  - glucose_prediction_v2.png")
print("  - model_comparison_v2.png")
if best_model_name in ['Random Forest', 'Gradient Boosting']:
    print("  - feature_importance_v2.png")

print("\n" + "=" * 80)
