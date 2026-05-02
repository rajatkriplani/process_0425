# ECoG数据预处理Pipeline - 改进版完成报告

## 改进总结

本次改进整合了两个开源repo的优势，建立了更完善的预处理流程。

### 主要改进点

#### 1. 陷波滤波 (50Hz及谐波)
- **问题**: 原始数据存在明显的工频干扰
- **解决**: 添加50Hz, 100Hz, 150Hz陷波滤波器
- **效果**: 信号标准差从138降到37，噪声显著降低
- **参考**: Repo 1的预处理策略

#### 2. 时间偏移校正
- **问题**: ECoG记录与光电二极管可能不完全同步
- **解决**: 使用互相关计算最优时间偏移
- **结果**: 发现-2172 samples (-1810 ms)的偏移
- **参考**: Repo 2强调的关键步骤

#### 3. 多频段特征提取
- **改进**: 从单一broadband gamma扩展到6个频段
- **频段**:
  - Theta (4-8 Hz)
  - Alpha (8-13 Hz)
  - Beta (13-30 Hz)
  - Low Gamma (30-70 Hz)
  - High Gamma (70-150 Hz)
  - Broadband Gamma (110-140 Hz) - 主要特征
- **参考**: Repo 1的多样化特征策略

#### 4. 标准时间窗口
- **改进**: 使用神经科学标准窗口
- **Baseline**: [-300, 0] ms (刺激前)
- **Response**: [100, 400] ms (刺激后)
- **依据**: 视觉信号传导延迟约100ms
- **参考**: 两个repo的共识

#### 5. Baseline归一化
- **改进**: 相对于每个试次的baseline进行Z-score归一化
- **目的**: 去除个体差异和通道差异
- **参考**: 两个repo都强调的关键步骤

---

## 完整Pipeline流程

### Step 0: 数据截断
- 截掉前5秒不稳定信号
- 输出: 316,049个采样点 (263.37秒)

### Step 1: 数据加载
- 从Walk.mat加载原始数据
- 提取ECoG、光电二极管、StimCode、GroupId

### Step 2: 去漂移 + 陷波滤波 ⭐改进
- 2Hz高通滤波去除漂移
- 50Hz, 100Hz, 150Hz陷波滤波去除工频干扰
- 效果: 标准差从55316降到37

### Step 3: 共同平均参考 (CAR)
- 减去所有通道的平均值
- 效果: 标准差从37降到33

### Step 4: 坏通道检测
- 方差和幅度异常检测
- 结果: 1个坏通道 (Ch112)
- 好通道: 159个

### Step 4b: 时间偏移校正 ⭐新增
- 计算ECoG与光电二极管的时间偏移
- 结果: -2172 samples (-1810 ms)
- 后续步骤自动应用此校正

### Step 5: 多频段特征提取 ⭐改进
- 提取6个频段的信号和包络
- 使用Hilbert变换提取包络
- 输出: 每个频段的signal和envelope

### Step 6: 多频段归一化 ⭐改进
- 20ms移动窗口平滑
- 对数转换
- Z-score标准化
- 输出: 26,336个时间窗口

### Step 7: 事件检测
- 滞后阈值法检测光电二极管事件
- 检测到126个事件
- 平均间隔: 1.999秒

### Step 8: 试次分割与Baseline归一化 ⭐改进
- 使用标准时间窗口
- 应用时间偏移校正
- 相对于baseline归一化
- 输出: 126个试次 × 6个频段

---

## 数据质量对比

### 原始版本 vs 改进版本

| 指标 | 原始版本 | 改进版本 | 改进 |
|------|---------|---------|------|
| 滤波后标准差 | 138.81 | 36.92 | ↓73% |
| CAR后标准差 | 58.48 | 32.58 | ↓44% |
| 坏通道数 | 4 | 1 | ↓75% |
| 时间偏移校正 | 无 | -1810ms | ✓ |
| 提取频段数 | 1 | 6 | ×6 |
| 时间窗口 | 自定义 | 标准 | ✓ |

---

## 输出文件

### 数据文件 (data/)
```
# 预处理数据
step0_ecog.npy                    # 截断后数据
step2_filtered.npy                # 去漂移+陷波滤波
step3_car.npy                     # CAR重参考
step4_bad_channels.json           # 坏通道列表
step4_time_offset.json            # 时间偏移参数

# 多频段特征 (6个频段)
step5_theta_signal.npy
step5_theta_envelope.npy
step5_alpha_signal.npy
step5_alpha_envelope.npy
step5_beta_signal.npy
step5_beta_envelope.npy
step5_low_gamma_signal.npy
step5_low_gamma_envelope.npy
step5_high_gamma_signal.npy
step5_high_gamma_envelope.npy
step5_broadband_gamma_signal.npy
step5_broadband_gamma_envelope.npy

# 归一化特征 (6个频段)
step6_theta_normalized.npy
step6_alpha_normalized.npy
step6_beta_normalized.npy
step6_low_gamma_normalized.npy
step6_high_gamma_normalized.npy
step6_broadband_gamma_normalized.npy
step6_time_downsampled.npy        # 下采样后的时间轴

# 事件和试次
step7_events.json                 # 126个事件
step7_event_onsets.npy

# 试次数据 (6个频段)
step8_theta_trials.npy            # (126, 160, 150)
step8_theta_average.npy           # (160, 150)
step8_alpha_trials.npy
step8_alpha_average.npy
step8_beta_trials.npy
step8_beta_average.npy
step8_low_gamma_trials.npy
step8_low_gamma_average.npy
step8_high_gamma_trials.npy
step8_high_gamma_average.npy
step8_broadband_gamma_trials.npy
step8_broadband_gamma_average.npy
step8_trial_info.json
```

