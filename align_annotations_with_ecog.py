"""
将视频标注与ECoG数据对齐
"""

import numpy as np
import json
import matplotlib.pyplot as plt
from pathlib import Path

print("=" * 70)
print("视频标注与ECoG数据对齐")
print("=" * 70)

# 加载标注数据
with open('annotations/video_annotations.json', 'r', encoding='utf-8') as f:
    annotations = json.load(f)

print(f"\n加载了 {len(annotations)} 个标注")

# 加载对齐映射
alignment_map = np.load('alignment/alignment_map.npy', allow_pickle=True)
print(f"加载了 {len(alignment_map)} 个视频片段的对齐映射")

# 视频参数
video_fps = 30.0
sr = 1200  # ECoG采样率

# 为每个标注找到对应的ECoG采样点和视频帧
aligned_annotations = []

for ann in annotations:
    time_sec = ann['time_seconds']
    
    # 计算视频帧号（从视频开始计算，不考虑片段）
    # 注意：视频从第10秒开始播放（根据XML），但标注时间是相对于视频内容的
    # 所以我们需要加上10秒的偏移
    video_start_offset = 10.0  # 实验前10秒是注视点
    absolute_time = time_sec + video_start_offset
    frame_number = int(time_sec * video_fps)
    
    # 找到包含这一帧的片段
    segment_found = None
    for i, seg in enumerate(alignment_map):
        if seg['video_start_frame'] <= frame_number <= seg['video_end_frame']:
            segment_found = i
            break
    
    if segment_found is not None:
        seg = alignment_map[segment_found]
        
        # 计算帧在片段内的相对位置
        frame_in_segment = frame_number - seg['video_start_frame']
        total_frames_in_segment = seg['video_end_frame'] - seg['video_start_frame']
        
        # 线性插值计算对应的ECoG采样点
        ecog_start = seg['ecog_start_sample']
        ecog_end = seg['ecog_end_sample']
        ecog_sample = int(ecog_start + (ecog_end - ecog_start) * frame_in_segment / total_frames_in_segment)
        
        # 计算ECoG时间（相对于截断后的数据）
        ecog_time = ecog_sample / sr
        
        aligned_annotations.append({
            **ann,
            'segment_id': int(segment_found),
            'video_frame': int(frame_number),
            'ecog_sample': int(ecog_sample),
            'ecog_time': float(ecog_time),
            'frame_in_segment': int(frame_in_segment),
            'total_frames_in_segment': int(total_frames_in_segment)
        })
        
        print(f"  标注 {ann['time']} ({ann['type']}: {ann['description'][:30]}...)")
        print(f"    → 片段 {segment_found}, 视频帧 {frame_number}, ECoG采样点 {ecog_sample} ({ecog_time:.2f}s)")
    else:
        print(f"  警告: 标注 {ann['time']} 未找到对应的视频片段（帧 {frame_number}）")

print(f"\n成功对齐 {len(aligned_annotations)} / {len(annotations)} 个标注")

# 保存对齐结果
output_dir = Path('annotations')
with open(output_dir / 'aligned_annotations.json', 'w', encoding='utf-8') as f:
    json.dump(aligned_annotations, f, ensure_ascii=False, indent=2)

np.save(output_dir / 'aligned_annotations.npy', aligned_annotations)

print(f"\n✓ 保存对齐结果: {output_dir / 'aligned_annotations.json'}")
print(f"✓ 保存对齐结果: {output_dir / 'aligned_annotations.npy'}")

# ============================================================================
# 可视化：标注在时间轴上的分布
# ============================================================================
print("\n生成可视化...")

fig, axes = plt.subplots(3, 1, figsize=(14, 10))

# 1. 标注时间分布
ax = axes[0]
types = list(set([a['type'] for a in aligned_annotations]))
colors = plt.cm.Set3(np.linspace(0, 1, len(types)))
type_colors = dict(zip(types, colors))

for ann in aligned_annotations:
    ax.axvline(ann['ecog_time'], color=type_colors[ann['type']], alpha=0.7, linewidth=2)
    ax.text(ann['ecog_time'], 0.5, ann['type'][0], 
            ha='center', va='center', fontsize=8, 
            bbox=dict(boxstyle='round', facecolor=type_colors[ann['type']], alpha=0.5))

ax.set_xlim(0, 260)
ax.set_ylim(0, 1)
ax.set_xlabel('ECoG时间 (秒)', fontsize=12)
ax.set_title('标注在ECoG时间轴上的分布', fontsize=14, fontweight='bold')
ax.set_yticks([])
ax.grid(True, alpha=0.3)

