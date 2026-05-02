"""
最终对齐方案：使用GroupId跳变和视频亮度跳变建立ECoG与视频帧的映射
"""

import numpy as np
import scipy.io as sio
import matplotlib.pyplot as plt
from pathlib import Path

print("=" * 70)
print("ECoG-视频最终对齐")
print("=" * 70)

# 创建输出目录
output_dir = Path('alignment')
output_dir.mkdir(exist_ok=True)

# ============================================================================
# 1. 加载ECoG数据
# ============================================================================
print("\n1. 加载ECoG数据")
print("-" * 70)

mat_data = sio.loadmat('../data/Walk.mat')
data = mat_data['y']
sr = int(mat_data['SR'][0, 0])

groupid = data[161, :]
print(f"  采样率: {sr} Hz")
print(f"  数据长度: {len(groupid)} 采样点 ({len(groupid)/sr:.2f} 秒)")

# 检测GroupId跳变
diff = np.diff(groupid)
ecog_rising = np.where(diff == 1)[0] + 1  # 视频片段开始
ecog_falling = np.where(diff == -1)[0] + 1  # 视频片段结束

print(f"\n  检测到 {len(ecog_rising)} 个视频片段")
print(f"  片段平均时长: {np.mean((ecog_falling - ecog_rising) / sr):.3f} 秒")

# ============================================================================
# 2. 加载视频亮度跳变数据
# ============================================================================
print("\n2. 加载视频亮度跳变数据")
print("-" * 70)

video_edges = np.load(output_dir / 'video_edges.npy')
video_rising = np.load(output_dir / 'video_rising_edges.npy')
video_falling = np.load(output_dir / 'video_falling_edges.npy')
video_info = np.load(output_dir / 'video_info.npy', allow_pickle=True).item()

fps = video_info['fps']
total_frames = video_info['total_frames']

print(f"  视频帧率: {fps} fps")
print(f"  总帧数: {total_frames}")
print(f"  检测到 {len(video_rising)} 个亮度上升（暗→亮）")
print(f"  检测到 {len(video_falling)} 个亮度下降（亮→暗）")

# 视频片段应该是：亮→暗（开始），暗→亮（结束）
# 所以 video_falling 是开始，video_rising 是结束
print(f"\n  注意: 视频片段定义为 亮→暗（开始）到 暗→亮（结束）")

# ============================================================================
# 3. 建立对齐映射
# ============================================================================
print("\n3. 建立对齐映射")
print("-" * 70)

if len(ecog_rising) != len(video_falling):
    print(f"  警告: ECoG片段数({len(ecog_rising)}) != 视频片段数({len(video_falling)})")
    n_segments = min(len(ecog_rising), len(video_falling))
    print(f"  将使用前 {n_segments} 个片段")
else:
    n_segments = len(ecog_rising)
    print(f"  ✓ 片段数量匹配: {n_segments} 个")

# 创建映射表
alignment_map = []
for i in range(n_segments):
    segment_info = {
        'segment_id': i,
        'ecog_start_sample': ecog_rising[i],
        'ecog_end_sample': ecog_falling[i],
        'ecog_start_time': ecog_rising[i] / sr,
        'ecog_end_time': ecog_falling[i] / sr,
        'video_start_frame': video_falling[i],  # 亮→暗是开始
        'video_end_frame': video_rising[i],     # 暗→亮是结束
        'video_start_time': video_falling[i] / fps,
        'video_end_time': video_rising[i] / fps,
    }
    alignment_map.append(segment_info)

# 保存映射表
np.save(output_dir / 'alignment_map.npy', alignment_map)
print(f"\n  已保存对齐映射表: {output_dir}/alignment_map.npy")

# 显示前5个片段的映射
print(f"\n  前5个片段的对齐信息:")
for i in range(min(5, n_segments)):
    seg = alignment_map[i]
    print(f"\n  片段 {i+1}:")
    print(f"    ECoG: 采样点 {seg['ecog_start_sample']}-{seg['ecog_end_sample']} ({seg['ecog_start_time']:.3f}s - {seg['ecog_end_time']:.3f}s)")
    print(f"    视频: 帧 {seg['video_start_frame']}-{seg['video_end_frame']} ({seg['video_start_time']:.3f}s - {seg['video_end_time']:.3f}s)")

