"""
Step 2 (改进版): 去漂移 + 陷波滤波
- 2Hz高通滤波去除漂移
- 50Hz陷波滤波去除工频干扰
- 100Hz, 150Hz陷波滤波去除谐波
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
HIGHPASS_FREQ = 2  # Hz
NOTCH_FREQS = [50, 100, 150]  # Hz - 工频及谐波
NOTCH_Q = 30  # 陷波滤波器的品质因数

print("=" * 60)
print("Step 2 (改进版): 去漂移 + 陷波滤波")
print("=" * 60)

# 1. 加载数据
print("\n[1/5] 加载截断后的ECoG数据...")
ecog_raw = np.load(INPUT_DIR / 'step0_ecog.npy')
time = np.load(INPUT_DIR / 'step0_time.npy')
n_channels, n_samples = ecog_raw.shape
print(f"  数据形状: {ecog_raw.shape}")

# 2. 设计高通滤波器
print(f"\n[2/5] 设计{HIGHPASS_FREQ} Hz高通滤波器...")
nyquist = SAMPLING_RATE / 2
high_norm = HIGHPASS_FREQ / nyquist
b_high, a_high = signal.butter(4, high_norm, btype='high')
print(f"  Nyquist频率: {nyquist} Hz")
print(f"  归一化截止频率: {high_norm:.4f}")

# 3. 设计陷波滤波器
print(f"\n[3/5] 设计陷波滤波器 (50Hz及谐波)...")
notch_filters = []
for freq in NOTCH_FREQS:
    b_notch, a_notch = signal.iirnotch(freq, NOTCH_Q, SAMPLING_RATE)
    notch_filters.append((b_notch, a_notch))
    print(f"  陷波频率: {freq} Hz, Q={NOTCH_Q}")

# 4. 应用滤波器
print(f"\n[4/5] 应用滤波器到所有通道...")
ecog_filtered = np.zeros_like(ecog_raw)

for i in range(n_channels):
    if (i + 1) % 40 == 0:
        print(f"  处理进度: {i+1}/{n_channels}")
    
    # 高通滤波
    sig = signal.filtfilt(b_high, a_high, ecog_raw[i, :])
    
    # 陷波滤波（依次应用50Hz, 100Hz, 150Hz）
    for b_notch, a_notch in notch_filters:
        sig = signal.filtfilt(b_notch, a_notch, sig)
    
    ecog_filtered[i, :] = sig

print(f"  完成! 处理了 {n_channels} 个通道")

# 统计
print(f"\n  原始信号均值: {np.mean(ecog_raw):.4f}")
print(f"  滤波后均值: {np.mean(ecog_filtered):.4f}")
print(f"  原始信号标准差: {np.std(ecog_raw):.4f}")
print(f"  滤波后标准差: {np.std(ecog_filtered):.4f}")

# 5. 保存
print(f"\n[5/5] 保存处理后的数据...")
np.save(OUTPUT_DIR / 'step2_filtered.npy', ecog_filtered)

stats = {
    'raw_mean': float(np.mean(ecog_raw)),
    'filtered_mean': float(np.mean(ecog_filtered)),
    'raw_std': float(np.std(ecog_raw)),
    'filtered_std': float(np.std(ecog_filtered)),
    'highpass_freq': HIGHPASS_FREQ,
    'notch_freqs': NOTCH_FREQS,
    'notch_q': NOTCH_Q
}

with open(OUTPUT_DIR / 'step2_stats.json', 'w') as f:
    json.dump(stats, f, indent=2)

print("  已保存到 data/ 目录")

# 6. 可视化
print("\n[6/6] 生成可视化图表...")

# 图1: 滤波效果对比
fig, axes = plt.subplots(3, 1, figsize=(14, 10))

# 选择一个代表性通道
ch_idx = 50
time_window = slice(0, 12000)  # 前10秒

# 原始信号
axes[0].plot(time[time_window], ecog_raw[ch_idx, time_window], 'b-', linewidth=0.5, alpha=0.7)
axes[0].set_ylabel('Raw Signal')
axes[0].set_title(f'Step 2: Filtering Effect (Channel {ch_idx})', fontsize=14, fontweight='bold')
axes[0].grid(True, alpha=0.3)

# 滤波后信号
axes[1].plot(time[time_window], ecog_filtered[ch_idx, time_window], 'r-', linewidth=0.5, alpha=0.7)
axes[1].set_ylabel('Filtered Signal')
axes[1].grid(True, alpha=0.3)

# 差异（去除的噪声）
diff = ecog_raw[ch_idx, :] - ecog_filtered[ch_idx, :]
axes[2].plot(time[time_window], diff[time_window], 'g-', linewidth=0.5, alpha=0.7)
axes[2].set_ylabel('Removed Noise')
axes[2].set_xlabel('Time (s)')
axes[2].grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig(FIGURE_DIR / 'step2_filtering_effect.png', dpi=150, bbox_inches='tight')
print(f"  已保存: {FIGURE_DIR / 'step2_filtering_effect.png'}")

# 图2: 功率谱对比
fig, axes = plt.subplots(2, 1, figsize=(14, 8))

# 计算功率谱
freqs_raw, psd_raw = signal.welch(ecog_raw[ch_idx, :], SAMPLING_RATE, nperseg=2048)
freqs_filt, psd_filt = signal.welch(ecog_filtered[ch_idx, :], SAMPLING_RATE, nperseg=2048)

# 原始信号功率谱
axes[0].semilogy(freqs_raw, psd_raw, 'b-', linewidth=1, alpha=0.7)
axes[0].set_ylabel('Power (Raw)')
axes[0].set_title(f'Power Spectrum Comparison (Channel {ch_idx})', fontsize=14, fontweight='bold')
axes[0].set_xlim([0, 200])
axes[0].grid(True, alpha=0.3)
# 标记陷波频率
for freq in NOTCH_FREQS:
    axes[0].axvline(freq, color='r', linestyle='--', alpha=0.5, linewidth=1)
    axes[0].text(freq, axes[0].get_ylim()[1]*0.5, f'{freq}Hz', rotation=90, va='bottom')

# 滤波后功率谱
axes[1].semilogy(freqs_filt, psd_filt, 'r-', linewidth=1, alpha=0.7)
axes[1].set_ylabel('Power (Filtered)')
axes[1].set_xlabel('Frequency (Hz)')
axes[1].set_xlim([0, 200])
axes[1].grid(True, alpha=0.3)
# 标记陷波频率
for freq in NOTCH_FREQS:
    axes[1].axvline(freq, color='r', linestyle='--', alpha=0.5, linewidth=1)

plt.tight_layout()
plt.savefig(FIGURE_DIR / 'step2_power_spectrum.png', dpi=150, bbox_inches='tight')
print(f"  已保存: {FIGURE_DIR / 'step2_power_spectrum.png'}")

print("\n" + "=" * 60)
print("Step 2 完成!")
print("=" * 60)
print("\n输出文件:")
print("  数据: data/step2_filtered.npy")
print("  统计: data/step2_stats.json")
print("  图表: figures/step2_*.png")
