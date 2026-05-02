"""
Step 4: 坏通道检测
- 基于方差、幅度、相关性检测坏通道
- 标记异常通道
- 可视化通道质量
"""

import numpy as np
import matplotlib.pyplot as plt
import json
from pathlib import Path

# 配置
INPUT_DIR = Path('data')
OUTPUT_DIR = Path('data')
FIGURE_DIR = Path('figures')

# 坏通道检测阈值
VARIANCE_THRESHOLD = 5.0  # 标准差倍数 (更宽松)
AMPLITUDE_THRESHOLD = 5.0  # 标准差倍数 (更宽松)
CORRELATION_THRESHOLD = 0.1  # 最小相关系数 (更宽松)

print("=" * 60)
print("Step 4: 坏通道检测")
print("=" * 60)

# 1. 加载数据
print("\n[1/4] 加载CAR后的数据...")
ecog_car = np.load(INPUT_DIR / 'step3_car.npy')
n_channels, n_samples = ecog_car.shape
print(f"  数据形状: {ecog_car.shape}")

# 2. 计算通道质量指标
print("\n[2/4] 计算通道质量指标...")

# 指标1: 方差
print("  计算方差...")
channel_variance = np.var(ecog_car, axis=1)
variance_mean = np.mean(channel_variance)
variance_std = np.std(channel_variance)
variance_z = (channel_variance - variance_mean) / variance_std

# 指标2: 幅度范围
print("  计算幅度范围...")
channel_amplitude = np.max(ecog_car, axis=1) - np.min(ecog_car, axis=1)
amplitude_mean = np.mean(channel_amplitude)
amplitude_std = np.std(channel_amplitude)
amplitude_z = (channel_amplitude - amplitude_mean) / amplitude_std

# 指标3: 与其他通道的平均相关性
print("  计算通道间相关性...")
channel_correlation = np.zeros(n_channels)
for ch in range(n_channels):
    if (ch + 1) % 40 == 0:
        print(f"    进度: {ch+1}/{n_channels}")
    # 计算该通道与所有其他通道的相关系数
    corr_values = []
    for other_ch in range(n_channels):
        if ch != other_ch:
            corr = np.corrcoef(ecog_car[ch, :], ecog_car[other_ch, :])[0, 1]
            corr_values.append(corr)
    channel_correlation[ch] = np.mean(corr_values)

# 3. 检测坏通道
print("\n[3/4] 检测坏通道...")
bad_channels = []

# 方差异常
bad_variance = np.where(np.abs(variance_z) > VARIANCE_THRESHOLD)[0]
print(f"  方差异常通道 (|z| > {VARIANCE_THRESHOLD}): {len(bad_variance)} 个")

# 幅度异常
bad_amplitude = np.where(np.abs(amplitude_z) > AMPLITUDE_THRESHOLD)[0]
print(f"  幅度异常通道 (|z| > {AMPLITUDE_THRESHOLD}): {len(bad_amplitude)} 个")

# 相关性过低 (注释掉，因为CAR后相关性本来就低)
# bad_correlation = np.where(channel_correlation < CORRELATION_THRESHOLD)[0]
# print(f"  低相关性通道 (< {CORRELATION_THRESHOLD}): {len(bad_correlation)} 个")
bad_correlation = np.array([])  # 空数组

# 合并所有坏通道
bad_channels = np.unique(np.concatenate([bad_variance, bad_amplitude]))
good_channels = np.setdiff1d(np.arange(n_channels), bad_channels)

print(f"\n  总坏通道数: {len(bad_channels)}")
print(f"  总好通道数: {len(good_channels)}")
print(f"  坏通道索引: {bad_channels.tolist()}")

# 4. 保存结果
print("\n[4/4] 保存检测结果...")
results = {
    'n_channels': int(n_channels),
    'n_bad_channels': int(len(bad_channels)),
    'n_good_channels': int(len(good_channels)),
    'bad_channels': bad_channels.tolist(),
    'good_channels': good_channels.tolist(),
    'thresholds': {
        'variance_z': VARIANCE_THRESHOLD,
        'amplitude_z': AMPLITUDE_THRESHOLD,
        'correlation': CORRELATION_THRESHOLD,
    },
    'bad_by_criterion': {
        'variance': bad_variance.tolist(),
        'amplitude': bad_amplitude.tolist(),
        'correlation': bad_correlation.tolist(),
    },
}

