"""
从前端页面提取视频标注信息
来源: ecog-video-analysis/templates/video_annotations.html
"""

import json
import numpy as np
import pandas as pd
from pathlib import Path

print("=" * 70)
print("提取视频标注信息")
print("=" * 70)

# 从HTML中提取的真实标注数据（experiment53）
annotations = [
    { 'time': '00:10', 'type': 'Digit', 'category': 'Number', 'description': '2706', 'confidence': 1.0 },
    { 'time': '00:27', 'type': 'Kanji', 'category': 'Text', 'description': '湯呑 (yunomi - tea cup)', 'confidence': 1.0 },
    { 'time': '00:36', 'type': 'Digit', 'category': 'Number', 'description': '4785', 'confidence': 1.0 },
    { 'time': '00:48', 'type': 'Face', 'category': 'Person', 'description': 'Face image', 'confidence': 1.0 },
    { 'time': '00:56', 'type': 'Hiragana', 'category': 'Text', 'description': 'ねど一 (nedoko - bed)', 'confidence': 0.8 },
    { 'time': '01:26', 'type': 'Object', 'category': 'Animal', 'description': 'Squirrel figure', 'confidence': 1.0 },
    { 'time': '01:35', 'type': 'Object', 'category': 'Tool', 'description': 'Light bulb', 'confidence': 1.0 },
    { 'time': '01:47', 'type': 'Body', 'category': 'Person', 'description': 'man', 'confidence': 1.0 },
    { 'time': '01:55', 'type': 'Face', 'category': 'Person', 'description': 'man\'s face', 'confidence': 1.0 },
    { 'time': '02:00', 'type': 'Object', 'category': 'Toy', 'description': 'truck toy / Digger toy', 'confidence': 1.0 },
    { 'time': '02:08', 'type': 'Object', 'category': 'Tool', 'description': 'metal pipe / Rubix cube', 'confidence': 1.0 },
    { 'time': '02:26', 'type': 'Body', 'category': 'Person', 'description': 'woman', 'confidence': 1.0 },
    { 'time': '02:31', 'type': 'Face', 'category': 'Person', 'description': 'woman\'s face', 'confidence': 1.0 },
    { 'time': '02:46', 'type': 'Face', 'category': 'Person', 'description': 'Face image 2 / small child on photo', 'confidence': 1.0 },
    { 'time': '02:54', 'type': 'Body', 'category': 'Person', 'description': 'man (Person bottom 2)', 'confidence': 1.0 },
    { 'time': '03:11', 'type': 'Object', 'category': 'Toy', 'description': 'Ball falling in', 'confidence': 1.0 },
    { 'time': '03:22', 'type': 'Object', 'category': 'Toy', 'description': 'tennis ball (closeup)', 'confidence': 1.0 },
    { 'time': '03:34', 'type': 'Body', 'category': 'Person', 'description': 'woman / Sitting person reading', 'confidence': 1.0 },
    { 'time': '03:42', 'type': 'Kanji', 'category': 'Text', 'description': '飛行機 (hikoki - airplane)', 'confidence': 1.0 },
    { 'time': '03:51', 'type': 'Digit', 'category': 'Number', 'description': '1539', 'confidence': 1.0 },
    { 'time': '03:53', 'type': 'Kanji', 'category': 'Text', 'description': '本 (hon - book)', 'confidence': 1.0 },
    { 'time': '03:56', 'type': 'Body', 'category': 'Person', 'description': 'babe\'s body / Baby in dress', 'confidence': 1.0 },
    { 'time': '03:58', 'type': 'Digit', 'category': 'Number', 'description': '3532', 'confidence': 1.0 },
    { 'time': '04:01', 'type': 'Kanji', 'category': 'Text', 'description': '犬 (inu - dog)', 'confidence': 1.0 },
    { 'time': '04:05', 'type': 'Face', 'category': 'Person', 'description': 'man\'s face (Person face 3)', 'confidence': 1.0 }
]

# 转换时间格式为秒
def time_to_seconds(time_str):
    parts = time_str.split(':')
    return int(parts[0]) * 60 + int(parts[1])

# 添加秒数列
for ann in annotations:
    ann['time_seconds'] = time_to_seconds(ann['time'])

print(f"\n提取到 {len(annotations)} 个标注")
print(f"时间范围: {annotations[0]['time']} - {annotations[-1]['time']}")
print(f"         ({annotations[0]['time_seconds']}s - {annotations[-1]['time_seconds']}s)")

