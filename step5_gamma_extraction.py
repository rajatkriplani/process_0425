"""
Step 5: 频带提取 (Broadband Gamma)
- 应用110-140 Hz四阶Butterworth带通滤波器
- 提取高频gamma活动
- Hilbert变换计算包络
- 可视化频谱和gamma包络
"""

import numpy as np
import matplotlib.pyplot as plt
from scipy.signal import butter, filtfilt, hilbert
from scipy.signal import welch
import json
from pathlib import Path

# 配置
INPUT_DIR = Path('data')
OUTPUT_DIR = Path('data')
FIGURE_DIR = Path('figures')

SAMPLING_RATE = 1200  # Hz
GAMMA_LOW = 110  # Hz
GAMMA_HIGH = 140  # Hz
FILTER_ORDER = 4

print("=" * 60)
print("Step 5: Broadband Gamma提取 (110-140 Hz)")
print("=" * 60)

# 1. 加载数据
print("\n[1/5] 加载CAR后的数据...")
ecog_car = np.load(INPUT_DIR / 'step3_car.npy')
time = np.load(INPUT_DIR / 'step0_time.npy')

# 加载坏通道信息
with open(INPUT_DIR / 'step4_bad_channels.json', 'r') as f:
    bad_channel_info = json.load(f)
good_channels = np.array(bad_channel_info['good_channels'])

n_channels, n_samples = ecog_car.shape
print(f"  数据形状: {ecog_car.shape}")
print(f"  好通道数: {len(good_channels)}")

# 2. 设计带通滤波器
print(f"\n[2/5] 设计{GAMMA_LOW}-{GAMMA_HIGH} Hz带通滤波器 (阶数={FILTER_ORDER})...")
nyquist = SAMPLING_RATE / 2
low_normalized = GAMMA_LOW / nyquist
high_normalized = GAMMA_HIGH / nyquist
b, a = butter(FILTER_ORDER, [low_normalized, high_normalized], btype='band', analog=False)
print(f"  Nyquist频率: {nyquist} Hz")
print(f"  归一化频率范围: [{low_normalized:.4f}, {high_normalized:.4f}]")

# 3. 应用带通滤波器
print("\n[3/5] 应用带通滤波器到所有通道...")
ecog_gamma = np.zeros_like(ecog_car)

for ch in range(n_channels):
    if (ch + 1) % 40 == 0:
        print(f"  处理进度: {ch+1}/{n_channels}")
    ecog_gamma[ch, :] = filtfilt(b, a, ecog_car[ch, :])

print(f"  完成! 处理了 {n_channels} 个通道")

# 4. Hilbert变换提取包络
print("\n[4/5] 使用Hilbert变换提取gamma包络...")
ecog_gamma_envelope = np.zeros_like(ecog_gamma)

for ch in range(n_channels):
    if (ch + 1) % 40 == 0:
        print(f"  处理进度: {ch+1}/{n_channels}")
    analytic_signal = hilbert(ecog_gamma[ch, :])
    ecog_gamma_envelope[ch, :] = np.abs(analytic_signal)

print(f"  完成! 提取了 {n_channels} 个通道的包络")

# 统计
stats = {
    'gamma_band_hz': [GAMMA_LOW, GAMMA_HIGH],
    'filter_order': FILTER_ORDER,
    'n_good_channels': len(good_channels),
    'gamma_mean': float(np.mean(ecog_gamma)),
    'gamma_std': float(np.std(ecog_gamma)),
    'envelope_mean': float(np.mean(ecog_gamma_envelope)),
    'envelope_std': float(np.std(ecog_gamma_envelope)),
}

print(f"\n  Gamma信号均值: {stats['gamma_mean']:.6f}")
print(f"  Gamma信号标准差: {stats['gamma_std']:.4f}")
print(f"  包络均值: {stats['envelope_mean']:.4f}")
print(f"  包络标准差: {stats['envelope_std']:.4f}")

# 5. 保存数据
print("\n[5/5] 保存处理后的数据...")
np.save(OUTPUT_DIR / 'step5_gamma.npy', ecog_gamma)
np.save(OUTPUT_DIR / 'step5_gamma_envelope.npy', ecog_gamma_envelope)
with open(OUTPUT_DIR / 'step5_stats.json', 'w') as f:
    json.dump(stats, f, indent=2)
print("  已保存到 data/ 目录")

# 6. 可视化
print("\n[6/6] 生成可视化图表...")

# 图1: 信号对比
example_channels = good_channels[:4]  # 选择前4个好通道
time_window = slice(0, 12000)  # 前10秒
time_sec = time[time_window]

fig, axes = plt.subplots(len(example_channels), 3, figsize=(16, 10))

