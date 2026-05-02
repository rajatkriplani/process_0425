"""
Step 2: 去漂移 (Drift Removal)
- 应用2 Hz四阶Butterworth高通滤波器
- 去除直流漂移和低频趋势
- 可视化滤波前后对比
"""

import numpy as np
import matplotlib.pyplot as plt
from scipy.signal import butter, filtfilt
import json
from pathlib import Path

# 配置
INPUT_DIR = Path('data')
OUTPUT_DIR = Path('data')
FIGURE_DIR = Path('figures')

SAMPLING_RATE = 1200  # Hz
HIGHPASS_CUTOFF = 2  # Hz
FILTER_ORDER = 4

print("=" * 60)
print("Step 2: 去漂移 (Drift Removal)")
print("=" * 60)

# 1. 加载数据
print("\n[1/4] 加载原始ECoG数据...")
ecog_raw = np.load(INPUT_DIR / 'step0_ecog.npy')
time = np.load(INPUT_DIR / 'step0_time.npy')
n_channels, n_samples = ecog_raw.shape
print(f"  数据形状: {ecog_raw.shape}")

# 2. 设计高通滤波器
print(f"\n[2/4] 设计{HIGHPASS_CUTOFF} Hz高通滤波器 (阶数={FILTER_ORDER})...")
nyquist = SAMPLING_RATE / 2
normalized_cutoff = HIGHPASS_CUTOFF / nyquist
b, a = butter(FILTER_ORDER, normalized_cutoff, btype='high', analog=False)
print(f"  Nyquist频率: {nyquist} Hz")
print(f"  归一化截止频率: {normalized_cutoff:.4f}")

# 3. 应用滤波器
print("\n[3/4] 应用高通滤波器到所有通道...")
ecog_highpass = np.zeros_like(ecog_raw)

for ch in range(n_channels):
    if (ch + 1) % 40 == 0:
        print(f"  处理进度: {ch+1}/{n_channels}")
    ecog_highpass[ch, :] = filtfilt(b, a, ecog_raw[ch, :])

print(f"  完成! 处理了 {n_channels} 个通道")

# 统计
stats = {
    'highpass_cutoff_hz': HIGHPASS_CUTOFF,
    'filter_order': FILTER_ORDER,
    'raw_mean': float(np.mean(ecog_raw)),
    'raw_std': float(np.std(ecog_raw)),
    'highpass_mean': float(np.mean(ecog_highpass)),
    'highpass_std': float(np.std(ecog_highpass)),
}

print(f"\n  原始信号均值: {stats['raw_mean']:.4f}")
print(f"  滤波后均值: {stats['highpass_mean']:.4f}")
print(f"  原始信号标准差: {stats['raw_std']:.4f}")
print(f"  滤波后标准差: {stats['highpass_std']:.4f}")

# 4. 保存数据
print("\n[4/4] 保存处理后的数据...")
np.save(OUTPUT_DIR / 'step2_highpass.npy', ecog_highpass)
with open(OUTPUT_DIR / 'step2_stats.json', 'w') as f:
    json.dump(stats, f, indent=2)
print("  已保存到 data/ 目录")

# 5. 可视化
print("\n[5/5] 生成可视化图表...")

# 选择几个代表性通道
example_channels = [0, 40, 80, 120]
time_window = slice(0, 12000)  # 前10秒
time_sec = time[time_window]

fig, axes = plt.subplots(len(example_channels), 2, figsize=(14, 10))

for idx, ch in enumerate(example_channels):
    # 左列: 原始信号
    axes[idx, 0].plot(time_sec, ecog_raw[ch, time_window], 'b-', linewidth=0.5, alpha=0.7)
    axes[idx, 0].set_ylabel(f'Ch {ch+1}\nAmplitude')
    axes[idx, 0].grid(True, alpha=0.3)
    if idx == 0:
        axes[idx, 0].set_title('Raw Signal', fontweight='bold')
    if idx == len(example_channels) - 1:
        axes[idx, 0].set_xlabel('Time (s)')
    
    # 右列: 滤波后信号
    axes[idx, 1].plot(time_sec, ecog_highpass[ch, time_window], 'r-', linewidth=0.5, alpha=0.7)
    axes[idx, 1].set_ylabel(f'Ch {ch+1}\nAmplitude')
    axes[idx, 1].grid(True, alpha=0.3)
    if idx == 0:
        axes[idx, 1].set_title(f'After {HIGHPASS_CUTOFF} Hz Highpass', fontweight='bold')
    if idx == len(example_channels) - 1:
        axes[idx, 1].set_xlabel('Time (s)')

