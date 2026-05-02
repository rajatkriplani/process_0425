"""
Step 4 (新增): 时间偏移校正
- 计算ECoG与光电二极管的时间偏移
- 校正事件onset时间
- 参考Repo 2的方法
"""

import numpy as np
import matplotlib.pyplot as plt
import json
from pathlib import Path
from scipy import signal

# 配置
INPUT_DIR = Path('data')
OUTPUT_DIR = Path('data')
FIGURE_DIR = Path('figures')

SAMPLING_RATE = 1200  # Hz

print("=" * 60)
print("Step 4: 时间偏移校正")
print("=" * 60)

# 1. 加载数据
print("\n[1/4] 加载数据...")
ecog_car = np.load(INPUT_DIR / 'step3_car.npy')
photodiode = np.load(INPUT_DIR / 'step0_photodiode.npy')
time = np.load(INPUT_DIR / 'step0_time.npy')

print(f"  ECoG数据形状: {ecog_car.shape}")
print(f"  光电二极管长度: {len(photodiode)}")

# 2. 计算ECoG的整体功率作为"神经活动"指标
print("\n[2/4] 计算ECoG整体功率...")
# 使用所有通道的RMS作为整体活动指标
ecog_power = np.sqrt(np.mean(ecog_car ** 2, axis=0))
print(f"  ECoG功率形状: {ecog_power.shape}")

# 3. 计算互相关找到时间偏移
print("\n[3/4] 计算时间偏移...")

# 归一化信号
photodiode_norm = (photodiode - np.mean(photodiode)) / np.std(photodiode)
ecog_power_norm = (ecog_power - np.mean(ecog_power)) / np.std(ecog_power)

# 计算互相关（只计算±2秒范围）
max_lag_samples = int(2 * SAMPLING_RATE)  # ±2秒
correlation = signal.correlate(ecog_power_norm, photodiode_norm, mode='same')
lags = signal.correlation_lags(len(ecog_power_norm), len(photodiode_norm), mode='same')

# 限制搜索范围
valid_range = (lags >= -max_lag_samples) & (lags <= max_lag_samples)
correlation_valid = correlation[valid_range]
lags_valid = lags[valid_range]

# 找到最大相关性对应的lag
max_corr_idx = np.argmax(correlation_valid)
optimal_lag = lags_valid[max_corr_idx]
max_corr = correlation_valid[max_corr_idx]

optimal_lag_ms = optimal_lag / SAMPLING_RATE * 1000

print(f"  最优时间偏移: {optimal_lag} samples ({optimal_lag_ms:.2f} ms)")
print(f"  最大相关系数: {max_corr:.4f}")

# 4. 保存结果
print("\n[4/4] 保存校正参数...")

offset_info = {
    'optimal_lag_samples': int(optimal_lag),
    'optimal_lag_ms': float(optimal_lag_ms),
    'max_correlation': float(max_corr),
    'interpretation': 'Positive lag means ECoG leads photodiode, negative means ECoG lags'
}

with open(OUTPUT_DIR / 'step4_time_offset.json', 'w') as f:
    json.dump(offset_info, f, indent=2)

print("  已保存到 data/ 目录")

# 5. 可视化
print("\n[5/5] 生成可视化图表...")

fig, axes = plt.subplots(3, 1, figsize=(14, 10))

# 子图1: 原始信号对比
time_window = slice(0, 24000)  # 前20秒
axes[0].plot(time[time_window], photodiode_norm[time_window], 'b-', linewidth=1, alpha=0.7, label='Photodiode')
axes[0].plot(time[time_window], ecog_power_norm[time_window], 'r-', linewidth=1, alpha=0.7, label='ECoG Power')
axes[0].set_ylabel('Normalized Signal')
axes[0].set_title('Step 4: Time Offset Correction', fontsize=14, fontweight='bold')
axes[0].legend()
axes[0].grid(True, alpha=0.3)

# 子图2: 互相关函数
axes[1].plot(lags_valid / SAMPLING_RATE * 1000, correlation_valid, 'g-', linewidth=1)
axes[1].axvline(optimal_lag_ms, color='r', linestyle='--', linewidth=2, label=f'Optimal lag: {optimal_lag_ms:.2f} ms')
axes[1].set_ylabel('Cross-correlation')
axes[1].set_xlabel('Lag (ms)')
axes[1].legend()
axes[1].grid(True, alpha=0.3)

# 子图3: 校正后的对齐
if optimal_lag > 0:
    # ECoG领先，需要延迟ECoG
    photodiode_aligned = photodiode_norm[time_window]
    ecog_aligned = np.roll(ecog_power_norm, -optimal_lag)[time_window]
else:
    # ECoG滞后，需要提前ECoG
    photodiode_aligned = photodiode_norm[time_window]
    ecog_aligned = np.roll(ecog_power_norm, -optimal_lag)[time_window]

axes[2].plot(time[time_window], photodiode_aligned, 'b-', linewidth=1, alpha=0.7, label='Photodiode')
axes[2].plot(time[time_window], ecog_aligned, 'r-', linewidth=1, alpha=0.7, label='ECoG Power (aligned)')
axes[2].set_ylabel('Normalized Signal')
axes[2].set_xlabel('Time (s)')
axes[2].legend()
axes[2].grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig(FIGURE_DIR / 'step4_time_offset.png', dpi=150, bbox_inches='tight')
print(f"  已保存: {FIGURE_DIR / 'step4_time_offset.png'}")

print("\n" + "=" * 60)
print("Step 4 完成!")
print("=" * 60)
print("\n输出文件:")
print("  校正参数: data/step4_time_offset.json")
print("  图表: figures/step4_time_offset.png")
print(f"\n注意: 在后续步骤中使用事件onset时，需要加上偏移量 {optimal_lag} samples")
