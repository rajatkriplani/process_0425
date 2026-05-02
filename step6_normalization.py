"""
Step 6: 时间平滑与归一化
- 20ms移动窗口计算方差 (50%重叠)
- 对数转换
- Z-score标准化
- 可视化归一化效果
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
WINDOW_MS = 20  # ms
OVERLAP_PERCENT = 50  # %

print("=" * 60)
print("Step 6: 时间平滑与归一化")
print("=" * 60)

# 1. 加载数据
print("\n[1/5] 加载gamma包络数据...")
ecog_gamma_envelope = np.load(INPUT_DIR / 'step5_gamma_envelope.npy')
time = np.load(INPUT_DIR / 'step0_time.npy')

# 加载坏通道信息
with open(INPUT_DIR / 'step4_bad_channels.json', 'r') as f:
    bad_channel_info = json.load(f)
good_channels = np.array(bad_channel_info['good_channels'])

n_channels, n_samples = ecog_gamma_envelope.shape
print(f"  数据形状: {ecog_gamma_envelope.shape}")
print(f"  好通道数: {len(good_channels)}")

# 2. 时间平滑 (移动窗口方差)
print(f"\n[2/5] 应用{WINDOW_MS}ms移动窗口计算方差 ({OVERLAP_PERCENT}%重叠)...")
window_samples = int(WINDOW_MS * SAMPLING_RATE / 1000)
step_samples = int(window_samples * (1 - OVERLAP_PERCENT / 100))

print(f"  窗口大小: {window_samples} 采样点")
print(f"  步长: {step_samples} 采样点")

# 计算输出长度
n_windows = (n_samples - window_samples) // step_samples + 1
print(f"  输出窗口数: {n_windows}")

ecog_smoothed = np.zeros((n_channels, n_windows))

for ch in range(n_channels):
    if (ch + 1) % 40 == 0:
        print(f"  处理进度: {ch+1}/{n_channels}")
    
    for i in range(n_windows):
        start_idx = i * step_samples
        end_idx = start_idx + window_samples
        window_data = ecog_gamma_envelope[ch, start_idx:end_idx]
        ecog_smoothed[ch, i] = np.var(window_data)

print(f"  完成! 平滑后数据形状: {ecog_smoothed.shape}")

# 3. 对数转换
print("\n[3/5] 应用对数转换...")
# 添加小常数避免log(0)
epsilon = 1e-10
ecog_log = np.log(ecog_smoothed + epsilon)
print(f"  对数转换后数据形状: {ecog_log.shape}")

# 4. Z-score标准化
print("\n[4/5] 应用Z-score标准化...")
# 对每个通道独立标准化
ecog_normalized = np.zeros_like(ecog_log)

for ch in range(n_channels):
    mean = np.mean(ecog_log[ch, :])
    std = np.std(ecog_log[ch, :])
    if std > 0:
        ecog_normalized[ch, :] = (ecog_log[ch, :] - mean) / std
    else:
        ecog_normalized[ch, :] = ecog_log[ch, :] - mean

print(f"  标准化后数据形状: {ecog_normalized.shape}")

# 统计
stats = {
    'window_ms': WINDOW_MS,
    'window_samples': window_samples,
    'overlap_percent': OVERLAP_PERCENT,
    'step_samples': step_samples,
    'n_windows': n_windows,
    'original_samples': n_samples,
    'smoothed_mean': float(np.mean(ecog_smoothed)),
    'smoothed_std': float(np.std(ecog_smoothed)),
    'log_mean': float(np.mean(ecog_log)),
    'log_std': float(np.std(ecog_log)),
    'normalized_mean': float(np.mean(ecog_normalized)),
    'normalized_std': float(np.std(ecog_normalized)),
}

print(f"\n  平滑后均值: {stats['smoothed_mean']:.6f}")
print(f"  对数转换后均值: {stats['log_mean']:.4f}")
print(f"  标准化后均值: {stats['normalized_mean']:.6f}")
print(f"  标准化后标准差: {stats['normalized_std']:.4f}")

# 5. 保存数据
print("\n[5/5] 保存处理后的数据...")
np.save(OUTPUT_DIR / 'step6_smoothed.npy', ecog_smoothed)
np.save(OUTPUT_DIR / 'step6_log.npy', ecog_log)
np.save(OUTPUT_DIR / 'step6_normalized.npy', ecog_normalized)
with open(OUTPUT_DIR / 'step6_stats.json', 'w') as f:
    json.dump(stats, f, indent=2)
print("  已保存到 data/ 目录")

# 6. 可视化
print("\n[6/6] 生成可视化图表...")

# 创建时间轴 (对应窗口中心)
time_windows = np.arange(n_windows) * step_samples / SAMPLING_RATE + window_samples / (2 * SAMPLING_RATE)

# 图1: 处理流程对比
example_channels = good_channels[:4]
time_window_orig = slice(0, 12000)  # 原始信号前10秒
time_sec_orig = time[time_window_orig]

# 对应的窗口索引
window_limit = int(10 * SAMPLING_RATE / step_samples)
time_window_proc = slice(0, window_limit)
time_sec_proc = time_windows[time_window_proc]

fig, axes = plt.subplots(len(example_channels), 4, figsize=(18, 10))

for idx, ch in enumerate(example_channels):
    # 列1: 原始gamma包络
    axes[idx, 0].plot(time_sec_orig, ecog_gamma_envelope[ch, time_window_orig], 'b-', linewidth=0.5, alpha=0.7)
    axes[idx, 0].set_ylabel(f'Ch {ch+1}')
    axes[idx, 0].grid(True, alpha=0.3)
    if idx == 0:
        axes[idx, 0].set_title('Gamma Envelope', fontweight='bold')
    if idx == len(example_channels) - 1:
        axes[idx, 0].set_xlabel('Time (s)')
    
    # 列2: 平滑后 (方差)
    axes[idx, 1].plot(time_sec_proc, ecog_smoothed[ch, time_window_proc], 'g-', linewidth=0.8, alpha=0.7)
    axes[idx, 1].set_ylabel(f'Ch {ch+1}')
    axes[idx, 1].grid(True, alpha=0.3)
    if idx == 0:
        axes[idx, 1].set_title(f'Smoothed ({WINDOW_MS}ms)', fontweight='bold')
    if idx == len(example_channels) - 1:
        axes[idx, 1].set_xlabel('Time (s)')
    
    # 列3: 对数转换
    axes[idx, 2].plot(time_sec_proc, ecog_log[ch, time_window_proc], 'orange', linewidth=0.8, alpha=0.7)
    axes[idx, 2].set_ylabel(f'Ch {ch+1}')
    axes[idx, 2].grid(True, alpha=0.3)
    if idx == 0:
        axes[idx, 2].set_title('Log Transform', fontweight='bold')
    if idx == len(example_channels) - 1:
        axes[idx, 2].set_xlabel('Time (s)')
    
    # 列4: Z-score标准化
    axes[idx, 3].plot(time_sec_proc, ecog_normalized[ch, time_window_proc], 'r-', linewidth=0.8, alpha=0.7)
    axes[idx, 3].set_ylabel(f'Ch {ch+1}')
    axes[idx, 3].axhline(0, color='k', linestyle='--', alpha=0.3)
    axes[idx, 3].grid(True, alpha=0.3)
    if idx == 0:
        axes[idx, 3].set_title('Z-score Normalized', fontweight='bold')
    if idx == len(example_channels) - 1:
        axes[idx, 3].set_xlabel('Time (s)')

plt.suptitle('Step 6: Temporal Smoothing and Normalization', fontsize=14, fontweight='bold')
plt.tight_layout()
plt.savefig(FIGURE_DIR / 'step6_normalization.png', dpi=150, bbox_inches='tight')
print(f"  已保存: {FIGURE_DIR / 'step6_normalization.png'}")

# 图2: 分布对比
fig, axes = plt.subplots(2, 3, figsize=(14, 8))

# 选择一个好通道
ch_example = good_channels[0]

# 第一行: 直方图
axes[0, 0].hist(ecog_smoothed[ch_example, :], bins=50, alpha=0.7, edgecolor='black')
axes[0, 0].set_xlabel('Variance')
axes[0, 0].set_ylabel('Count')
axes[0, 0].set_title(f'Smoothed (Ch {ch_example+1})')
axes[0, 0].grid(True, alpha=0.3)

axes[0, 1].hist(ecog_log[ch_example, :], bins=50, alpha=0.7, edgecolor='black', color='orange')
axes[0, 1].set_xlabel('Log Value')
axes[0, 1].set_ylabel('Count')
axes[0, 1].set_title(f'Log Transform (Ch {ch_example+1})')
axes[0, 1].grid(True, alpha=0.3)

axes[0, 2].hist(ecog_normalized[ch_example, :], bins=50, alpha=0.7, edgecolor='black', color='red')
axes[0, 2].set_xlabel('Z-score')
axes[0, 2].set_ylabel('Count')
axes[0, 2].set_title(f'Normalized (Ch {ch_example+1})')
axes[0, 2].axvline(0, color='k', linestyle='--', alpha=0.5)
axes[0, 2].grid(True, alpha=0.3)

# 第二行: 所有好通道的统计
good_ch_means_smoothed = np.mean(ecog_smoothed[good_channels, :], axis=1)
good_ch_means_log = np.mean(ecog_log[good_channels, :], axis=1)
good_ch_means_norm = np.mean(ecog_normalized[good_channels, :], axis=1)

axes[1, 0].plot(good_ch_means_smoothed, 'o-', markersize=3, alpha=0.7)
axes[1, 0].set_xlabel('Good Channel Index')
axes[1, 0].set_ylabel('Mean Value')
axes[1, 0].set_title('Channel Means (Smoothed)')
axes[1, 0].grid(True, alpha=0.3)

axes[1, 1].plot(good_ch_means_log, 'o-', markersize=3, alpha=0.7, color='orange')
axes[1, 1].set_xlabel('Good Channel Index')
axes[1, 1].set_ylabel('Mean Value')
axes[1, 1].set_title('Channel Means (Log)')
axes[1, 1].grid(True, alpha=0.3)

axes[1, 2].plot(good_ch_means_norm, 'o-', markersize=3, alpha=0.7, color='red')
axes[1, 2].axhline(0, color='k', linestyle='--', alpha=0.5)
axes[1, 2].set_xlabel('Good Channel Index')
axes[1, 2].set_ylabel('Mean Value')
axes[1, 2].set_title('Channel Means (Normalized)')
axes[1, 2].grid(True, alpha=0.3)

plt.suptitle('Step 6: Distribution Analysis', fontsize=14, fontweight='bold')
plt.tight_layout()
plt.savefig(FIGURE_DIR / 'step6_distribution.png', dpi=150, bbox_inches='tight')
print(f"  已保存: {FIGURE_DIR / 'step6_distribution.png'}")

print("\n" + "=" * 60)
print("Step 6 完成!")
print("=" * 60)
print(f"\n输出文件:")
print(f"  数据: {OUTPUT_DIR}/step6_*.npy")
print(f"  统计: {OUTPUT_DIR}/step6_stats.json")
print(f"  图表: {FIGURE_DIR}/step6_*.png")