for idx, ch in enumerate(example_channels):
    # 左列: CAR信号
    axes[idx, 0].plot(time_sec, ecog_car[ch, time_window], 'b-', linewidth=0.5, alpha=0.7)
    axes[idx, 0].set_ylabel(f'Ch {ch+1}\nAmplitude')
    axes[idx, 0].grid(True, alpha=0.3)
    if idx == 0:
        axes[idx, 0].set_title('CAR Signal', fontweight='bold')
    if idx == len(example_channels) - 1:
        axes[idx, 0].set_xlabel('Time (s)')
    
    # 中列: Gamma滤波信号
    axes[idx, 1].plot(time_sec, ecog_gamma[ch, time_window], 'g-', linewidth=0.5, alpha=0.7)
    axes[idx, 1].set_ylabel(f'Ch {ch+1}\nAmplitude')
    axes[idx, 1].grid(True, alpha=0.3)
    if idx == 0:
        axes[idx, 1].set_title(f'Gamma ({GAMMA_LOW}-{GAMMA_HIGH} Hz)', fontweight='bold')
    if idx == len(example_channels) - 1:
        axes[idx, 1].set_xlabel('Time (s)')
    
    # 右列: Gamma包络
    axes[idx, 2].plot(time_sec, ecog_gamma_envelope[ch, time_window], 'r-', linewidth=0.8, alpha=0.7)
    axes[idx, 2].set_ylabel(f'Ch {ch+1}\nEnvelope')
    axes[idx, 2].grid(True, alpha=0.3)
    if idx == 0:
        axes[idx, 2].set_title('Gamma Envelope', fontweight='bold')
    if idx == len(example_channels) - 1:
        axes[idx, 2].set_xlabel('Time (s)')

plt.suptitle('Step 5: Broadband Gamma Extraction', fontsize=14, fontweight='bold')
plt.tight_layout()
plt.savefig(FIGURE_DIR / 'step5_gamma_extraction.png', dpi=150, bbox_inches='tight')
print(f"  已保存: {FIGURE_DIR / 'step5_gamma_extraction.png'}")

# 图2: 频谱分析
fig, axes = plt.subplots(2, 2, figsize=(12, 8))

# 选择一个好通道进行分析
ch_example = good_channels[0]

# 计算功率谱密度
freqs_car, psd_car = welch(ecog_car[ch_example, :], fs=SAMPLING_RATE, nperseg=2048)
freqs_gamma, psd_gamma = welch(ecog_gamma[ch_example, :], fs=SAMPLING_RATE, nperseg=2048)

# 子图1: CAR信号频谱 (全频段)
axes[0, 0].semilogy(freqs_car, psd_car, 'b-', linewidth=1)
axes[0, 0].axvspan(GAMMA_LOW, GAMMA_HIGH, alpha=0.3, color='green', label=f'{GAMMA_LOW}-{GAMMA_HIGH} Hz')
axes[0, 0].set_xlabel('Frequency (Hz)')
axes[0, 0].set_ylabel('PSD')
axes[0, 0].set_title(f'CAR Signal Spectrum (Ch {ch_example+1})')
axes[0, 0].legend()
axes[0, 0].grid(True, alpha=0.3)
axes[0, 0].set_xlim([0, 200])

# 子图2: Gamma滤波后频谱
axes[0, 1].semilogy(freqs_gamma, psd_gamma, 'g-', linewidth=1)
axes[0, 1].axvspan(GAMMA_LOW, GAMMA_HIGH, alpha=0.3, color='green', label=f'{GAMMA_LOW}-{GAMMA_HIGH} Hz')
axes[0, 1].set_xlabel('Frequency (Hz)')
axes[0, 1].set_ylabel('PSD')
axes[0, 1].set_title(f'Gamma Filtered Spectrum (Ch {ch_example+1})')
axes[0, 1].legend()
axes[0, 1].grid(True, alpha=0.3)
axes[0, 1].set_xlim([0, 200])

# 子图3: Gamma频段放大
freq_mask = (freqs_car >= 80) & (freqs_car <= 180)
axes[1, 0].semilogy(freqs_car[freq_mask], psd_car[freq_mask], 'b-', linewidth=1.5, label='CAR')
axes[1, 0].semilogy(freqs_gamma[freq_mask], psd_gamma[freq_mask], 'g-', linewidth=1.5, label='Gamma Filtered')
axes[1, 0].axvspan(GAMMA_LOW, GAMMA_HIGH, alpha=0.2, color='green')
axes[1, 0].set_xlabel('Frequency (Hz)')
axes[1, 0].set_ylabel('PSD')
axes[1, 0].set_title('Gamma Band Zoom (80-180 Hz)')
axes[1, 0].legend()
axes[1, 0].grid(True, alpha=0.3)

# 子图4: 所有好通道的gamma功率
gamma_power = np.mean(ecog_gamma_envelope[good_channels, :], axis=1)
axes[1, 1].bar(range(len(good_channels)), gamma_power, alpha=0.7, edgecolor='black', linewidth=0.5)
axes[1, 1].set_xlabel('Good Channel Index')
axes[1, 1].set_ylabel('Mean Gamma Power')
axes[1, 1].set_title(f'Gamma Power Across Good Channels (n={len(good_channels)})')
axes[1, 1].grid(True, alpha=0.3, axis='y')

plt.suptitle('Step 5: Frequency Domain Analysis', fontsize=14, fontweight='bold')
plt.tight_layout()
plt.savefig(FIGURE_DIR / 'step5_gamma_spectrum.png', dpi=150, bbox_inches='tight')
print(f"  已保存: {FIGURE_DIR / 'step5_gamma_spectrum.png'}")

print("\n" + "=" * 60)
print("Step 5 完成!")
print("=" * 60)
print(f"\n输出文件:")
print(f"  数据: {OUTPUT_DIR}/step5_gamma.npy")
print(f"  包络: {OUTPUT_DIR}/step5_gamma_envelope.npy")
print(f"  统计: {OUTPUT_DIR}/step5_stats.json")
print(f"  图表: {FIGURE_DIR}/step5_*.png")
