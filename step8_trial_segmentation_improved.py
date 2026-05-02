"""
Step 8 (改进版): 试次分割与Baseline归一化
- 使用标准时间窗口: Baseline [-300, 0] ms, Response [100, 400] ms
- 对每个频段分别处理
- 相对于baseline进行Z-score归一化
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
WINDOW_SIZE_MS = 20  # ms (与step6一致)
WINDOW_OVERLAP = 0.5

# 时间窗口定义（毫秒）
BASELINE_WINDOW = (-300, 0)  # 刺激前300ms
RESPONSE_WINDOW = (100, 400)  # 刺激后100-400ms
FULL_WINDOW = (-500, 1000)  # 完整窗口用于可视化

# 频段列表
BANDS = ['theta', 'alpha', 'beta', 'low_gamma', 'high_gamma', 'broadband_gamma']

print("=" * 60)
print("Step 8: 试次分割与Baseline归一化")
print("=" * 60)

# 1. 加载数据
print("\n[1/6] 加载数据...")

# 加载归一化后的多频段数据
band_data = {}
for band_name in BANDS:
    data = np.load(INPUT_DIR / f'step6_{band_name}_normalized.npy')
    band_data[band_name] = data
    print(f"  {band_name}: {data.shape}")

time_downsampled = np.load(INPUT_DIR / 'step6_time_downsampled.npy')

# 加载事件信息
with open(INPUT_DIR / 'step7_events.json', 'r') as f:
    events_info = json.load(f)
    events = events_info['events']

# 加载时间偏移校正
with open(INPUT_DIR / 'step4_time_offset.json', 'r') as f:
    offset_info = json.load(f)
    time_offset_samples = offset_info['optimal_lag_samples']

print(f"  事件数: {len(events)}")
print(f"  时间偏移: {time_offset_samples} samples ({time_offset_samples/SAMPLING_RATE*1000:.2f} ms)")

# 加载坏通道信息
with open(INPUT_DIR / 'step4_bad_channels.json', 'r') as f:
    bad_channels_info = json.load(f)
    good_channels = bad_channels_info['good_channels']

print(f"  好通道数: {len(good_channels)}")

# 2. 计算时间窗口参数
print("\n[2/6] 计算时间窗口参数...")

# 下采样率
step_size = int(WINDOW_SIZE_MS * SAMPLING_RATE / 1000 * (1 - WINDOW_OVERLAP))
downsampled_rate = SAMPLING_RATE / step_size

# 转换时间窗口到下采样后的索引
baseline_start_idx = int(BASELINE_WINDOW[0] / 1000 * downsampled_rate)
baseline_end_idx = int(BASELINE_WINDOW[1] / 1000 * downsampled_rate)
response_start_idx = int(RESPONSE_WINDOW[0] / 1000 * downsampled_rate)
response_end_idx = int(RESPONSE_WINDOW[1] / 1000 * downsampled_rate)
full_start_idx = int(FULL_WINDOW[0] / 1000 * downsampled_rate)
full_end_idx = int(FULL_WINDOW[1] / 1000 * downsampled_rate)

trial_length = full_end_idx - full_start_idx

print(f"  下采样率: {downsampled_rate:.2f} Hz")
print(f"  Baseline窗口: [{baseline_start_idx}, {baseline_end_idx}] ({BASELINE_WINDOW[0]}, {BASELINE_WINDOW[1]} ms)")
print(f"  Response窗口: [{response_start_idx}, {response_end_idx}] ({RESPONSE_WINDOW[0]}, {RESPONSE_WINDOW[1]} ms)")
print(f"  完整窗口: [{full_start_idx}, {full_end_idx}] ({FULL_WINDOW[0]}, {FULL_WINDOW[1]} ms)")
print(f"  试次长度: {trial_length} 窗口")

# 3. 分割试次
print("\n[3/6] 分割试次...")

n_channels = band_data[BANDS[0]].shape[0]
band_trials = {}

for band_name in BANDS:
    print(f"  处理 {band_name}...")
    data = band_data[band_name]
    trials = []
    
    for event in events:
        # 应用时间偏移校正
        onset_sample = event['onset_sample'] + time_offset_samples
        
        # 转换到下采样后的索引
        onset_idx = int(onset_sample / step_size)
        
        # 提取试次窗口
        trial_start = onset_idx + full_start_idx
        trial_end = onset_idx + full_end_idx
        
        # 检查边界
        if trial_start >= 0 and trial_end < data.shape[1]:
            trial = data[:, trial_start:trial_end]
            trials.append(trial)
    
    trials_array = np.array(trials)  # (n_trials, n_channels, trial_length)
    band_trials[band_name] = trials_array
    print(f"    有效试次: {len(trials)}, 形状: {trials_array.shape}")

n_valid_trials = len(band_trials[BANDS[0]])

# 4. Baseline归一化
print("\n[4/6] 相对于Baseline归一化...")

band_trials_baseline_norm = {}

for band_name in BANDS:
    print(f"  处理 {band_name}...")
    trials = band_trials[band_name]
    normalized_trials = np.zeros_like(trials)
    
    for i in range(n_valid_trials):
        for ch in range(n_channels):
            # 提取baseline
            baseline = trials[i, ch, baseline_start_idx - full_start_idx : baseline_end_idx - full_start_idx]
            baseline_mean = np.mean(baseline)
            baseline_std = np.std(baseline)
            
            # Z-score归一化
            if baseline_std > 0:
                normalized_trials[i, ch, :] = (trials[i, ch, :] - baseline_mean) / baseline_std
            else:
                normalized_trials[i, ch, :] = trials[i, ch, :] - baseline_mean
    
    band_trials_baseline_norm[band_name] = normalized_trials
    print(f"    归一化后均值: {np.mean(normalized_trials):.4f}")
    print(f"    归一化后标准差: {np.std(normalized_trials):.4f}")

# 5. 计算试次平均
print("\n[5/6] 计算试次平均...")

band_averages = {}
for band_name in BANDS:
    avg = np.mean(band_trials_baseline_norm[band_name], axis=0)  # (n_channels, trial_length)
    band_averages[band_name] = avg
    print(f"  {band_name}: {avg.shape}")

# 6. 保存
print("\n[6/6] 保存结果...")

for band_name in BANDS:
    np.save(OUTPUT_DIR / f'step8_{band_name}_trials.npy', band_trials_baseline_norm[band_name])
    np.save(OUTPUT_DIR / f'step8_{band_name}_average.npy', band_averages[band_name])
    print(f"  已保存: {band_name}")

# 保存试次信息
trial_info = {
    'n_trials': int(n_valid_trials),
    'n_channels': int(n_channels),
    'trial_length': int(trial_length),
    'baseline_window_ms': BASELINE_WINDOW,
    'response_window_ms': RESPONSE_WINDOW,
    'full_window_ms': FULL_WINDOW,
    'baseline_indices': [int(baseline_start_idx - full_start_idx), int(baseline_end_idx - full_start_idx)],
    'response_indices': [int(response_start_idx - full_start_idx), int(response_end_idx - full_start_idx)],
    'time_offset_samples': int(time_offset_samples),
    'downsampled_rate': float(downsampled_rate)
}

with open(OUTPUT_DIR / 'step8_trial_info.json', 'w') as f:
    json.dump(trial_info, f, indent=2)

print("  已保存试次信息")

# 7. 可视化
print("\n[7/7] 生成可视化图表...")

# 创建时间轴（相对于刺激onset）
trial_time = np.linspace(FULL_WINDOW[0], FULL_WINDOW[1], trial_length)

# 图1: 多频段试次平均（单通道）
fig, axes = plt.subplots(len(BANDS), 1, figsize=(14, 12))

ch_idx = 50
for idx, band_name in enumerate(BANDS):
    avg = band_averages[band_name][ch_idx, :]
    axes[idx].plot(trial_time, avg, linewidth=2)
    axes[idx].axvline(0, color='r', linestyle='--', alpha=0.5, label='Stimulus Onset')
    axes[idx].axvspan(BASELINE_WINDOW[0], BASELINE_WINDOW[1], alpha=0.2, color='blue', label='Baseline')
    axes[idx].axvspan(RESPONSE_WINDOW[0], RESPONSE_WINDOW[1], alpha=0.2, color='green', label='Response')
    axes[idx].set_ylabel(f'{band_name}\\nZ-score')
    axes[idx].grid(True, alpha=0.3)
    if idx == 0:
        axes[idx].set_title(f'Step 8: Trial-averaged Response (Channel {ch_idx})', 
                           fontsize=14, fontweight='bold')
        axes[idx].legend(loc='upper right')
    if idx == len(BANDS) - 1:
        axes[idx].set_xlabel('Time relative to stimulus (ms)')

plt.tight_layout()
plt.savefig(FIGURE_DIR / 'step8_multiband_average.png', dpi=150, bbox_inches='tight')
print(f"  已保存: {FIGURE_DIR / 'step8_multiband_average.png'}")

# 图2: Broadband gamma热图（所有通道）
fig, axes = plt.subplots(1, 1, figsize=(12, 10))

heatmap_data = band_averages['broadband_gamma'][good_channels, :]
im = axes.imshow(heatmap_data, aspect='auto', cmap='RdBu_r', 
                 extent=[FULL_WINDOW[0], FULL_WINDOW[1], len(good_channels), 0],
                 vmin=-2, vmax=2)
axes.axvline(0, color='white', linestyle='--', linewidth=2, label='Stimulus Onset')
axes.axvline(BASELINE_WINDOW[0], color='blue', linestyle='--', alpha=0.5)
axes.axvline(BASELINE_WINDOW[1], color='blue', linestyle='--', alpha=0.5)
axes.axvline(RESPONSE_WINDOW[0], color='green', linestyle='--', alpha=0.5)
axes.axvline(RESPONSE_WINDOW[1], color='green', linestyle='--', alpha=0.5)
axes.set_xlabel('Time relative to stimulus (ms)')
axes.set_ylabel('Good Channel Index')
axes.set_title('Step 8: Broadband Gamma Response Heatmap (Good Channels)', 
              fontsize=14, fontweight='bold')
plt.colorbar(im, ax=axes, label='Z-score')

plt.tight_layout()
plt.savefig(FIGURE_DIR / 'step8_broadband_gamma_heatmap.png', dpi=150, bbox_inches='tight')
print(f"  已保存: {FIGURE_DIR / 'step8_broadband_gamma_heatmap.png'}")

# 图3: Response vs Baseline对比（broadband gamma）
fig, axes = plt.subplots(1, 2, figsize=(14, 6))

# 提取baseline和response数据
trials = band_trials_baseline_norm['broadband_gamma']
baseline_data = trials[:, good_channels, baseline_start_idx - full_start_idx : baseline_end_idx - full_start_idx]
response_data = trials[:, good_channels, response_start_idx - full_start_idx : response_end_idx - full_start_idx]

baseline_mean = np.mean(baseline_data, axis=(0, 2))  # 平均跨试次和时间
response_mean = np.mean(response_data, axis=(0, 2))

# 子图1: 散点图
axes[0].scatter(baseline_mean, response_mean, alpha=0.5)
axes[0].plot([-3, 3], [-3, 3], 'r--', alpha=0.5, label='y=x')
axes[0].set_xlabel('Baseline Mean (Z-score)')
axes[0].set_ylabel('Response Mean (Z-score)')
axes[0].set_title('Baseline vs Response (Broadband Gamma)')
axes[0].legend()
axes[0].grid(True, alpha=0.3)

# 子图2: 直方图对比
axes[1].hist(baseline_mean, bins=30, alpha=0.5, label='Baseline', edgecolor='black')
axes[1].hist(response_mean, bins=30, alpha=0.5, label='Response', edgecolor='black')
axes[1].set_xlabel('Mean Z-score')
axes[1].set_ylabel('Frequency')
axes[1].set_title('Distribution Comparison')
axes[1].legend()
axes[1].grid(True, alpha=0.3)

plt.suptitle('Step 8: Baseline vs Response Analysis', fontsize=14, fontweight='bold')
plt.tight_layout()
plt.savefig(FIGURE_DIR / 'step8_baseline_vs_response.png', dpi=150, bbox_inches='tight')
print(f"  已保存: {FIGURE_DIR / 'step8_baseline_vs_response.png'}")

print("\n" + "=" * 60)
print("Step 8 完成!")
print("=" * 60)
print("\n输出文件:")
print("  试次: data/step8_*_trials.npy")
print("  平均: data/step8_*_average.npy")
print("  信息: data/step8_trial_info.json")
print("  图表: figures/step8_*.png")
print(f"\n关键参数:")
print(f"  有效试次数: {n_valid_trials}")
print(f"  Baseline窗口: {BASELINE_WINDOW} ms")
print(f"  Response窗口: {RESPONSE_WINDOW} ms")
print(f"  时间偏移校正: {time_offset_samples} samples")