plt.suptitle('Step 2: Drift Removal (Highpass Filtering)', fontsize=14, fontweight='bold')
plt.tight_layout()
plt.savefig(FIGURE_DIR / 'step2_drift_removal.png', dpi=150, bbox_inches='tight')
print(f"  已保存: {FIGURE_DIR / 'step2_drift_removal.png'}")

# 图2: 频谱对比
from scipy.signal import welch

fig, axes = plt.subplots(2, 2, figsize=(12, 8))

# 选择一个通道进行频谱分析
ch_example = 50

# 计算功率谱密度
freqs_raw, psd_raw = welch(ecog_raw[ch_example, :], fs=SAMPLING_RATE, nperseg=2048)
freqs_hp, psd_hp = welch(ecog_highpass[ch_example, :], fs=SAMPLING_RATE, nperseg=2048)

# 子图1: 原始信号频谱 (全频段)
axes[0, 0].semilogy(freqs_raw, psd_raw, 'b-', linewidth=1)
axes[0, 0].axvline(HIGHPASS_CUTOFF, color='r', linestyle='--', label=f'{HIGHPASS_CUTOFF} Hz cutoff')
axes[0, 0].set_xlabel('Frequency (Hz)')
axes[0, 0].set_ylabel('PSD')
axes[0, 0].set_title(f'Raw Signal Spectrum (Ch {ch_example+1})')
axes[0, 0].legend()
axes[0, 0].grid(True, alpha=0.3)

# 子图2: 滤波后频谱 (全频段)
axes[0, 1].semilogy(freqs_hp, psd_hp, 'r-', linewidth=1)
axes[0, 1].axvline(HIGHPASS_CUTOFF, color='r', linestyle='--', label=f'{HIGHPASS_CUTOFF} Hz cutoff')
axes[0, 1].set_xlabel('Frequency (Hz)')
axes[0, 1].set_ylabel('PSD')
axes[0, 1].set_title(f'Highpass Filtered Spectrum (Ch {ch_example+1})')
axes[0, 1].legend()
axes[0, 1].grid(True, alpha=0.3)

# 子图3: 低频段对比 (0-10 Hz)
freq_mask = freqs_raw <= 10
axes[1, 0].semilogy(freqs_raw[freq_mask], psd_raw[freq_mask], 'b-', linewidth=1.5, label='Raw')
axes[1, 0].semilogy(freqs_hp[freq_mask], psd_hp[freq_mask], 'r-', linewidth=1.5, label='Highpass')
axes[1, 0].axvline(HIGHPASS_CUTOFF, color='k', linestyle='--', alpha=0.5)
axes[1, 0].set_xlabel('Frequency (Hz)')
axes[1, 0].set_ylabel('PSD')
axes[1, 0].set_title('Low Frequency Band (0-10 Hz)')
axes[1, 0].legend()
axes[1, 0].grid(True, alpha=0.3)

# 子图4: 所有通道的均值变化
channel_means_raw = np.mean(ecog_raw, axis=1)
channel_means_hp = np.mean(ecog_highpass, axis=1)
axes[1, 1].plot(channel_means_raw, 'o-', markersize=3, label='Raw', alpha=0.7)
axes[1, 1].plot(channel_means_hp, 'o-', markersize=3, label='Highpass', alpha=0.7)
axes[1, 1].axhline(0, color='k', linestyle='--', alpha=0.5)
axes[1, 1].set_xlabel('Channel Index')
axes[1, 1].set_ylabel('Mean Amplitude')
axes[1, 1].set_title('Channel Means: Raw vs Highpass')
axes[1, 1].legend()
axes[1, 1].grid(True, alpha=0.3)

plt.suptitle('Step 2: Frequency Domain Analysis', fontsize=14, fontweight='bold')
plt.tight_layout()
plt.savefig(FIGURE_DIR / 'step2_spectrum.png', dpi=150, bbox_inches='tight')
print(f"  已保存: {FIGURE_DIR / 'step2_spectrum.png'}")

print("\n" + "=" * 60)
print("Step 2 完成!")
print("=" * 60)
print(f"\n输出文件:")
print(f"  数据: {OUTPUT_DIR}/step2_highpass.npy")
print(f"  统计: {OUTPUT_DIR}/step2_stats.json")
print(f"  图表: {FIGURE_DIR}/step2_*.png")