# ============================================================================
# 4. 验证对齐质量
# ============================================================================
print("\n4. 验证对齐质量")
print("-" * 70)

ecog_durations = [(seg['ecog_end_time'] - seg['ecog_start_time']) for seg in alignment_map]
video_durations = [(seg['video_end_time'] - seg['video_start_time']) for seg in alignment_map]

print(f"\n  ECoG片段时长:")
print(f"    平均: {np.mean(ecog_durations):.3f} 秒")
print(f"    标准差: {np.std(ecog_durations):.3f} 秒")
print(f"    范围: [{np.min(ecog_durations):.3f}, {np.max(ecog_durations):.3f}] 秒")

print(f"\n  视频片段时长:")
print(f"    平均: {np.mean(video_durations):.3f} 秒")
print(f"    标准差: {np.std(video_durations):.3f} 秒")
print(f"    范围: [{np.min(video_durations):.3f}, {np.max(video_durations):.3f}] 秒")

# 计算时长差异
duration_diffs = [abs(e - v) for e, v in zip(ecog_durations, video_durations)]
print(f"\n  时长差异:")
print(f"    平均: {np.mean(duration_diffs)*1000:.1f} ms")
print(f"    最大: {np.max(duration_diffs)*1000:.1f} ms")

if np.mean(duration_diffs) < 0.1:  # 小于100ms
    print(f"    ✓ 对齐质量良好（平均差异 < 100ms）")
else:
    print(f"    ⚠ 对齐质量一般（平均差异 >= 100ms）")

# ============================================================================
# 5. 可视化对齐结果
# ============================================================================
print("\n5. 生成可视化")
print("-" * 70)

fig, axes = plt.subplots(3, 1, figsize=(16, 10))

# 子图1: ECoG GroupId信号
ax1 = axes[0]
time_ecog = np.arange(len(groupid)) / sr
ax1.plot(time_ecog, groupid, 'b-', linewidth=0.5)
for i in range(min(20, n_segments)):
    ax1.axvline(alignment_map[i]['ecog_start_time'], color='g', alpha=0.3, linewidth=1)
    ax1.axvline(alignment_map[i]['ecog_end_time'], color='r', alpha=0.3, linewidth=1)
ax1.set_xlabel('Time (s)')
ax1.set_ylabel('GroupId')
ax1.set_title(f'ECoG GroupId Signal (Green=Start, Red=End, showing first 20/{n_segments} segments)')
ax1.grid(True, alpha=0.3)

# 子图2: 视频亮度信号
ax2 = axes[1]
frame_brightness = np.load(output_dir / 'video_frame_brightness.npy')
time_video = np.arange(len(frame_brightness)) / fps
ax2.plot(time_video, frame_brightness, 'orange', linewidth=0.5)
for i in range(min(20, n_segments)):
    ax2.axvline(alignment_map[i]['video_start_time'], color='g', alpha=0.3, linewidth=1)
    ax2.axvline(alignment_map[i]['video_end_time'], color='r', alpha=0.3, linewidth=1)
ax2.set_xlabel('Time (s)')
ax2.set_ylabel('Brightness')
ax2.set_title(f'Video Corner Brightness (Green=Start, Red=End, showing first 20/{n_segments} segments)')
ax2.grid(True, alpha=0.3)

# 子图3: 时长对比
ax3 = axes[2]
segment_ids = np.arange(n_segments)
ax3.plot(segment_ids, ecog_durations, 'b.-', label='ECoG duration', markersize=3)
ax3.plot(segment_ids, video_durations, 'r.-', label='Video duration', markersize=3)
ax3.set_xlabel('Segment ID')
ax3.set_ylabel('Duration (s)')
ax3.set_title('Segment Duration Comparison')
ax3.legend()
ax3.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig(output_dir / 'final_alignment.png', dpi=150, bbox_inches='tight')
print(f"  已保存: {output_dir}/final_alignment.png")

