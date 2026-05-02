# ECoG数据预处理Pipeline总结

## 概述

本Pipeline基于Kapeller et al. (2018)的方法，实现了完整的ECoG数据预处理流程，包含8个步骤，每步都有详细的可视化验证。

## 数据信息

- **数据文件**: Walk.mat (183MB)
- **采样率**: 1200 Hz
- **通道数**: 160个ECoG电极 + 3个同步通道
- **持续时间**: ~268秒
- **视频**: Walk.mp4

## 预处理步骤详解

### Step 1: 数据加载与质量检查
**目的**: 加载原始数据并进行基本质量检查

**处理内容**:
- 加载Walk.mat文件
- 提取ECoG信号 (Ch2-161)
- 提取同步信号 (Ch162-164)
- 计算基本统计量

**输出**:
- `step1_raw_ecog.npy`: 原始ECoG数据 (160, n_samples)
- `step1_photodiode.npy`: 光电二极管信号
- `step1_stimcode.npy`: 刺激编码
- `step1_groupid.npy`: 组ID
- `step1_stats.json`: 统计信息

**可视化**:
- 原始信号概览 (前10秒)
- 通道统计 (均值、标准差、范围、分布)

---

### Step 2: 去漂移 (Drift Removal)
**目的**: 去除直流漂移和低频趋势

**处理内容**:
- 应用2 Hz四阶Butterworth高通滤波器
- 去除低频漂移成分

**输出**:
- `step2_highpass.npy`: 高通滤波后的数据
- `step2_stats.json`: 滤波统计

**可视化**:
- 滤波前后信号对比
- 频谱分析 (全频段和低频段)

---

### Step 3: 重参考 (Re-referencing)
**目的**: 提升信噪比，去除共同噪声

**处理内容**:
- 计算所有通道的平均值
- 从每个通道减去共同平均 (CAR)

**输出**:
- `step3_car.npy`: CAR后的数据
- `step3_common_average.npy`: 共同平均信号
- `step3_stats.json`: CAR统计

**可视化**:
- CAR前后信号对比
- 通道统计对比
- 通道间相关性变化

---

### Step 4: 坏通道检测
**目的**: 识别并标记异常通道

**检测标准**:
1. **方差异常**: |z-score| > 3.0
2. **幅度异常**: |z-score| > 3.0
3. **低相关性**: 与其他通道平均相关系数 < 0.3

**输出**:
- `step4_bad_channels.json`: 坏通道列表和统计
- `step4_quality_metrics.npz`: 质量指标

**可视化**:
- 通道质量指标 (方差、幅度、相关性)
- 坏通道标记
- 坏通道信号示例

---

### Step 5: Broadband Gamma提取
**目的**: 提取高频gamma活动 (视觉解码的关键特征)

**处理内容**:
- 应用110-140 Hz四阶Butterworth带通滤波器
- Hilbert变换提取包络

**输出**:
- `step5_gamma.npy`: Gamma滤波信号
- `step5_gamma_envelope.npy`: Gamma包络
- `step5_stats.json`: Gamma统计

**可视化**:
- CAR信号 → Gamma信号 → Gamma包络
- 频谱分析 (验证滤波效果)
- 所有好通道的gamma功率

---

### Step 6: 时间平滑与归一化
**目的**: 平滑信号并标准化到统一尺度

**处理内容**:
1. **时间平滑**: 20ms移动窗口计算方差 (50%重叠)
2. **对数转换**: log(variance)
3. **Z-score标准化**: (x - mean) / std

**输出**:
- `step6_smoothed.npy`: 平滑后的数据
- `step6_log.npy`: 对数转换后的数据
- `step6_normalized.npy`: 标准化后的数据
- `step6_stats.json`: 归一化统计

**可视化**:
- 处理流程对比 (原始 → 平滑 → 对数 → 标准化)
- 分布变化
- 通道均值变化

---

### Step 7: 事件检测与同步
**目的**: 检测刺激onset时间，实现ECoG与视频同步

**处理内容**:
- 使用滞后阈值法检测光电二极管边缘
- 提取刺激onset时间和类型
- 分析事件分布

**参数**:
- 高阈值: 0.6 (检测上升沿)
- 低阈值: 0.4 (检测下降沿)
- 最小持续时间: 50ms

**输出**:
- `step7_events.json`: 所有事件信息
- `step7_event_onsets.npy`: Onset采样点
- `step7_event_times.npy`: Onset时间

