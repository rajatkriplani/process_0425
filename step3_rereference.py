"""
Step 3: 重参考 (Re-referencing)
- 应用共同平均参考 (Common Average Reference, CAR)
- 提升信噪比
- 可视化重参考前后对比
"""

import numpy as np
import matplotlib.pyplot as plt
import json
from pathlib import Path

# 配置
INPUT_DIR = Path('data')
OUTPUT_DIR = Path('data')
FIGURE_DIR = Path('figures')

SAMPLING_RATE = 1200  # Hz

print("=" * 60)
print("Step 3: 重参考 (Common Average Reference)")
print("=" * 60)

# 1. 加载数据
print("\n[1/3] 加载高通滤波后的数据...")
ecog_highpass = np.load(INPUT_DIR / 'step2_filtered.npy')
time = np.load(INPUT_DIR / 'step0_time.npy')
n_channels, n_samples = ecog_highpass.shape
print(f"  数据形状: {ecog_highpass.shape}")

# 2. 应用CAR
print("\n[2/3] 应用共同平均参考 (CAR)...")
print("  计算所有通道的平均值...")
common_average = np.mean(ecog_highpass, axis=0)
print(f"  共同平均形状: {common_average.shape}")

print("  从每个通道减去共同平均...")
ecog_car = ecog_highpass - common_average[np.newaxis, :]
print(f"  完成! CAR数据形状: {ecog_car.shape}")

# 统计
stats = {
    'n_channels': int(n_channels),
    'before_car_mean': float(np.mean(ecog_highpass)),
    'before_car_std': float(np.std(ecog_highpass)),
    'after_car_mean': float(np.mean(ecog_car)),
    'after_car_std': float(np.std(ecog_car)),
    'common_average_mean': float(np.mean(common_average)),
    'common_average_std': float(np.std(common_average)),
}

print(f"\n  CAR前均值: {stats['before_car_mean']:.6f}")
print(f"  CAR后均值: {stats['after_car_mean']:.6f}")
print(f"  CAR前标准差: {stats['before_car_std']:.4f}")
print(f"  CAR后标准差: {stats['after_car_std']:.4f}")

# 3. 保存数据
print("\n[3/3] 保存处理后的数据...")
np.save(OUTPUT_DIR / 'step3_car.npy', ecog_car)
np.save(OUTPUT_DIR / 'step3_common_average.npy', common_average)
with open(OUTPUT_DIR / 'step3_stats.json', 'w') as f:
    json.dump(stats, f, indent=2)
print("  已保存到 data/ 目录")

# 4. 可视化
print("\n[4/4] 生成可视化图表...")

# 图1: 信号对比
example_channels = [0, 40, 80, 120]
time_window = slice(0, 12000)  # 前10秒
time_sec = time[time_window]

fig, axes = plt.subplots(len(example_channels) + 1, 2, figsize=(14, 12))

# 第一行: 共同平均信号
axes[0, 0].plot(time_sec, common_average[time_window], 'k-', linewidth=0.8)
axes[0, 0].set_ylabel('Common\nAverage')
axes[0, 0].set_title('Common Average Signal', fontweight='bold')
axes[0, 0].grid(True, alpha=0.3)

axes[0, 1].axis('off')  # 右侧留空

# 其他行: 各通道对比
for idx, ch in enumerate(example_channels):
    row = idx + 1
    
    # 左列: CAR前
    axes[row, 0].plot(time_sec, ecog_highpass[ch, time_window], 'b-', linewidth=0.5, alpha=0.7)
    axes[row, 0].set_ylabel(f'Ch {ch+1}\nAmplitude')
    axes[row, 0].grid(True, alpha=0.3)
    if row == 1:
        axes[row, 0].set_title('Before CAR', fontweight='bold')
    if row == len(example_channels):
        axes[row, 0].set_xlabel('Time (s)')
    
    # 右列: CAR后
    axes[row, 1].plot(time_sec, ecog_car[ch, time_window], 'r-', linewidth=0.5, alpha=0.7)
    axes[row, 1].set_ylabel(f'Ch {ch+1}\nAmplitude')
    axes[row, 1].grid(True, alpha=0.3)
    if row == 1:
        axes[row, 1].set_title('After CAR', fontweight='bold')
    if row == len(example_channels):
        axes[row, 1].set_xlabel('Time (s)')