# ============================================================================
# 6. 生成对齐报告
# ============================================================================
print("\n6. 生成对齐报告")
print("-" * 70)

report = f"""# ECoG-视频对齐报告

## 数据概览

### ECoG数据
- 采样率: {sr} Hz
- 总时长: {len(groupid)/sr:.2f} 秒
- 检测到的视频片段: {len(ecog_rising)} 个

### 视频数据
- 帧率: {fps} fps
- 总帧数: {total_frames}
- 总时长: {total_frames/fps:.2f} 秒
- 检测到的亮度跳变片段: {len(video_rising)} 个

## 对齐结果

- 成功对齐的片段数: {n_segments}
- 对齐方法: 使用GroupId跳变和视频左下角亮度跳变

### 片段时长统计

**ECoG片段:**
- 平均时长: {np.mean(ecog_durations):.3f} 秒
- 标准差: {np.std(ecog_durations):.3f} 秒
- 范围: [{np.min(ecog_durations):.3f}, {np.max(ecog_durations):.3f}] 秒

**视频片段:**
- 平均时长: {np.mean(video_durations):.3f} 秒
- 标准差: {np.std(video_durations):.3f} 秒
- 范围: [{np.min(video_durations):.3f}, {np.max(video_durations):.3f}] 秒

### 对齐质量

- 平均时长差异: {np.mean(duration_diffs)*1000:.1f} ms
- 最大时长差异: {np.max(duration_diffs)*1000:.1f} ms
- 质量评估: {'良好' if np.mean(duration_diffs) < 0.1 else '一般'}

## 使用方法

对齐映射表保存在 `alignment/alignment_map.npy`，包含以下字段：

- `segment_id`: 片段编号 (0-{n_segments-1})
- `ecog_start_sample`: ECoG开始采样点
- `ecog_end_sample`: ECoG结束采样点
- `ecog_start_time`: ECoG开始时间（秒）
- `ecog_end_time`: ECoG结束时间（秒）
- `video_start_frame`: 视频开始帧
- `video_end_frame`: 视频结束帧
- `video_start_time`: 视频开始时间（秒）
- `video_end_time`: 视频结束时间（秒）

### 示例代码

```python
import numpy as np

# 加载对齐映射
alignment_map = np.load('alignment/alignment_map.npy', allow_pickle=True)

# 获取第i个片段的信息
i = 0
seg = alignment_map[i]
print(f"片段 {{i}}:")
print(f"  ECoG: 采样点 {{seg['ecog_start_sample']}}-{{seg['ecog_end_sample']}}")
print(f"  视频: 帧 {{seg['video_start_frame']}}-{{seg['video_end_frame']}}")
```

## 前10个片段示例

"""

for i in range(min(10, n_segments)):
    seg = alignment_map[i]
    report += f"\n### 片段 {i+1}\n"
    report += f"- ECoG: 采样点 {seg['ecog_start_sample']}-{seg['ecog_end_sample']} ({seg['ecog_start_time']:.3f}s - {seg['ecog_end_time']:.3f}s)\n"
    report += f"- 视频: 帧 {seg['video_start_frame']}-{seg['video_end_frame']} ({seg['video_start_time']:.3f}s - {seg['video_end_time']:.3f}s)\n"
    report += f"- 时长差异: {abs(seg['ecog_end_time'] - seg['ecog_start_time'] - (seg['video_end_time'] - seg['video_start_time']))*1000:.1f} ms\n"

with open(output_dir / 'ALIGNMENT_REPORT.md', 'w', encoding='utf-8') as f:
    f.write(report)

print(f"  已保存: {output_dir}/ALIGNMENT_REPORT.md")

print("\n" + "=" * 70)
print("对齐完成！")
print("=" * 70)
print(f"\n所有结果已保存到: {output_dir.absolute()}/")
print(f"\n关键文件:")
print(f"  - alignment_map.npy: 对齐映射表")
print(f"  - final_alignment.png: 对齐可视化")
print(f"  - ALIGNMENT_REPORT.md: 详细报告")