# 统计标注类型
type_counts = {}
category_counts = {}
for ann in annotations:
    type_counts[ann['type']] = type_counts.get(ann['type'], 0) + 1
    category_counts[ann['category']] = category_counts.get(ann['category'], 0) + 1

print(f"\n标注类型分布:")
for type_name, count in sorted(type_counts.items(), key=lambda x: -x[1]):
    print(f"  {type_name}: {count}")

print(f"\n标注类别分布:")
for cat_name, count in sorted(category_counts.items(), key=lambda x: -x[1]):
    print(f"  {cat_name}: {count}")

# 保存为JSON
output_dir = Path('annotations')
output_dir.mkdir(exist_ok=True)

with open(output_dir / 'video_annotations.json', 'w', encoding='utf-8') as f:
    json.dump(annotations, f, ensure_ascii=False, indent=2)

print(f"\n✓ 保存JSON: {output_dir / 'video_annotations.json'}")

# 保存为CSV
df = pd.DataFrame(annotations)
df.to_csv(output_dir / 'video_annotations.csv', index=False, encoding='utf-8')
print(f"✓ 保存CSV: {output_dir / 'video_annotations.csv'}")

# 保存为NumPy格式（方便后续处理）
np.save(output_dir / 'video_annotations.npy', annotations)
print(f"✓ 保存NPY: {output_dir / 'video_annotations.npy'}")

# 创建标注报告
report = f"""# 视频标注信息报告

## 数据来源
- 来源: ecog-video-analysis/templates/video_annotations.html
- 实验: experiment53
- 视频: walk.mp4

## 标注统计

### 总体信息
- 总标注数: {len(annotations)}
- 时间范围: {annotations[0]['time']} - {annotations[-1]['time']} ({annotations[0]['time_seconds']}s - {annotations[-1]['time_seconds']}s)
- 平均置信度: {np.mean([a['confidence'] for a in annotations]):.2%}

### 标注类型分布
"""

for type_name, count in sorted(type_counts.items(), key=lambda x: -x[1]):
    pct = count / len(annotations) * 100
    report += f"- **{type_name}**: {count} ({pct:.1f}%)\n"

report += f"\n### 标注类别分布\n"
for cat_name, count in sorted(category_counts.items(), key=lambda x: -x[1]):
    pct = count / len(annotations) * 100
    report += f"- **{cat_name}**: {count} ({pct:.1f}%)\n"

report += f"""
## 标注详情

| 时间 | 类型 | 类别 | 描述 | 置信度 |
|------|------|------|------|--------|
"""

for ann in annotations:
    report += f"| {ann['time']} | {ann['type']} | {ann['category']} | {ann['description']} | {ann['confidence']:.1%} |\n"

report += f"""
## 标注类型说明

### Digit (数字)
显示数字刺激，用于测试数字识别和处理

### Kanji (汉字)
显示日文汉字，测试语言处理和文字识别

### Hiragana (平假名)
显示日文平假名，测试语言处理

### Face (面部)
显示人脸图像，测试面部识别和社交认知

### Body (身体)
显示人体图像，测试身体识别和动作理解

### Object (物体)
显示各种物体（玩具、工具、动物等），测试物体识别

## 与ECoG数据对齐

这些标注可以与ECoG数据对齐，分析大脑对不同视觉刺激的响应：

1. **时间对齐**: 使用之前生成的alignment_map.npy将标注时间映射到ECoG采样点
2. **事件相关分析**: 提取每个标注时刻前后的ECoG信号，进行事件相关电位(ERP)分析
3. **分类分析**: 比较不同类型刺激（数字、文字、面部、物体）引起的神经响应差异

## 文件输出

- `video_annotations.json`: JSON格式，包含完整标注信息
- `video_annotations.csv`: CSV格式，便于Excel查看
- `video_annotations.npy`: NumPy格式，便于Python处理
- `VIDEO_ANNOTATIONS_REPORT.md`: 本报告文件
"""

with open(output_dir / 'VIDEO_ANNOTATIONS_REPORT.md', 'w', encoding='utf-8') as f:
    f.write(report)

print(f"✓ 保存报告: {output_dir / 'VIDEO_ANNOTATIONS_REPORT.md'}")

print("\n" + "=" * 70)
print("提取完成！")
print("=" * 70)
print(f"\n所有文件保存在: {output_dir.absolute()}")
