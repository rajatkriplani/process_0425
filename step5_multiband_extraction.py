"""
Step 5 (改进版): 多频段特征提取
- Theta (4-8 Hz)
- Alpha (8-13 Hz)
- Beta (13-30 Hz)
- Low Gamma (30-70 Hz)
- High Gamma (70-150 Hz)
- Broadband Gamma (110-140 Hz) - 主要特征
"""

import numpy as np
from scipy import signal
import matplotlib.pyplot as plt
import json
from pathlib import Path

# 配置
INPUT_DIR = Path('data')
OUTPUT_DIR = Path('data')
FIGURE_DIR = Path('figures')

SAMPLING_RATE = 1200  # Hz

# 频段定义
BANDS = {
    'theta': (4, 8),
    'alpha': (8, 13),
    'beta': (13, 30),
    'low_gamma': (30, 70),
    'high_gamma': (70, 150),
    'broadband_gamma': (110, 140)  # 主要特征
}

FILTER_ORDER = 4

print("=" * 60)
print("Step 5: 多频段特征提取")
print("=" * 60)

# 1. 加载数据
print("\n[1/6] 加载CAR后的数据...")
ecog_car = np.load(INPUT_DIR / 'step3_car.npy')
time = np.load(INPUT_DIR / 'step0_time.npy')
n_channels, n_samples = ecog_car.shape
print(f"  数据形状: {ecog_car.shape}")

# 加载坏通道信息
with open(INPUT_DIR / 'step4_bad_channels.json', 'r') as f:
    bad_channels_info = json.load(f)
    bad_channels = bad_channels_info['bad_channels']
    good_channels = bad_channels_info['good_channels']

print(f"  好通道数: {len(good_channels)}")

# 2. 为每个频段设计滤波器
print("\n[2/6] 设计带通滤波器...")
nyquist = SAMPLING_RATE / 2
filters = {}

for band_name, (low_freq, high_freq) in BANDS.items():
    low_norm = low_freq / nyquist
    high_norm = high_freq / nyquist
    b, a = signal.butter(FILTER_ORDER, [low_norm, high_norm], btype='band')
    filters[band_name] = (b, a)
    print(f"  {band_name}: {low_freq}-{high_freq} Hz")

# 3. 提取每个频段的特征
print("\n[3/6] 提取频段特征...")
band_features = {}

for band_name, (b, a) in filters.items():
    print(f"\n  处理 {band_name}...")
    
    # 带通滤波
    band_signal = np.zeros_like(ecog_car)
    for i in range(n_channels):
        if (i + 1) % 40 == 0:
            print(f"    滤波进度: {i+1}/{n_channels}")
        band_signal[i, :] = signal.filtfilt(b, a, ecog_car[i, :])
    
    # Hilbert变换提取包络
    band_envelope = np.zeros_like(ecog_car)
    for i in range(n_channels):
        if (i + 1) % 40 == 0:
            print(f"    包络进度: {i+1}/{n_channels}")
        analytic = signal.hilbert(band_signal[i, :])
        band_envelope[i, :] = np.abs(analytic)
    
    band_features[band_name] = {
        'signal': band_signal,
        'envelope': band_envelope
    }
    
    print(f"    均值: {np.mean(band_envelope):.4f}")
    print(f"    标准差: {np.std(band_envelope):.4f}")

# 4. 保存所有频段特征
print("\n[4/6] 保存特征...")
for band_name, features in band_features.items():
    np.save(OUTPUT_DIR / f'step5_{band_name}_signal.npy', features['signal'])
    np.save(OUTPUT_DIR / f'step5_{band_name}_envelope.npy', features['envelope'])
    print(f"  已保存: {band_name}")

# 保存统计信息
stats = {}
for band_name, features in band_features.items():
    stats[band_name] = {
        'mean': float(np.mean(features['envelope'])),
        'std': float(np.std(features['envelope'])),
        'freq_range': BANDS[band_name]
    }

with open(OUTPUT_DIR / 'step5_multiband_stats.json', 'w') as f:
    json.dump(stats, f, indent=2)

print("  已保存统计信息")

# 5. 可视化
print("\n[5/6] 生成可视化图表...")

# 图1: 多频段信号对比
fig, axes = plt.subplots(len(BANDS), 1, figsize=(14, 12))

ch_idx = 50  # 代表性通道
time_window = slice(0, 6000)  # 前5秒

for idx, (band_name, features) in enumerate(band_features.items()):
    axes[idx].plot(time[time_window], features['signal'][ch_idx, time_window], 
                   linewidth=0.5, alpha=0.7)
    axes[idx].set_ylabel(f'{band_name}\n{BANDS[band_name][0]}-{BANDS[band_name][1]} Hz')
    if idx == 0:
        axes[idx].set_title(f'Step 5: Multi-band Signals (Channel {ch_idx})', 
                           fontsize=14, fontweight='bold')
    if idx == len(BANDS) - 1:
        axes[idx].set_xlabel('Time (s)')
    axes[idx].grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig(FIGURE_DIR / 'step5_multiband_signals.png', dpi=150, bbox_inches='tight')
print(f"  已保存: {FIGURE_DIR / 'step5_multiband_signals.png'}")

# 图2: 多频段包络对比
fig, axes = plt.subplots(len(BANDS), 1, figsize=(14, 12))

for idx, (band_name, features) in enumerate(band_features.items()):
    axes[idx].plot(time[time_window], features['envelope'][ch_idx, time_window], 
                   linewidth=1, alpha=0.7)
    axes[idx].set_ylabel(f'{band_name}\nEnvelope')
    if idx == 0:
        axes[idx].set_title(f'Step 5: Multi-band Envelopes (Channel {ch_idx})', 
                           fontsize=14, fontweight='bold')
    if idx == len(BANDS) - 1:
        axes[idx].set_xlabel('Time (s)')
    axes[idx].grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig(FIGURE_DIR / 'step5_multiband_envelopes.png', dpi=150, bbox_inches='tight')
print(f"  已保存: {FIGURE_DIR / 'step5_multiband_envelopes.png'}")

# 图3: 频段功率对比
fig, axes = plt.subplots(2, 3, figsize=(15, 8))
axes = axes.flatten()

for idx, (band_name, features) in enumerate(band_features.items()):
    # 计算所有好通道的平均包络
    good_ch_envelopes = features['envelope'][good_channels, :]
    mean_envelope = np.mean(good_ch_envelopes, axis=0)
    
    axes[idx].plot(time[time_window], mean_envelope[time_window], linewidth=1)
    axes[idx].set_title(f'{band_name} ({BANDS[band_name][0]}-{BANDS[band_name][1]} Hz)')
    axes[idx].set_xlabel('Time (s)')
    axes[idx].set_ylabel('Mean Envelope')
    axes[idx].grid(True, alpha=0.3)

plt.suptitle('Step 5: Average Envelope Across Good Channels', fontsize=14, fontweight='bold')
plt.tight_layout()
plt.savefig(FIGURE_DIR / 'step5_multiband_average.png', dpi=150, bbox_inches='tight')
print(f"  已保存: {FIGURE_DIR / 'step5_multiband_average.png'}")

print("\n" + "=" * 60)
print("Step 5 完成!")
print("=" * 60)
print("\n输出文件:")
print("  信号: data/step5_*_signal.npy")
print("  包络: data/step5_*_envelope.npy")
print("  统计: data/step5_multiband_stats.json")
print("  图表: figures/step5_*.png")
print("\n提取的频段:")
for band_name, (low, high) in BANDS.items():
    print(f"  - {band_name}: {low}-{high} Hz")