with open(OUTPUT_DIR / 'step4_bad_channels.json', 'w') as f:
    json.dump(results, f, indent=2)

# 保存质量指标
quality_metrics = {
    'variance': channel_variance.tolist(),
    'amplitude': channel_amplitude.tolist(),
    'correlation': channel_correlation.tolist(),
    'variance_z': variance_z.tolist(),
    'amplitude_z': amplitude_z.tolist(),
}
np.savez(OUTPUT_DIR / 'step4_quality_metrics.npz', **quality_metrics)

print("  已保存到 data/ 目录")

# 5. 可视化
print("\n[5/5] 生成可视化图表...")

# 图1: 质量指标概览
fig, axes = plt.subplots(3, 2, figsize=(14, 10))

# 子图1: 方差
axes[0, 0].plot(channel_variance, 'o-', markersize=3, alpha=0.7)
axes[0, 0].axhline(variance_mean, color='g', linestyle='--', label='Mean')
axes[0, 0].axhline(variance_mean + VARIANCE_THRESHOLD * variance_std, color='r', linestyle='--', label=f'±{VARIANCE_THRESHOLD}σ')
axes[0, 0].axhline(variance_mean - VARIANCE_THRESHOLD * variance_std, color='r', linestyle='--')
for ch in bad_variance:
    axes[0, 0].plot(ch, channel_variance[ch], 'rx', markersize=8, markeredgewidth=2)
axes[0, 0].set_xlabel('Channel Index')
axes[0, 0].set_ylabel('Variance')
axes[0, 0].set_title('Channel Variance')
axes[0, 0].legend()
axes[0, 0].grid(True, alpha=0.3)

# 子图2: 方差Z-score
axes[0, 1].plot(variance_z, 'o-', markersize=3, alpha=0.7)
axes[0, 1].axhline(0, color='g', linestyle='--')
axes[0, 1].axhline(VARIANCE_THRESHOLD, color='r', linestyle='--', label=f'±{VARIANCE_THRESHOLD}σ')
axes[0, 1].axhline(-VARIANCE_THRESHOLD, color='r', linestyle='--')
for ch in bad_variance:
    axes[0, 1].plot(ch, variance_z[ch], 'rx', markersize=8, markeredgewidth=2)
axes[0, 1].set_xlabel('Channel Index')
axes[0, 1].set_ylabel('Z-score')
axes[0, 1].set_title('Variance Z-score')
axes[0, 1].legend()
axes[0, 1].grid(True, alpha=0.3)

# 子图3: 幅度
axes[1, 0].plot(channel_amplitude, 'o-', markersize=3, alpha=0.7, color='orange')
axes[1, 0].axhline(amplitude_mean, color='g', linestyle='--', label='Mean')
axes[1, 0].axhline(amplitude_mean + AMPLITUDE_THRESHOLD * amplitude_std, color='r', linestyle='--', label=f'±{AMPLITUDE_THRESHOLD}σ')
axes[1, 0].axhline(amplitude_mean - AMPLITUDE_THRESHOLD * amplitude_std, color='r', linestyle='--')
for ch in bad_amplitude:
    axes[1, 0].plot(ch, channel_amplitude[ch], 'rx', markersize=8, markeredgewidth=2)
axes[1, 0].set_xlabel('Channel Index')
axes[1, 0].set_ylabel('Amplitude Range')
axes[1, 0].set_title('Channel Amplitude')
axes[1, 0].legend()
axes[1, 0].grid(True, alpha=0.3)

# 子图4: 幅度Z-score
axes[1, 1].plot(amplitude_z, 'o-', markersize=3, alpha=0.7, color='orange')
axes[1, 1].axhline(0, color='g', linestyle='--')
axes[1, 1].axhline(AMPLITUDE_THRESHOLD, color='r', linestyle='--', label=f'±{AMPLITUDE_THRESHOLD}σ')
axes[1, 1].axhline(-AMPLITUDE_THRESHOLD, color='r', linestyle='--')
for ch in bad_amplitude:
    axes[1, 1].plot(ch, amplitude_z[ch], 'rx', markersize=8, markeredgewidth=2)
