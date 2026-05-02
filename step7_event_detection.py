"""
Step 7: 事件检测与同步
- 检测光电二极管边缘 (刺激onset)
- 使用滞后阈值法
- 提取刺激时间和类型
- 可视化事件标记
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

# 滞后阈值参数
THRESHOLD_HIGH = 0.6  # 高阈值 (检测上升沿)
THRESHOLD_LOW = 0.4   # 低阈值 (检测下降沿)
MIN_DURATION_MS = 50  # 最小事件持续时间 (ms)

print("=" * 60)
print("Step 7: 事件检测与同步")
print("=" * 60)

# 1. 加载数据
print("\n[1/4] 加载同步信号...")
photodiode = np.load(INPUT_DIR / 'step0_photodiode.npy')
stimcode = np.load(INPUT_DIR / 'step0_stimcode.npy')
groupid = np.load(INPUT_DIR / 'step0_groupid.npy')
time = np.load(INPUT_DIR / 'step0_time.npy')

n_samples = len(photodiode)
print(f"  采样点数: {n_samples}")
print(f"  持续时间: {n_samples / SAMPLING_RATE:.2f} 秒")

# 归一化光电二极管信号到 [0, 1]
photodiode_norm = (photodiode - np.min(photodiode)) / (np.max(photodiode) - np.min(photodiode))
print(f"  光电二极管范围: [{np.min(photodiode_norm):.3f}, {np.max(photodiode_norm):.3f}]")

# 2. 检测事件 (滞后阈值法)
print(f"\n[2/4] 使用滞后阈值法检测事件...")
print(f"  高阈值: {THRESHOLD_HIGH}")
print(f"  低阈值: {THRESHOLD_LOW}")
print(f"  最小持续时间: {MIN_DURATION_MS} ms")

min_samples = int(MIN_DURATION_MS * SAMPLING_RATE / 1000)

# 检测上升沿和下降沿
events = []
state = 'low'  # 初始状态
event_start = None

for i in range(1, n_samples):
    if state == 'low' and photodiode_norm[i] > THRESHOLD_HIGH:
        # 检测到上升沿
        event_start = i
        state = 'high'
    elif state == 'high' and photodiode_norm[i] < THRESHOLD_LOW:
        # 检测到下降沿
        if event_start is not None:
            duration = i - event_start
            if duration >= min_samples:
                # 记录事件
                events.append({
                    'onset_sample': event_start,
                    'offset_sample': i,
                    'onset_time': time[event_start],
                    'offset_time': time[i],
                    'duration_ms': duration / SAMPLING_RATE * 1000,
                    'stimcode': int(stimcode[event_start]),
                    'groupid': int(groupid[event_start]),
                })
        event_start = None
        state = 'low'

print(f"  检测到 {len(events)} 个事件")

# 3. 分析事件
print("\n[3/4] 分析事件...")

# 按StimCode分组
stimcode_counts = {}
for event in events:
    sc = event['stimcode']
    if sc not in stimcode_counts:
        stimcode_counts[sc] = 0
    stimcode_counts[sc] += 1

print(f"  StimCode分布:")
for sc, count in sorted(stimcode_counts.items()):
    print(f"    StimCode {sc}: {count} 个事件")

# 按GroupId分组
groupid_counts = {}
for event in events:
    gid = event['groupid']
    if gid not in groupid_counts:
        groupid_counts[gid] = 0
    groupid_counts[gid] += 1

print(f"  GroupId分布:")
for gid, count in sorted(groupid_counts.items()):
    print(f"    GroupId {gid}: {count} 个事件")

# 事件间隔统计
if len(events) > 1:
    intervals = []
    for i in range(1, len(events)):
        interval = events[i]['onset_time'] - events[i-1]['onset_time']
        intervals.append(interval)
    
    print(f"\n  事件间隔统计:")
    print(f"    平均间隔: {np.mean(intervals):.3f} 秒")
    print(f"    最小间隔: {np.min(intervals):.3f} 秒")
    print(f"    最大间隔: {np.max(intervals):.3f} 秒")

# 4. 保存结果
print("\n[4/4] 保存检测结果...")

# 转换numpy类型为Python原生类型
def convert_to_native(obj):
    if isinstance(obj, (np.integer, np.int32, np.int64)):
        return int(obj)
    elif isinstance(obj, (np.floating, np.float32, np.float64)):
        return float(obj)
    elif isinstance(obj, dict):
        return {convert_to_native(k): convert_to_native(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [convert_to_native(item) for item in obj]
    else:
        return obj

results = {
    'n_events': len(events),
    'sampling_rate': SAMPLING_RATE,
    'threshold_high': THRESHOLD_HIGH,
    'threshold_low': THRESHOLD_LOW,
    'min_duration_ms': MIN_DURATION_MS,
    'stimcode_counts': convert_to_native(stimcode_counts),
    'groupid_counts': convert_to_native(groupid_counts),
    'events': convert_to_native(events),
}

with open(OUTPUT_DIR / 'step7_events.json', 'w') as f:
    json.dump(results, f, indent=2)

# 保存事件onset时间数组
event_onsets = np.array([e['onset_sample'] for e in events])
event_times = np.array([e['onset_time'] for e in events])
np.save(OUTPUT_DIR / 'step7_event_onsets.npy', event_onsets)
np.save(OUTPUT_DIR / 'step7_event_times.npy', event_times)

print("  已保存到 data/ 目录")

# 5. 可视化
print("\n[5/5] 生成可视化图表...")

# 图1: 事件检测概览
fig, axes = plt.subplots(4, 1, figsize=(14, 10))

# 选择前60秒
time_limit = 60
sample_limit = int(time_limit * SAMPLING_RATE)
time_window = slice(0, sample_limit)
time_sec = time[time_window]

# 子图1: 光电二极管信号 + 阈值
axes[0].plot(time_sec, photodiode_norm[time_window], 'b-', linewidth=0.8, alpha=0.7)
axes[0].axhline(THRESHOLD_HIGH, color='r', linestyle='--', label=f'High threshold ({THRESHOLD_HIGH})')
axes[0].axhline(THRESHOLD_LOW, color='orange', linestyle='--', label=f'Low threshold ({THRESHOLD_LOW})')

# 标记检测到的事件
for event in events:
    if event['onset_time'] < time_limit:
        axes[0].axvline(event['onset_time'], color='g', alpha=0.3, linewidth=1)

axes[0].set_ylabel('Photodiode\n(normalized)')
axes[0].set_title('Event Detection', fontweight='bold')
axes[0].legend()
axes[0].grid(True, alpha=0.3)

# 子图2: StimCode
axes[1].plot(time_sec, stimcode[time_window], 'r-', linewidth=1)
for event in events:
    if event['onset_time'] < time_limit:
        axes[1].axvline(event['onset_time'], color='g', alpha=0.3, linewidth=1)
axes[1].set_ylabel('StimCode')
axes[1].grid(True, alpha=0.3)

# 子图3: GroupId
axes[2].plot(time_sec, groupid[time_window], 'purple', linewidth=1)
for event in events:
    if event['onset_time'] < time_limit:
        axes[2].axvline(event['onset_time'], color='g', alpha=0.3, linewidth=1)
axes[2].set_ylabel('GroupId')
axes[2].grid(True, alpha=0.3)

# 子图4: 事件标记
event_markers = np.zeros(sample_limit)
for event in events:
    if event['onset_sample'] < sample_limit:
        event_markers[event['onset_sample']] = 1
axes[3].plot(time_sec, event_markers, 'g-', linewidth=2)
axes[3].set_ylabel('Event Marker')
axes[3].set_xlabel('Time (s)')
axes[3].set_ylim([-0.1, 1.1])
axes[3].grid(True, alpha=0.3)

plt.suptitle('Step 7: Event Detection and Synchronization', fontsize=14, fontweight='bold')
plt.tight_layout()
plt.savefig(FIGURE_DIR / 'step7_events.png', dpi=150, bbox_inches='tight')
print(f"  已保存: {FIGURE_DIR / 'step7_events.png'}")

# 图2: 事件统计
fig, axes = plt.subplots(2, 2, figsize=(12, 8))

# 子图1: StimCode分布
stimcodes = sorted(stimcode_counts.keys())
counts = [stimcode_counts[sc] for sc in stimcodes]
axes[0, 0].bar(stimcodes, counts, alpha=0.7, edgecolor='black')
axes[0, 0].set_xlabel('StimCode')
axes[0, 0].set_ylabel('Count')
axes[0, 0].set_title('Event Count by StimCode')
axes[0, 0].grid(True, alpha=0.3, axis='y')

# 子图2: GroupId分布
groupids = sorted(groupid_counts.keys())
counts = [groupid_counts[gid] for gid in groupids]
axes[0, 1].bar(groupids, counts, alpha=0.7, edgecolor='black', color='orange')
axes[0, 1].set_xlabel('GroupId')
axes[0, 1].set_ylabel('Count')
axes[0, 1].set_title('Event Count by GroupId')
axes[0, 1].grid(True, alpha=0.3, axis='y')

# 子图3: 事件持续时间分布
durations = [e['duration_ms'] for e in events]
axes[1, 0].hist(durations, bins=30, alpha=0.7, edgecolor='black', color='green')
axes[1, 0].set_xlabel('Duration (ms)')
axes[1, 0].set_ylabel('Count')
axes[1, 0].set_title('Event Duration Distribution')
axes[1, 0].grid(True, alpha=0.3)

# 子图4: 事件间隔分布
if len(events) > 1:
    axes[1, 1].hist(intervals, bins=30, alpha=0.7, edgecolor='black', color='purple')
    axes[1, 1].set_xlabel('Inter-event Interval (s)')
    axes[1, 1].set_ylabel('Count')
    axes[1, 1].set_title('Inter-event Interval Distribution')
    axes[1, 1].grid(True, alpha=0.3)

plt.suptitle('Step 7: Event Statistics', fontsize=14, fontweight='bold')
plt.tight_layout()
plt.savefig(FIGURE_DIR / 'step7_event_stats.png', dpi=150, bbox_inches='tight')
print(f"  已保存: {FIGURE_DIR / 'step7_event_stats.png'}")

print("\n" + "=" * 60)
print("Step 7 完成!")
print("=" * 60)
print(f"\n输出文件:")
print(f"  事件: {OUTPUT_DIR}/step7_events.json")
print(f"  Onset: {OUTPUT_DIR}/step7_event_onsets.npy")
print(f"  图表: {FIGURE_DIR}/step7_*.png")