# 添加图例
from matplotlib.patches import Patch
legend_elements = [Patch(facecolor=type_colors[t], label=t) for t in types]
ax.legend(handles=legend_elements, loc='upper right', ncol=3)

# 2. 标注类型统计
ax = axes[1]
type_counts = {}
for ann in aligned_annotations:
    type_counts[ann['type']] = type_counts.get(ann['type'], 0) + 1

types_sorted = sorted(type_counts.items(), key=lambda x: -x[1])
ax.barh([t[0] for t in types_sorted], [t[1] for t in types_sorted], 
        color=[type_colors[t[0]] for t in types_sorted])
ax.set_xlabel('数量', fontsize=12)
ax.set_title('标注类型分布', fontsize=14, fontweight='bold')
ax.grid(True, alpha=0.3, axis='x')

# 3. 标注在视频片段中的分布
ax = axes[2]
segment_counts = {}
for ann in aligned_annotations:
    seg_id = ann['segment_id']
    segment_counts[seg_id] = segment_counts.get(seg_id, 0) + 1

segments = list(range(len(alignment_map)))
counts = [segment_counts.get(i, 0) for i in segments]

ax.bar(segments, counts, color='steelblue', alpha=0.7)
ax.set_xlabel('视频片段ID', fontsize=12)
ax.set_ylabel('标注数量', fontsize=12)
ax.set_title('标注在视频片段中的分布', fontsize=14, fontweight='bold')
ax.grid(True, alpha=0.3, axis='y')

plt.tight_layout()
plt.savefig(output_dir / 'annotation_alignment_visualization.png', dpi=150, bbox_inches='tight')
print(f"✓ 保存可视化: {output_dir / 'annotation_alignment_visualization.png'}")

# ============================================================================
# 创建对齐报告
# ============================================================================
report = f"""# 视频标注与ECoG数据对齐报告

## 对齐统计

- 总标注数: {len(annotations)}
- 成功对齐: {len(aligned_annotations)}
- 对齐成功率: {len(aligned_annotations)/len(annotations)*100:.1f}%

## 标注分布

### 按类型
"""

for type_name, count in sorted(type_counts.items(), key=lambda x: -x[1]):
    report += f"- **{type_name}**: {count}\n"

report += f"""
### 按视频片段
- 包含标注的片段数: {len(segment_counts)} / {len(alignment_map)}
- 平均每片段标注数: {len(aligned_annotations) / len(segment_counts):.2f}

## 对齐详情

| 时间 | 类型 | 描述 | 片段ID | 视频帧 | ECoG采样点 | ECoG时间 |
|------|------|------|--------|--------|------------|----------|
"""

for ann in aligned_annotations:
    report += f"| {ann['time']} | {ann['type']} | {ann['description'][:30]} | {ann['segment_id']} | {ann['video_frame']} | {ann['ecog_sample']} | {ann['ecog_time']:.2f}s |\n"

report += f"""
## 使用说明

### 数据文件
- `aligned_annotations.json`: JSON格式，包含完整对齐信息
- `aligned_annotations.npy`: NumPy格式，便于Python处理

### 字段说明
- `time`: 原始标注时间（MM:SS格式）
- `time_seconds`: 标注时间（秒）
- `type`: 标注类型（Digit, Kanji, Face, Body, Object等）
- `category`: 标注类别（Number, Text, Person等）
- `description`: 标注描述
- `confidence`: 置信度
- `segment_id`: 对应的视频片段ID（0-125）
- `video_frame`: 视频帧号
- `ecog_sample`: 对应的ECoG采样点（相对于截断后的数据）
- `ecog_time`: 对应的ECoG时间（秒）

### 后续分析建议

1. **事件相关电位(ERP)分析**
   - 提取每个标注时刻前后的ECoG信号（例如：-500ms到+1000ms）
   - 按标注类型分组，计算平均ERP
   - 比较不同类型刺激的神经响应差异

2. **时频分析**
   - 计算每个标注时刻的时频谱（ERSP）
   - 分析不同频段（theta, alpha, beta, gamma）的功率变化
   - 识别特定刺激类型相关的频段特征

3. **分类解码**
   - 使用标注作为标签，训练分类器
   - 从ECoG信号解码视觉刺激类型
   - 评估不同脑区对不同刺激类型的敏感性

4. **空间模式分析**
   - 分析不同电极对不同刺激类型的响应
   - 绘制脑地形图，显示激活模式
   - 识别特定刺激类型的神经表征区域
"""

with open(output_dir / 'ALIGNMENT_REPORT.md', 'w', encoding='utf-8') as f:
    f.write(report)

print(f"✓ 保存报告: {output_dir / 'ALIGNMENT_REPORT.md'}")

print("\n" + "=" * 70)
print("对齐完成！")
print("=" * 70)