axes[1, 1].set_xlabel('Channel Index')
axes[1, 1].set_ylabel('Z-score')
axes[1, 1].set_title('Amplitude Z-score')
axes[1, 1].legend()
axes[1, 1].grid(True, alpha=0.3)

# 子图5: 相关性
axes[2, 0].plot(channel_correlation, 'o-', markersize=3, alpha=0.7, color='green')
axes[2, 0].axhline(CORRELATION_THRESHOLD, color='r', linestyle='--', label=f'Threshold={CORRELATION_THRESHOLD}')
for ch in bad_correlation:
    axes[2, 0].plot(ch, channel_correlation[ch], 'rx', markersize=8, markeredgewidth=2)
axes[2, 0].set_xlabel('Channel Index')
axes[2, 0].set_ylabel('Mean Correlation')
axes[2, 0].set_title('Channel Correlation with Others')
axes[2, 0].legend()
axes[2, 0].grid(True, alpha=0.3)

# 子图6: 坏通道总结
channel_status = np.ones(n_channels)  # 1 = good
channel_status[bad_channels] = 0  # 0 = bad
colors = ['red' if s == 0 else 'green' for s in channel_status]
axes[2, 1].bar(range(n_channels), channel_status, color=colors, alpha=0.7, edgecolor='black', linewidth=0.5)
axes[2, 1].set_xlabel('Channel Index')
axes[2, 1].set_ylabel('Status (1=Good, 0=Bad)')
axes[2, 1].set_title(f'Channel Quality Summary ({len(good_channels)} good, {len(bad_channels)} bad)')
axes[2, 1].set_ylim([-0.1, 1.1])
axes[2, 1].grid(True, alpha=0.3, axis='y')

plt.suptitle('Step 4: Bad Channel Detection', fontsize=14, fontweight='bold')
plt.tight_layout()
plt.savefig(FIGURE_DIR / 'step4_channel_quality.png', dpi=150, bbox_inches='tight')
print(f"  已保存: {FIGURE_DIR / 'step4_channel_quality.png'}")

# 图2: 示例坏通道信号
if len(bad_channels) > 0:
    fig, axes = plt.subplots(min(4, len(bad_channels)), 1, figsize=(14, 8))
    if len(bad_channels) == 1:
        axes = [axes]
    
    time = np.load(INPUT_DIR / 'step0_time.npy')
    time_window = slice(0, 12000)
    time_sec = time[time_window]
    
    for idx, ch in enumerate(bad_channels[:4]):
        axes[idx].plot(time_sec, ecog_car[ch, time_window], 'r-', linewidth=0.5, alpha=0.7)
        axes[idx].set_ylabel(f'Bad Ch {ch+1}\nAmplitude')
        axes[idx].set_title(f'Channel {ch+1} (Var={channel_variance[ch]:.2f}, Amp={channel_amplitude[ch]:.2f}, Corr={channel_correlation[ch]:.3f})')
        axes[idx].grid(True, alpha=0.3)
        if idx == len(axes) - 1:
            axes[idx].set_xlabel('Time (s)')
    
    plt.suptitle('Step 4: Example Bad Channels', fontsize=14, fontweight='bold')
    plt.tight_layout()
    plt.savefig(FIGURE_DIR / 'step4_bad_channel_examples.png', dpi=150, bbox_inches='tight')
    print(f"  已保存: {FIGURE_DIR / 'step4_bad_channel_examples.png'}")

print("\n" + "=" * 60)
print("Step 4 完成!")
print("=" * 60)
print(f"\n输出文件:")
print(f"  结果: {OUTPUT_DIR}/step4_bad_channels.json")
print(f"  指标: {OUTPUT_DIR}/step4_quality_metrics.npz")
print(f"  图表: {FIGURE_DIR}/step4_*.png")
