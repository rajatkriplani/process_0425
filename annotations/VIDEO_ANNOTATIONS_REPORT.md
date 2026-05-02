# 视频标注信息报告

## 数据来源
- 来源: ecog-video-analysis/templates/video_annotations.html
- 实验: experiment53
- 视频: walk.mp4

## 标注统计

### 总体信息
- 总标注数: 25
- 时间范围: 00:10 - 04:05 (10s - 245s)
- 平均置信度: 99.20%

### 标注类型分布
- **Object**: 6 (24.0%)
- **Face**: 5 (20.0%)
- **Body**: 5 (20.0%)
- **Digit**: 4 (16.0%)
- **Kanji**: 4 (16.0%)
- **Hiragana**: 1 (4.0%)

### 标注类别分布
- **Person**: 10 (40.0%)
- **Text**: 5 (20.0%)
- **Number**: 4 (16.0%)
- **Toy**: 3 (12.0%)
- **Tool**: 2 (8.0%)
- **Animal**: 1 (4.0%)

## 标注详情

| 时间 | 类型 | 类别 | 描述 | 置信度 |
|------|------|------|------|--------|
| 00:10 | Digit | Number | 2706 | 100.0% |
| 00:27 | Kanji | Text | 湯呑 (yunomi - tea cup) | 100.0% |
| 00:36 | Digit | Number | 4785 | 100.0% |
| 00:48 | Face | Person | Face image | 100.0% |
| 00:56 | Hiragana | Text | ねど一 (nedoko - bed) | 80.0% |
| 01:26 | Object | Animal | Squirrel figure | 100.0% |
| 01:35 | Object | Tool | Light bulb | 100.0% |
| 01:47 | Body | Person | man | 100.0% |
| 01:55 | Face | Person | man's face | 100.0% |
| 02:00 | Object | Toy | truck toy / Digger toy | 100.0% |
| 02:08 | Object | Tool | metal pipe / Rubix cube | 100.0% |
| 02:26 | Body | Person | woman | 100.0% |
| 02:31 | Face | Person | woman's face | 100.0% |
| 02:46 | Face | Person | Face image 2 / small child on photo | 100.0% |
| 02:54 | Body | Person | man (Person bottom 2) | 100.0% |
| 03:11 | Object | Toy | Ball falling in | 100.0% |
| 03:22 | Object | Toy | tennis ball (closeup) | 100.0% |
| 03:34 | Body | Person | woman / Sitting person reading | 100.0% |
| 03:42 | Kanji | Text | 飛行機 (hikoki - airplane) | 100.0% |
| 03:51 | Digit | Number | 1539 | 100.0% |
| 03:53 | Kanji | Text | 本 (hon - book) | 100.0% |
| 03:56 | Body | Person | babe's body / Baby in dress | 100.0% |
| 03:58 | Digit | Number | 3532 | 100.0% |
| 04:01 | Kanji | Text | 犬 (inu - dog) | 100.0% |
| 04:05 | Face | Person | man's face (Person face 3) | 100.0% |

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