plt.suptitle('Step 3: Common Average Re-referencing', fontsize=14, fontweight='bold')
plt.tight_layout()
plt.savefig(FIGURE_DIR / 'step3_car_effect.png', dpi=150, bbox_inches='tight')
print(f"  已保存: {FIGURE_DIR / 'step3_car_effect.png'}")

# 图2: 统计对比
fig, axes = plt.subplots(2, 2, figsize=(12, 8))

# 子图1: 通道标准差对比
std_before = np.std(ecog_highpass, axis=1)
std_after = np.std(ecog_car, axis=1)
axes[0, 0].plot(std_before, 'o-', markersize=3, label='Before CAR', alpha=0.7)
axes[0, 0].plot(std_after, 'o-', markersize=3, label='After CAR', alpha=0.7)
axes[0, 0].set_xlabel('Channel Index')
axes[0, 0].set_ylabel('Standard Deviation')
axes[0, 0].set_title('Channel Std: Before vs After CAR')
axes[0, 0].legend()
axes[0, 0].grid(True, alpha=0.3)

# 子图2: 通道均值对比
mean_before = np.mean(ecog_highpass, axis=1)
mean_after = np.mean(ecog_car, axis=1)
axes[0, 1].plot(mean_before, 'o-', markersize=3, label='Before CAR', alpha=0.7)
axes[0, 1].plot(mean_after, 'o-', markersize=3, label='After CAR', alpha=0.7)
axes[0, 1].axhline(0, color='k', linestyle='--', alpha=0.5)
axes[0, 1].set_xlabel('Channel Index')
axes[0, 1].set_ylabel('Mean Amplitude')
axes[0, 1].set_title('Channel Means: Before vs After CAR')
axes[0, 1].legend()
axes[0, 1].grid(True, alpha=0.3)

# 子图3: 通道间相关性 (CAR前)
# 随机选择50个通道计算相关性
sample_channels = np.random.choice(n_channels, 50, replace=False)
corr_before = np.corrcoef(ecog_highpass[sample_channels, :])
im1 = axes[1, 0].imshow(corr_before, cmap='RdBu_r', vmin=-1, vmax=1, aspect='auto')
axes[1, 0].set_title('Channel Correlation (Before CAR)')
axes[1, 0].set_xlabel('Channel Index (sampled)')
axes[1, 0].set_ylabel('Channel Index (sampled)')
plt.colorbar(im1, ax=axes[1, 0])

# 子图4: 通道间相关性 (CAR后)
corr_after = np.corrcoef(ecog_car[sample_channels, :])
im2 = axes[1, 1].imshow(corr_after, cmap='RdBu_r', vmin=-1, vmax=1, aspect='auto')
axes[1, 1].set_title('Channel Correlation (After CAR)')
axes[1, 1].set_xlabel('Channel Index (sampled)')
axes[1, 1].set_ylabel('Channel Index (sampled)')
plt.colorbar(im2, ax=axes[1, 1])

plt.suptitle('Step 3: CAR Statistical Analysis', fontsize=14, fontweight='bold')
plt.tight_layout()
plt.savefig(FIGURE_DIR / 'step3_car_stats.png', dpi=150, bbox_inches='tight')
print(f"  已保存: {FIGURE_DIR / 'step3_car_stats.png'}")

print("\n" + "=" * 60)
print("Step 3 完成!")
print("=" * 60)
print(f"\n输出文件:")
print(f"  数据: {OUTPUT_DIR}/step3_car.npy")
print(f"  统计: {OUTPUT_DIR}/step3_stats.json")
print(f"  图表: {FIGURE_DIR}/step3_*.png")
