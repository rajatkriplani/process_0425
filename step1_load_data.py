"""
Step 1: 数据加载与质量检查
- 加载Walk.mat文件
- 提取ECoG信号和同步信号
- 基本统计分析
- 可视化验证
"""

import numpy as np
import scipy.io as sio
import matplotlib.pyplot as plt
import json
from pathlib import Path

# 配置
DATA_PATH = Path('../data/Walk.mat')
OUTPUT_DIR = Path('data')
FIGURE_DIR = Path('figures')
OUTPUT_DIR.mkdir(exist_ok=True)
FIGURE_DIR.mkdir(exist_ok=True)

SAMPLING_RATE = 1200  # Hz

print("=" * 60)
print("Step 1: 数据加载与质量检查")
print("=" * 60)

# 1. 加载数据
print("\n[1/5] 加载Walk.mat文件...")
mat_data = sio.loadmat(DATA_PATH)
data = mat_data['y']  # 数据存储在'y'键中
sampling_rate_mat = int(mat_data['SR'][0, 0])
print(f"  数据形状: {data.shape}")
print(f"  数据类型: {data.dtype}")
print(f"  采样率 (从文件): {sampling_rate_mat} Hz")

# 2. 提取各通道
print("\n[2/5] 提取各通道数据...")
time = data[0, :]  # Ch1: 时间
ecog = data[1:161, :]  # Ch2-161: 160个ECoG通道
photodiode = data[161, :]  # Ch162: 光电二极管
stimcode = data[162, :]  # Ch163: 刺激编码
groupid = data[163, :]  # Ch164: 组ID

n_channels, n_samples = ecog.shape
duration = n_samples / SAMPLING_RATE

print(f"  ECoG通道数: {n_channels}")
print(f"  采样点数: {n_samples}")
print(f"  持续时间: {duration:.2f} 秒")
print(f"  采样率: {SAMPLING_RATE} Hz")

# 3. 基本统计
print("\n[3/5] 计算基本统计...")
stats = {
    'n_channels': int(n_channels),
    'n_samples': int(n_samples),
    'duration_sec': float(duration),
    'sampling_rate': SAMPLING_RATE,
    'ecog_mean': float(np.mean(ecog)),
    'ecog_std': float(np.std(ecog)),
    'ecog_min': float(np.min(ecog)),
    'ecog_max': float(np.max(ecog)),
    'photodiode_unique': np.unique(photodiode).tolist(),
    'stimcode_unique': np.unique(stimcode).tolist(),
    'groupid_unique': np.unique(groupid).tolist(),
}

print(f"  ECoG均值: {stats['ecog_mean']:.2f}")
print(f"  ECoG标准差: {stats['ecog_std']:.2f}")
print(f"  ECoG范围: [{stats['ecog_min']:.2f}, {stats['ecog_max']:.2f}]")
print(f"  光电二极管唯一值: {stats['photodiode_unique']}")
print(f"  StimCode唯一值: {stats['stimcode_unique']}")
print(f"  GroupId唯一值: {stats['groupid_unique']}")

# 4. 保存数据
print("\n[4/5] 保存处理后的数据...")
np.save(OUTPUT_DIR / 'step1_raw_ecog.npy', ecog)
np.save(OUTPUT_DIR / 'step1_photodiode.npy', photodiode)
np.save(OUTPUT_DIR / 'step1_stimcode.npy', stimcode)
np.save(OUTPUT_DIR / 'step1_groupid.npy', groupid)
np.save(OUTPUT_DIR / 'step0_time.npy', time)

with open(OUTPUT_DIR / 'step1_stats.json', 'w') as f:
    json.dump(stats, f, indent=2)

print("  已保存到 data/ 目录")

# 5. 可视化
print("\n[5/5] 生成可视化图表...")

# 图1: 数据概览
fig, axes = plt.subplots(4, 1, figsize=(14, 10))

# 子图1: 前10个ECoG通道
time_sec = time[:12000]  # 前10秒
for i in range(10):
    axes[0].plot(time_sec, ecog[i, :12000] + i*100, linewidth=0.5, alpha=0.7)
axes[0].set_ylabel('ECoG Channels (1-10)\n[offset for clarity]')
axes[0].set_title('Step 1: Raw Data Overview', fontsize=14, fontweight='bold')
axes[0].grid(True, alpha=0.3)

# 子图2: 光电二极管
axes[1].plot(time_sec, photodiode[:12000], 'b-', linewidth=1)
axes[1].set_ylabel('Photodiode (Ch162)')
axes[1].grid(True, alpha=0.3)

# 子图3: StimCode
axes[2].plot(time_sec, stimcode[:12000], 'r-', linewidth=1)
axes[2].set_ylabel('StimCode (Ch163)')
axes[2].grid(True, alpha=0.3)

# 子图4: GroupId
axes[3].plot(time_sec, groupid[:12000], 'g-', linewidth=1)
axes[3].set_ylabel('GroupId (Ch164)')
axes[3].set_xlabel('Time (s)')
axes[3].grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig(FIGURE_DIR / 'step1_overview.png', dpi=150, bbox_inches='tight')
print(f"  已保存: {FIGURE_DIR / 'step1_overview.png'}")

# 图2: 通道统计
fig, axes = plt.subplots(2, 2, figsize=(12, 8))

# 子图1: 通道均值
channel_means = np.mean(ecog, axis=1)
axes[0, 0].plot(channel_means, 'o-', markersize=3)
axes[0, 0].set_xlabel('Channel Index')
axes[0, 0].set_ylabel('Mean Amplitude')
axes[0, 0].set_title('Channel Mean')
axes[0, 0].grid(True, alpha=0.3)

# 子图2: 通道标准差
channel_stds = np.std(ecog, axis=1)
axes[0, 1].plot(channel_stds, 'o-', markersize=3, color='orange')
axes[0, 1].set_xlabel('Channel Index')
axes[0, 1].set_ylabel('Standard Deviation')
axes[0, 1].set_title('Channel Std')
axes[0, 1].grid(True, alpha=0.3)

# 子图3: 通道幅度范围
channel_ranges = np.max(ecog, axis=1) - np.min(ecog, axis=1)
axes[1, 0].plot(channel_ranges, 'o-', markersize=3, color='green')
axes[1, 0].set_xlabel('Channel Index')
axes[1, 0].set_ylabel('Amplitude Range')
axes[1, 0].set_title('Channel Range (Max - Min)')
axes[1, 0].grid(True, alpha=0.3)

# 子图4: 整体分布直方图
axes[1, 1].hist(ecog.flatten()[::1000], bins=100, alpha=0.7, edgecolor='black')
axes[1, 1].set_xlabel('Amplitude')
axes[1, 1].set_ylabel('Count')
axes[1, 1].set_title('Amplitude Distribution (sampled)')
axes[1, 1].grid(True, alpha=0.3)

plt.suptitle('Step 1: Channel Statistics', fontsize=14, fontweight='bold')
plt.tight_layout()
plt.savefig(FIGURE_DIR / 'step1_channel_stats.png', dpi=150, bbox_inches='tight')
print(f"  已保存: {FIGURE_DIR / 'step1_channel_stats.png'}")

print("\n" + "=" * 60)
print("Step 1 完成!")
print("=" * 60)
print(f"\n输出文件:")
print(f"  数据: {OUTPUT_DIR}/step1_*.npy")
print(f"  统计: {OUTPUT_DIR}/step1_stats.json")
print(f"  图表: {FIGURE_DIR}/step1_*.png")
