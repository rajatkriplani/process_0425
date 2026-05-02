"""
Step 8: 试次分割
- 根据刺激onset分割试次
- 提取基线期 (-300ms to 0ms) 和响应期 (100ms to 400ms)
- 计算试次平均
- 可视化ERP和试次热图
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

# 试次窗口参数 (相对于刺激onset)
BASELINE_START_MS = -300  # ms
BASELINE_END_MS = 0       # ms
RESPONSE_START_MS = 100   # ms
RESPONSE_END_MS = 400     # ms
TRIAL_START_MS = -500     # ms (完整试次窗口)
TRIAL_END_MS = 800        # ms

print("=" * 60)
print("Step 8: 试次分割")
print("=" * 60)

# 1. 加载数据
print("\n[1/5] 加载数据...")
ecog_normalized = np.load(INPUT_DIR / 'step6_normalized.npy')
time_orig = np.load(INPUT_DIR / 'step0_time.npy')

# 加载事件信息
with open(INPUT_DIR / 'step7_events.json', 'r') as f:
    event_info = json.load(f)
events = event_info['events']

# 加载坏通道信息
with open(INPUT_DIR / 'step4_bad_channels.json', 'r') as f:
    bad_channel_info = json.load(f)
good_channels = np.array(bad_channel_info['good_channels'])

# 加载窗口信息
with open(INPUT_DIR / 'step6_stats.json', 'r') as f:
    step6_stats = json.load(f)
window_samples = step6_stats['window_samples']
step_samples = step6_stats['step_samples']

n_channels, n_windows = ecog_normalized.shape
print(f"  归一化数据形状: {ecog_normalized.shape}")
print(f"  事件数: {len(events)}")
print(f"  好通道数: {len(good_channels)}")

# 2. 计算试次窗口参数
print("\n[2/5] 计算试次窗口参数...")

# 将时间转换为窗口索引
def ms_to_window_idx(ms):
    samples = int(ms * SAMPLING_RATE / 1000)
    return samples // step_samples

baseline_start_idx = ms_to_window_idx(BASELINE_START_MS)
baseline_end_idx = ms_to_window_idx(BASELINE_END_MS)
response_start_idx = ms_to_window_idx(RESPONSE_START_MS)
response_end_idx = ms_to_window_idx(RESPONSE_END_MS)
trial_start_idx = ms_to_window_idx(TRIAL_START_MS)
trial_end_idx = ms_to_window_idx(TRIAL_END_MS)

trial_length = trial_end_idx - trial_start_idx

print(f"  基线期窗口: [{baseline_start_idx}, {baseline_end_idx}]")
print(f"  响应期窗口: [{response_start_idx}, {response_end_idx}]")
print(f"  完整试次窗口: [{trial_start_idx}, {trial_end_idx}]")
print(f"  试次长度: {trial_length} 窗口")

# 3. 分割试次
print("\n[3/5] 分割试次...")

trials = []
trial_info = []

for event_idx, event in enumerate(events):
    # 将事件onset转换为窗口索引
    onset_sample = event['onset_sample']
    onset_window = onset_sample // step_samples
    
    # 计算试次窗口范围
    trial_start = onset_window + trial_start_idx
    trial_end = onset_window + trial_end_idx
    
    # 检查边界
    if trial_start >= 0 and trial_end < n_windows:
        trial_data = ecog_normalized[:, trial_start:trial_end]
        trials.append(trial_data)
        
        trial_info.append({
            'trial_idx': event_idx,
            'onset_sample': event['onset_sample'],
            'onset_time': event['onset_time'],
            'stimcode': event['stimcode'],
            'groupid': event['groupid'],
            'window_start': int(trial_start),
            'window_end': int(trial_end),
        })

trials = np.array(trials)  # shape: (n_trials, n_channels, trial_length)
print(f"  有效试次数: {len(trials)}")
print(f"  试次数据形状: {trials.shape}")

# 4. 计算试次平均和基线校正
print("\n[4/5] 计算试次平均...")

# 按StimCode分组
stimcode_trials = {}
for idx, info in enumerate(trial_info):
    sc = info['stimcode']
    if sc not in stimcode_trials:
        stimcode_trials[sc] = []
    stimcode_trials[sc].append(idx)

print(f"  StimCode分组:")
for sc, indices in sorted(stimcode_trials.items()):
    print(f"    StimCode {sc}: {len(indices)} 个试次")

# 计算每个StimCode的平均
trial_averages = {}
for sc, indices in stimcode_trials.items():
    sc_trials = trials[indices, :, :]  # (n_trials, n_channels, trial_length)
    trial_averages[sc] = np.mean(sc_trials, axis=0)  # (n_channels, trial_length)

# 5. 保存结果
print("\n[5/5] 保存结果...")

np.save(OUTPUT_DIR / 'step8_trials.npy', trials)

with open(OUTPUT_DIR / 'step8_trial_info.json', 'w') as f:
    json.dump({
        'n_trials': len(trials),
        'trial_length': trial_length,
        'baseline_window': [baseline_start_idx, baseline_end_idx],
        'response_window': [response_start_idx, response_end_idx],
        'trial_window': [trial_start_idx, trial_end_idx],
        'stimcode_trials': {str(k): v for k, v in stimcode_trials.items()},
        'trial_info': trial_info,
    }, f, indent=2)

# 保存平均试次
for sc, avg_data in trial_averages.items():
    np.save(OUTPUT_DIR / f'step8_average_stimcode_{sc}.npy', avg_data)

print("  已保存到 data/ 目录")

# 6. 可视化
print("\n[6/6] 生成可视化图表...")

# 创建试次时间轴 (ms)
trial_time_ms = np.linspace(TRIAL_START_MS, TRIAL_END_MS, trial_length)

# 图1: 试次平均 (ERP)
fig, axes = plt.subplots(len(stimcode_trials), 1, figsize=(14, 3 * len(stimcode_trials)))
if len(stimcode_trials) == 1:
    axes = [axes]

for idx, (sc, avg_data) in enumerate(sorted(trial_averages.items())):
    # 选择几个好通道绘制
    example_channels = good_channels[:10]
    
    for ch in example_channels:
        axes[idx].plot(trial_time_ms, avg_data[ch, :], linewidth=1, alpha=0.7, label=f'Ch {ch+1}')
    
    # 标记基线期和响应期
    axes[idx].axvspan(BASELINE_START_MS, BASELINE_END_MS, alpha=0.2, color='blue', label='Baseline')
    axes[idx].axvspan(RESPONSE_START_MS, RESPONSE_END_MS, alpha=0.2, color='red', label='Response')
    axes[idx].axvline(0, color='k', linestyle='--', linewidth=2, label='Stimulus Onset')
    axes[idx].axhline(0, color='gray', linestyle=':', alpha=0.5)
    
    axes[idx].set_ylabel('Z-score')
    axes[idx].set_title(f'Trial Average - StimCode {sc} (n={len(stimcode_trials[sc])} trials)', fontweight='bold')
    axes[idx].grid(True, alpha=0.3)
    if idx == 0:
        axes[idx].legend(bbox_to_anchor=(1.05, 1), loc='upper left', fontsize=8)
    if idx == len(stimcode_trials) - 1:
        axes[idx].set_xlabel('Time (ms)')

plt.suptitle('Step 8: Trial-Averaged Responses (ERP)', fontsize=14, fontweight='bold')
plt.tight_layout()
plt.savefig(FIGURE_DIR / 'step8_trial_average.png', dpi=150, bbox_inches='tight')
print(f"  已保存: {FIGURE_DIR / 'step8_trial_average.png'}")

# 图2: 单个StimCode的热图
if len(stimcode_trials) > 0:
    sc_example = sorted(stimcode_trials.keys())[0]
    sc_trials = trials[stimcode_trials[sc_example], :, :]
    
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    
    # 子图1: 所有试次的热图 (选择一个好通道)
    ch_example = good_channels[0]
    im1 = axes[0, 0].imshow(sc_trials[:, ch_example, :], aspect='auto', cmap='RdBu_r', 
                            vmin=-3, vmax=3, interpolation='nearest')
    axes[0, 0].axvline(-trial_start_idx, color='k', linestyle='--', linewidth=2)
    axes[0, 0].set_xlabel('Time Window')
    axes[0, 0].set_ylabel('Trial Index')
    axes[0, 0].set_title(f'Single Channel Trials (Ch {ch_example+1}, StimCode {sc_example})')
    plt.colorbar(im1, ax=axes[0, 0], label='Z-score')
    
    # 子图2: 所有通道的平均 (选择几个试次)
    n_example_trials = min(5, len(sc_trials))
    for t in range(n_example_trials):
        axes[0, 1].plot(trial_time_ms, sc_trials[t, ch_example, :], linewidth=1, alpha=0.7, label=f'Trial {t+1}')
    axes[0, 1].axvline(0, color='k', linestyle='--', linewidth=2)
    axes[0, 1].axhline(0, color='gray', linestyle=':', alpha=0.5)
    axes[0, 1].set_xlabel('Time (ms)')
    axes[0, 1].set_ylabel('Z-score')
    axes[0, 1].set_title(f'Example Trials (Ch {ch_example+1}, StimCode {sc_example})')
    axes[0, 1].legend()
    axes[0, 1].grid(True, alpha=0.3)
    
    # 子图3: 所有好通道的平均热图
    avg_data = trial_averages[sc_example]
    im3 = axes[1, 0].imshow(avg_data[good_channels, :], aspect='auto', cmap='RdBu_r',
                            vmin=-2, vmax=2, interpolation='nearest')
    axes[1, 0].axvline(-trial_start_idx, color='k', linestyle='--', linewidth=2)
    axes[1, 0].set_xlabel('Time Window')
    axes[1, 0].set_ylabel('Good Channel Index')
    axes[1, 0].set_title(f'All Good Channels Average (StimCode {sc_example})')
    plt.colorbar(im3, ax=axes[1, 0], label='Z-score')
    
    # 子图4: 基线期 vs 响应期对比
    baseline_idx_abs = baseline_start_idx - trial_start_idx
    baseline_end_idx_abs = baseline_end_idx - trial_start_idx
    response_start_idx_abs = response_start_idx - trial_start_idx
    response_end_idx_abs = response_end_idx - trial_start_idx
    
    baseline_mean = np.mean(avg_data[good_channels, baseline_idx_abs:baseline_end_idx_abs], axis=1)
    response_mean = np.mean(avg_data[good_channels, response_start_idx_abs:response_end_idx_abs], axis=1)
    
    axes[1, 1].scatter(baseline_mean, response_mean, alpha=0.6, s=30)
    axes[1, 1].plot([-3, 3], [-3, 3], 'k--', alpha=0.5)
    axes[1, 1].axhline(0, color='gray', linestyle=':', alpha=0.5)
    axes[1, 1].axvline(0, color='gray', linestyle=':', alpha=0.5)
    axes[1, 1].set_xlabel('Baseline Mean Z-score')
    axes[1, 1].set_ylabel('Response Mean Z-score')
    axes[1, 1].set_title(f'Baseline vs Response (StimCode {sc_example})')
    axes[1, 1].grid(True, alpha=0.3)
    axes[1, 1].set_aspect('equal')
    
    plt.suptitle(f'Step 8: Trial Analysis - StimCode {sc_example}', fontsize=14, fontweight='bold')
    plt.tight_layout()
    plt.savefig(FIGURE_DIR / 'step8_trial_heatmap.png', dpi=150, bbox_inches='tight')
    print(f"  已保存: {FIGURE_DIR / 'step8_trial_heatmap.png'}")

print("\n" + "=" * 60)
print("Step 8 完成!")
print("=" * 60)
print(f"\n输出文件:")
print(f"  试次: {OUTPUT_DIR}/step8_trials.npy")
print(f"  信息: {OUTPUT_DIR}/step8_trial_info.json")
print(f"  平均: {OUTPUT_DIR}/step8_average_stimcode_*.npy")
print(f"  图表: {FIGURE_DIR}/step8_*.png")
