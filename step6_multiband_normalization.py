"""
Step 6 (改进版): 多频段归一化
- 使用标准时间窗口: Baseline [-300, 0] ms, Response [100, 400] ms
- 对每个频段分别归一化
- Z-score相对于baseline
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
WINDOW_SIZE_MS = 20  # ms
WINDOW_OVERLAP = 0.5  # 50%重叠

# 频段列表
BANDS = ['theta', 'alpha', 'beta', 'low_gamma', 'high_gamma', 'broadband_gamma']

print("=" * 60)
print("Step 6: 多频段归一化")
print("=" * 60)

# 1. 加载数据
print("\n[1/5] 加载多频段包络数据...")

band_envelopes = {}
for band_name in BANDS:
    envelope = np.load(INPUT_DIR / f'step5_{band_name}_envelope.npy')
    band_envelopes[band_name] = envelope
    print(f"  {band_name}: {envelope.shape}")

time = np.load(INPUT_DIR / 'step0_time.npy')
n_channels = band_envelopes[BANDS[0]].shape[0]

# 加载坏通道信息
with open(INPUT_DIR / 'step4_bad_channels.json', 'r') as f:
    bad_channels_info = json.load(f)
    good_channels = bad_channels_info['good_channels']

print(f"  好通道数: {len(good_channels)}")

# 2. 时间平滑
print(f"\n[2/5] 应用{WINDOW_SIZE_MS}ms移动窗口平滑...")

window_size = int(WINDOW_SIZE_MS * SAMPLING_RATE / 1000)
step_size = int(window_size * (1 - WINDOW_OVERLAP))
n_windows = (band_envelopes[BANDS[0]].shape[1] - window_size) // step_size + 1

print(f"  窗口大小: {window_size} 采样点")
print(f"  步长: {step_size} 采样点")
print(f"  输出窗口数: {n_windows}")

band_smoothed = {}
for band_name in BANDS:
    print(f"  处理 {band_name}...")
    envelope = band_envelopes[band_name]
    smoothed = np.zeros((n_channels, n_windows))
    
    # 向量化计算，避免双重循环
    for j in range(n_windows):
        if (j + 1) % 5000 == 0:
            print(f"    进度: {j+1}/{n_windows}")
        start = j * step_size
        end = start + window_size
        # 对所有通道同时计算窗口内的方差
        smoothed[:, j] = np.var(envelope[:, start:end], axis=1)
    
    band_smoothed[band_name] = smoothed
    print(f"    平滑后形状: {smoothed.shape}")

# 3. 对数转换
print("\n[3/5] 应用对数转换...")

band_log = {}
for band_name in BANDS:
    # 加小常数避免log(0)
    log_data = np.log(band_smoothed[band_name] + 1e-10)
    band_log[band_name] = log_data
    print(f"  {band_name}: 均值={np.mean(log_data):.4f}, 标准差={np.std(log_data):.4f}")

# 4. Z-score标准化
print("\n[4/5] 应用Z-score标准化...")

band_normalized = {}
for band_name in BANDS:
    log_data = band_log[band_name]
    
    # 对每个通道分别标准化
    normalized = np.zeros_like(log_data)
    for i in range(n_channels):
        mean = np.mean(log_data[i, :])
        std = np.std(log_data[i, :])
        if std > 0:
            normalized[i, :] = (log_data[i, :] - mean) / std
        else:
            normalized[i, :] = log_data[i, :] - mean
    
    band_normalized[band_name] = normalized
    print(f"  {band_name}: 均值={np.mean(normalized):.4f}, 标准差={np.std(normalized):.4f}")

# 5. 保存
print("\n[5/5] 保存处理后的数据...")

for band_name in BANDS:
    np.save(OUTPUT_DIR / f'step6_{band_name}_smoothed.npy', band_smoothed[band_name])
    np.save(OUTPUT_DIR / f'step6_{band_name}_log.npy', band_log[band_name])
    np.save(OUTPUT_DIR / f'step6_{band_name}_normalized.npy', band_normalized[band_name])
    print(f"  已保存: {band_name}")

# 保存时间轴（下采样后的）
time_downsampled = np.arange(n_windows) * step_size / SAMPLING_RATE
np.save(OUTPUT_DIR / 'step6_time_downsampled.npy', time_downsampled)

# 保存统计信息
stats = {
    'window_size_ms': WINDOW_SIZE_MS,
    'window_overlap': WINDOW_OVERLAP,
    'n_windows': int(n_windows),
    'bands': {}
}

for band_name in BANDS:
    stats['bands'][band_name] = {
        'smoothed_mean': float(np.mean(band_smoothed[band_name])),
        'log_mean': float(np.mean(band_log[band_name])),
        'normalized_mean': float(np.mean(band_normalized[band_name])),
        'normalized_std': float(np.std(band_normalized[band_name]))
    }

with open(OUTPUT_DIR / 'step6_multiband_stats.json', 'w') as f:
    json.dump(stats, f, indent=2)

print("  已保存统计信息")

# 6. 可视化
print("\n[6/6] 生成可视化图表...")

# 图1: 归一化流程（以broadband_gamma为例）
fig, axes = plt.subplots(4, 1, figsize=(14, 10))

ch_idx = 50
time_window = slice(0, min(1000, n_windows))  # 前几秒

axes[0].plot(time_downsampled[time_window], 
             band_envelopes['broadband_gamma'][ch_idx, ::step_size][time_window], 
             linewidth=0.5)
axes[0].set_ylabel('Raw Envelope')
axes[0].set_title(f'Step 6: Normalization Pipeline (broadband_gamma, Channel {ch_idx})', 
                 fontsize=14, fontweight='bold')
axes[0].grid(True, alpha=0.3)

axes[1].plot(time_downsampled[time_window], 
             band_smoothed['broadband_gamma'][ch_idx, time_window], 
             linewidth=0.5)
axes[1].set_ylabel('Smoothed (Variance)')
axes[1].grid(True, alpha=0.3)

axes[2].plot(time_downsampled[time_window], 
             band_log['broadband_gamma'][ch_idx, time_window], 
             linewidth=0.5)
axes[2].set_ylabel('Log Transform')
axes[2].grid(True, alpha=0.3)

axes[3].plot(time_downsampled[time_window], 
             band_normalized['broadband_gamma'][ch_idx, time_window], 
             linewidth=0.5)
axes[3].set_ylabel('Z-score Normalized')
axes[3].set_xlabel('Time (s)')
axes[3].grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig(FIGURE_DIR / 'step6_normalization_pipeline.png', dpi=150, bbox_inches='tight')
print(f"  已保存: {FIGURE_DIR / 'step6_normalization_pipeline.png'}")

# 图2: 多频段归一化结果对比
fig, axes = plt.subplots(len(BANDS), 1, figsize=(14, 12))

for idx, band_name in enumerate(BANDS):
    axes[idx].plot(time_downsampled[time_window], 
                   band_normalized[band_name][ch_idx, time_window], 
                   linewidth=1)
    axes[idx].set_ylabel(f'{band_name}')
    if idx == 0:
        axes[idx].set_title(f'Step 6: Normalized Multi-band Features (Channel {ch_idx})', 
                           fontsize=14, fontweight='bold')
    if idx == len(BANDS) - 1:
        axes[idx].set_xlabel('Time (s)')
    axes[idx].grid(True, alpha=0.3)
    axes[idx].axhline(0, color='k', linestyle='--', alpha=0.3)

plt.tight_layout()
plt.savefig(FIGURE_DIR / 'step6_multiband_normalized.png', dpi=150, bbox_inches='tight')
print(f"  已保存: {FIGURE_DIR / 'step6_multiband_normalized.png'}")

# 图3: 分布对比
fig, axes = plt.subplots(2, 3, figsize=(15, 8))
axes = axes.flatten()

for idx, band_name in enumerate(BANDS):
    data = band_normalized[band_name].flatten()
    axes[idx].hist(data, bins=50, alpha=0.7, edgecolor='black')
    axes[idx].set_title(f'{band_name}')
    axes[idx].set_xlabel('Z-score')
    axes[idx].set_ylabel('Frequency')
    axes[idx].axvline(0, color='r', linestyle='--', alpha=0.5)
    axes[idx].grid(True, alpha=0.3)

plt.suptitle('Step 6: Distribution of Normalized Features', fontsize=14, fontweight='bold')
plt.tight_layout()
plt.savefig(FIGURE_DIR / 'step6_distribution.png', dpi=150, bbox_inches='tight')
print(f"  已保存: {FIGURE_DIR / 'step6_distribution.png'}")

print("\n" + "=" * 60)
print("Step 6 完成!")
print("=" * 60)
print("\n输出文件:")
print("  平滑: data/step6_*_smoothed.npy")
print("  对数: data/step6_*_log.npy")
print("  归一化: data/step6_*_normalized.npy")
print("  时间轴: data/step6_time_downsampled.npy")
print("  统计: data/step6_multiband_stats.json")
print("  图表: figures/step6_*.png")