**可视化**:
- 事件检测概览 (光电二极管 + 阈值 + 事件标记)
- 事件统计 (StimCode分布、持续时间、间隔)

---

### Step 8: 试次分割
**目的**: 根据刺激onset分割试次，提取基线期和响应期

**时间窗口**:
- 完整试次: -500ms to 800ms
- 基线期: -300ms to 0ms
- 响应期: 100ms to 400ms

**处理内容**:
- 根据事件onset分割试次
- 按StimCode分组
- 计算试次平均 (ERP)

**输出**:
- `step8_trials.npy`: 所有试次数据 (n_trials, n_channels, trial_length)
- `step8_trial_info.json`: 试次信息
- `step8_average_stimcode_*.npy`: 各StimCode的平均

**可视化**:
- 试次平均响应 (ERP)
- 单通道所有试次热图
- 所有通道平均热图
- 基线期 vs 响应期对比

---

## 使用方法

### 环境准备

```bash
# 激活conda环境
conda activate ecog

# 确保安装了必要的包
pip install numpy scipy matplotlib
```

### 运行Pipeline

**方式1: 运行所有步骤**
```bash
cd process_0425
python run_all.py
```

**方式2: 单独运行某一步**
```bash
cd process_0425
python step1_load_data.py
python step2_drift_removal.py
# ... 依次运行
```

### 查看结果

**数据文件**: `process_0425/data/`
- 每一步的处理结果都保存为.npy或.json文件
- 可以用numpy加载继续分析

**可视化图表**: `process_0425/figures/`
- 每一步生成1-2张PNG图表
- 用于验证处理效果

---

## 输出文件结构

```
process_0425/
├── README.md                          # 本文件
├── SUMMARY.md                         # 总结文档
├── step1_load_data.py                 # 步骤1脚本
├── step2_drift_removal.py             # 步骤2脚本
├── step3_rereference.py               # 步骤3脚本
├── step4_bad_channels.py              # 步骤4脚本
├── step5_gamma_extraction.py          # 步骤5脚本
├── step6_normalization.py             # 步骤6脚本
├── step7_event_detection.py           # 步骤7脚本
├── step8_trial_segmentation.py        # 步骤8脚本
├── run_all.py                         # 运行全部脚本
├── data/                              # 处理后的数据
│   ├── step1_*.npy/json
│   ├── step2_*.npy/json
│   ├── step3_*.npy/json
│   ├── step4_*.json/npz
│   ├── step5_*.npy/json
│   ├── step6_*.npy/json
│   ├── step7_*.npy/json
│   └── step8_*.npy/json
└── figures/                           # 可视化图表
    ├── step1_*.png
    ├── step2_*.png
    ├── step3_*.png
    ├── step4_*.png
    ├── step5_*.png
    ├── step6_*.png
    ├── step7_*.png
    └── step8_*.png
```

---

## 关键技术点

### 1. 高频Gamma (110-140 Hz)
- 视觉解码的"金标准"频段
- 与局部皮层神经元放电高度相关
- 使用Hilbert变换提取包络

### 2. 共同平均参考 (CAR)
- 去除所有通道共有的噪声
- 提升信噪比
- 减少通道间相关性

### 3. 滞后阈值法
- 鲁棒的边缘检测方法
- 避免噪声引起的误检
- 高阈值检测上升沿，低阈值检测下降沿

### 4. 时间平滑
- 20ms窗口 (50%重叠)
- 计算方差捕捉信号能量
- 对数转换使分布更接近正态

### 5. Z-score标准化
- 每个通道独立标准化
- 均值为0，标准差为1
- 便于跨通道比较

---

## 预期结果

根据参考文献和仓库:
- **好通道数**: ~156个 (去除4个坏通道)
- **事件数**: ~250个视觉刺激
- **StimCode类别**: 2-3个 (取决于实验设计)
- **试次长度**: ~1300ms (-500 to 800ms)

---

## 参考文献

Kapeller, C., et al. (2018). "Real-Time Detection and Discrimination of Visual Perception from Human Intracranial EEG." IEEE Transactions on Neural Systems and Rehabilitation Engineering.

---

## 注意事项

1. **内存使用**: 完整数据约2GB，确保有足够内存
2. **处理时间**: 全部步骤约5-10分钟 (取决于CPU)
3. **依赖关系**: 步骤之间有依赖，必须按顺序运行
4. **可视化**: 所有图表自动保存，无需手动关闭窗口

---

**创建日期**: 2026-04-25
**版本**: 1.0