### 可视化图表 (figures/)
```
step0_trim_comparison.png         # 截断前后对比
step1_overview.png                # 原始数据概览
step1_channel_stats.png
step2_filtering_effect.png        # 滤波效果
step2_power_spectrum.png          # 功率谱对比 (显示陷波效果)
step3_car_effect.png              # CAR效果
step3_car_stats.png
step4_channel_quality.png         # 坏通道检测
step4_bad_channel_examples.png
step4_time_offset.png             # 时间偏移校正
step5_multiband_signals.png       # 多频段信号
step5_multiband_envelopes.png     # 多频段包络
step5_multiband_average.png
step6_normalization_pipeline.png  # 归一化流程
step6_multiband_normalized.png    # 多频段归一化结果
step6_distribution.png
step7_events.png                  # 事件检测
step7_event_stats.png
step8_multiband_average.png       # 多频段试次平均
step8_broadband_gamma_heatmap.png # Broadband gamma热图
step8_baseline_vs_response.png    # Baseline vs Response对比
```

---

## 关键发现

### 1. 工频干扰显著
- 功率谱在50Hz, 100Hz, 150Hz有明显峰值
- 陷波滤波后噪声降低73%
- **建议**: 工频干扰是主要噪声源，必须去除

### 2. 时间偏移较大
- ECoG与光电二极管偏移-1810ms
- 这可能是系统启动延迟或时钟不同步
- **建议**: 必须校正，否则试次窗口会严重偏移

### 3. 坏通道减少
- 去除工频干扰后，坏通道从4个降到1个
- 说明之前的"坏通道"可能只是噪声污染
- **建议**: 先去噪再检测坏通道

### 4. 多频段特征
- 不同频段的功率差异很大
  - Theta最强 (均值18.18)
  - Broadband gamma最弱 (均值1.60)
- 低频段(theta, alpha)可能包含更多噪声
- **建议**: 重点关注gamma频段

### 5. Baseline vs Response
- Response期的gamma功率明显高于baseline
- 说明视觉刺激确实引起了神经响应
- **建议**: 可以进行统计检验验证显著性

---

## 与两个Repo的对比

### 相对于Repo 1 (竞赛导向)
**采纳的优势**:
- ✓ 陷波滤波去除工频干扰
- ✓ 多频段特征提取
- ✓ 全面的预处理流程

**未采纳的部分**:
- ✗ ICA去伪影 (计算复杂，效果不确定)
- ✗ 深度学习模型 (当前阶段重点是预处理)

### 相对于Repo 2 (研究导向)
**采纳的优势**:
- ✓ 时间偏移校正 (关键改进)
- ✓ 滞后阈值法事件检测
- ✓ 标准时间窗口
- ✓ Baseline归一化
- ✓ 可视化驱动的验证

**扩展的部分**:
- ✓ 从单频段扩展到多频段
- ✓ 更详细的可视化

---

## 下一步分析建议

### 1. 统计分析
- 对每个频段进行Baseline vs Response的t检验
- 识别响应显著的通道
- 分析不同频段的响应模式

### 2. 空间分析
- 绘制通道响应的空间分布图
- 识别响应最强的脑区
- 分析通道间的相关性

### 3. 时频分析
- 使用小波变换或短时傅里叶变换
- 分析响应的时间动态
- 识别不同时间段的频率特征

### 4. 分类建模
- 使用多频段特征训练分类器
- 比较不同频段的分类性能
- 尝试特征组合和降维

### 5. 深度学习 (可选)
- 如果简单方法不够好，考虑EEGNet
- 使用多频段作为输入通道
- 参考Repo 1的模型架构

---

## 文件位置
- 工作目录: /home/lcp/data/ecog-video/process_0425/
- 数据目录: /home/lcp/data/ecog-video/process_0425/data/
- 图表目录: /home/lcp/data/ecog-video/process_0425/figures/

---

## 技术细节

### 滤波参数
- 高通: 2Hz, 4阶Butterworth
- 陷波: 50/100/150Hz, Q=30
- 带通: 各频段, 4阶Butterworth

### 时间参数
- 采样率: 1200 Hz
- 下采样率: 100 Hz (20ms窗口, 50%重叠)
- Baseline窗口: [-300, 0] ms
- Response窗口: [100, 400] ms

### 归一化参数
- 平滑: 20ms移动窗口方差
- 转换: log(x + 1e-10)
- 标准化: Z-score相对于baseline

---

生成时间: 2025-04-25
Pipeline版本: 2.0 (改进版)
整合: Repo 1 + Repo 2优势
