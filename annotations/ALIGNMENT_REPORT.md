# 视频标注与ECoG数据对齐报告

## 对齐统计

- 总标注数: 25
- 成功对齐: 15
- 对齐成功率: 60.0%

## 标注分布

### 按类型
- **Object**: 4
- **Body**: 4
- **Digit**: 3
- **Face**: 2
- **Hiragana**: 1
- **Kanji**: 1

### 按视频片段
- 包含标注的片段数: 15 / 126
- 平均每片段标注数: 1.00

## 对齐详情

| 时间 | 类型 | 描述 | 片段ID | 视频帧 | ECoG采样点 | ECoG时间 |
|------|------|------|--------|--------|------------|----------|
| 00:10 | Digit | 2706 | 4 | 300 | 23249 | 19.37s |
| 00:36 | Digit | 4785 | 17 | 1080 | 54469 | 45.39s |
| 00:48 | Face | Face image | 23 | 1440 | 68868 | 57.39s |
| 00:56 | Hiragana | ねど一 (nedoko - bed) | 27 | 1680 | 78468 | 65.39s |
| 01:26 | Object | Squirrel figure | 42 | 2580 | 114468 | 95.39s |
| 02:00 | Object | truck toy / Digger toy | 59 | 3600 | 155228 | 129.36s |
| 02:08 | Object | metal pipe / Rubix cube | 63 | 3840 | 164868 | 137.39s |
| 02:26 | Body | woman | 72 | 4380 | 186448 | 155.37s |
| 02:46 | Face | Face image 2 / small child on  | 82 | 4980 | 210468 | 175.39s |
| 02:54 | Body | man (Person bottom 2) | 86 | 5220 | 220027 | 183.36s |
| 03:22 | Object | tennis ball (closeup) | 100 | 6060 | 253668 | 211.39s |
| 03:34 | Body | woman / Sitting person reading | 106 | 6420 | 268047 | 223.37s |
| 03:42 | Kanji | 飛行機 (hikoki - airplane) | 110 | 6660 | 277627 | 231.36s |
| 03:56 | Body | babe's body / Baby in dress | 117 | 7080 | 294407 | 245.34s |
| 03:58 | Digit | 3532 | 118 | 7140 | 296847 | 247.37s |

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
