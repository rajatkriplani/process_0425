# ECoG数据预处理Pipeline完成报告

## 数据概览
- 原始数据文件: Walk.mat
- 原始采样点: 322,049 (268.37秒)
- 截断后采样点: 316,049 (263.37秒)
- 采样率: 1200 Hz
- 通道数: 160 (ECoG电极)

## 预处理步骤

### Step 0: 数据截断
- **目的**: 去除前5秒不稳定信号
- **截断时长**: 5.0秒 (6000个采样点)
- **输出**: 316,049个采样点 (263.37秒)
- **可视化**: figures/step0_trim_comparison.png

### Step 1: 数据加载与质量检查
- **数据源**: Walk.mat中的'y'键
- **通道分配**:
  - Ch0-159: ECoG电极
  - Ch160: StimCode (刺激编码)
  - Ch161: GroupId (视频分组)
  - Ch162: 光电二极管
- **可视化**: figures/step1_*.png
- **注意**: step1使用原始数据时间轴（包含前5秒）

### Step 2: 去漂移 (2Hz高通滤波)
- **滤波器**: 4阶Butterworth高通
- **截止频率**: 2 Hz
- **效果**:
  - 原始均值: -7996.80 → 滤波后: 0.03
  - 原始标准差: 55315.79 → 滤波后: 138.59
- **可视化**: figures/step2_*.png

### Step 3: 共同平均参考 (CAR)
- **方法**: 减去所有通道的平均值
- **效果**:
  - CAR前标准差: 138.59 → CAR后: 58.13
  - 均值归零: -0.000000
- **可视化**: figures/step3_*.png

### Step 4: 坏通道检测
- **检测方法**: 
  - 方差异常检测 (|z| > 5.0)
  - 幅度异常检测 (|z| > 5.0)
- **检测结果**:
  - 坏通道数: 4
  - 好通道数: 156
  - 坏通道索引: [112, 131, 151, 153]
- **可视化**: figures/step4_*.png

### Step 5: Gamma提取 (110-140Hz)
- **滤波器**: 4阶Butterworth带通
- **频率范围**: 110-140 Hz
- **包络提取**: Hilbert变换
- **效果**:
  - Gamma信号标准差: 1.60
  - 包络均值: 1.64
- **可视化**: figures/step5_*.png

### Step 6: 时间平滑与归一化
- **平滑窗口**: 20ms (24个采样点)
- **窗口重叠**: 50%
- **输出窗口数**: 26,336
- **归一化**:
  1. 移动窗口方差
  2. 对数转换
  3. Z-score标准化
- **效果**:
  - 标准化后均值: 0.00
  - 标准化后标准差: 1.00
- **可视化**: figures/step6_*.png

### Step 7: 事件检测
- **检测方法**: 滞后阈值法
- **阈值参数**:
  - 高阈值: 0.6
  - 低阈值: 0.4
  - 最小持续时间: 50ms
- **检测结果**:
  - 事件总数: 126
  - StimCode 2: 126个事件
  - GroupId 1: 126个事件
- **事件间隔**:
  - 平均: 1.999秒
  - 最小: 1.867秒
  - 最大: 2.050秒
- **可视化**: figures/step7_*.png

### Step 8: 试次分割
- **时间窗口**:
  - 基线期: [-30, 0] (相对事件onset)
  - 响应期: [10, 40]
  - 完整窗口: [-50, 80]
- **试次参数**:
  - 有效试次数: 126
  - 试次长度: 130个窗口
  - 试次数据形状: (126, 160, 130)
- **分组统计**:
  - StimCode 2: 126个试次
- **可视化**: figures/step8_*.png

## 输出文件结构

### 数据文件 (data/)
```
step0_ecog.npy              # 截断后的ECoG数据 (从第5秒开始)
step0_time.npy              # 时间轴 (从0重新开始)
step0_stimcode.npy          # StimCode通道
step0_groupid.npy           # GroupId通道
step0_photodiode.npy        # 光电二极管通道
step2_highpass.npy          # 高通滤波后数据
step3_car.npy               # CAR重参考后数据
step4_bad_channels.json     # 坏通道列表
step5_gamma.npy             # Gamma带通滤波数据
step5_gamma_envelope.npy    # Gamma包络
step6_smoothed.npy          # 平滑后数据
step6_log.npy               # 对数转换数据
step6_normalized.npy        # 归一化数据
step7_events.json           # 事件检测结果
step7_event_onsets.npy      # 事件onset时间
step8_trials.npy            # 分割后的试次数据
step8_trial_info.json       # 试次信息
step8_average_stimcode_2.npy # StimCode 2的平均响应
```

### 可视化图表 (figures/)
```
step0_trim_comparison.png   # 截断前后对比
step1_*.png                 # 数据加载质量检查 (原始时间轴)
step2_*.png                 # 去漂移效果
step3_*.png                 # CAR效果
step4_*.png                 # 坏通道检测
step5_*.png                 # Gamma提取
step6_*.png                 # 归一化效果
step7_*.png                 # 事件检测
step8_*.png                 # 试次平均
```

## 关键发现

1. **信号质量**: 截断前5秒后，信号稳定性显著提高
2. **坏通道**: 检测到4个坏通道（2.5%），索引为[112, 131, 151, 153]
3. **事件规律**: 126个事件均匀分布，平均间隔约2秒
4. **刺激类型**: 所有事件均为StimCode 2，属于同一视频条件
5. **时间轴说明**: 
   - step1使用原始数据时间（0-268.37秒，包含前5秒）
   - step0及之后使用截断后时间（0-263.37秒，已去除前5秒）

## 截断参数变更历史
- 初始: 2秒
- 最终: 5秒（用户要求从原始数据第5秒开始保留）

## 下一步分析建议

1. **时频分析**: 对归一化数据进行时频分解
2. **空间模式**: 分析不同脑区的gamma响应模式
3. **统计检验**: 比较基线期和响应期的显著性差异
4. **相关性分析**: 探索通道间的功能连接
5. **机器学习**: 使用试次数据训练分类/回归模型

## 文件位置
- 工作目录: /home/lcp/data/ecog-video/process_0425/
- 数据目录: /home/lcp/data/ecog-video/process_0425/data/
- 图表目录: /home/lcp/data/ecog-video/process_0425/figures/

---
生成时间: 2025-04-25
Pipeline版本: 1.1 (截断5秒)
