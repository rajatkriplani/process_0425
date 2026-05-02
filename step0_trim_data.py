#!/usr/bin/env python3
"""
Step 0: 数据截断 - 去除前2秒的不稳定信号
"""

import numpy as np
import matplotlib.pyplot as plt
import os

# 配置
DATA_DIR = 'data'
FIGURES_DIR = 'figures'
TRIM_SECONDS = 5.0  # 截掉前5秒
SAMPLING_RATE = 1200

def main():
    print("=" * 60)
    print("Step 0: 数据截断")
    print("=" * 60)
    
    # 加载原始数据
    print("\n加载原始数据...")
    time = np.load(os.path.join(DATA_DIR, 'step0_time.npy'))
    ecog = np.load(os.path.join(DATA_DIR, 'step1_raw_ecog.npy'))
    photodiode = np.load(os.path.join(DATA_DIR, 'step1_photodiode.npy'))
    stimcode = np.load(os.path.join(DATA_DIR, 'step1_stimcode.npy'))
    groupid = np.load(os.path.join(DATA_DIR, 'step1_groupid.npy'))
    
    print(f"  原始数据长度: {len(time)} 采样点 ({time[-1]:.2f} 秒)")
    print(f"  采样率: {SAMPLING_RATE} Hz")
    
    # 找到截断点
    trim_samples = int(TRIM_SECONDS * SAMPLING_RATE)
    trim_time = time[trim_samples]
    
    print(f"\n截断设置:")
    print(f"  截掉前 {TRIM_SECONDS} 秒")
    print(f"  对应采样点: {trim_samples}")
    print(f"  实际截断时间: {trim_time:.3f} 秒")
    
    # 截断数据
    time_trimmed = time[trim_samples:] - time[trim_samples]  # 重置时间从0开始
    ecog_trimmed = ecog[:, trim_samples:]
    photodiode_trimmed = photodiode[trim_samples:]
    stimcode_trimmed = stimcode[trim_samples:]
    groupid_trimmed = groupid[trim_samples:]
    
    print(f"\n截断后数据:")
    print(f"  长度: {len(time_trimmed)} 采样点 ({time_trimmed[-1]:.2f} 秒)")
    print(f"  ECoG通道数: {ecog_trimmed.shape[0]}")
    
    # 保存截断后的数据
    print("\n保存截断后的数据...")
    np.save(os.path.join(DATA_DIR, 'step0_time.npy'), time_trimmed)
    np.save(os.path.join(DATA_DIR, 'step0_ecog.npy'), ecog_trimmed)
    np.save(os.path.join(DATA_DIR, 'step0_photodiode.npy'), photodiode_trimmed)
    np.save(os.path.join(DATA_DIR, 'step0_stimcode.npy'), stimcode_trimmed)
    np.save(os.path.join(DATA_DIR, 'step0_groupid.npy'), groupid_trimmed)
    
    # 可视化对比
    print("\n生成可视化...")
    fig, axes = plt.subplots(4, 1, figsize=(15, 10))
    
    # 选择几个代表性通道
    example_channels = [0, 50, 100]
    
    # 显示前10秒的对比
    samples_10s = min(12000, len(time))
    samples_10s_trimmed = min(12000, len(time_trimmed))
    
    # 原始信号
    for ch in example_channels:
        axes[0].plot(time[:samples_10s], ecog[ch, :samples_10s], 
                    linewidth=0.5, alpha=0.7, label=f'Ch{ch+1}')
    axes[0].axvline(trim_time, color='r', linestyle='--', linewidth=2, label=f'Trim at {TRIM_SECONDS}s')
    axes[0].set_ylabel('Amplitude (uV)')
    axes[0].set_title('Original Signal (first 10s)')
    axes[0].legend(loc='upper right')
    axes[0].grid(True, alpha=0.3)
    
    # 截断后信号
    for ch in example_channels:
        axes[1].plot(time_trimmed[:samples_10s_trimmed], ecog_trimmed[ch, :samples_10s_trimmed], 
                    linewidth=0.5, alpha=0.7, label=f'Ch{ch+1}')
    axes[1].set_ylabel('Amplitude (uV)')
    axes[1].set_title('Trimmed Signal (first 10s after trim)')
    axes[1].legend(loc='upper right')
    axes[1].grid(True, alpha=0.3)
    
    # StimCode对比
    axes[2].plot(time[:samples_10s], stimcode[:samples_10s], linewidth=1)
    axes[2].axvline(trim_time, color='r', linestyle='--', linewidth=2)
    axes[2].set_ylabel('StimCode')
    axes[2].set_title('StimCode (original timeline)')
    axes[2].grid(True, alpha=0.3)
    
    axes[3].plot(time_trimmed[:samples_10s_trimmed], stimcode_trimmed[:samples_10s_trimmed], linewidth=1)
    axes[3].set_ylabel('StimCode')
    axes[3].set_xlabel('Time (seconds)')
    axes[3].set_title('StimCode (after trim)')
    axes[3].grid(True, alpha=0.3)
    
    plt.tight_layout()
    output_path = os.path.join(FIGURES_DIR, 'step0_trim_comparison.png')
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    print(f"  已保存: {output_path}")
    
    # 统计信息
    print("\n截断后的数据统计:")
    print(f"  StimCode分布: {dict(zip(*np.unique(stimcode_trimmed, return_counts=True)))}")
    print(f"  GroupId分布: {dict(zip(*np.unique(groupid_trimmed, return_counts=True)))}")
    
    # 检查视频开始时间
    video_start_idx = np.where(groupid_trimmed == 1)[0]
    if len(video_start_idx) > 0:
        video_start_time = time_trimmed[video_start_idx[0]]
        print(f"  视频开始时间 (GroupId=1): {video_start_time:.2f} 秒")
    
    print("\n" + "=" * 60)
    print("Step 0 完成!")
    print("=" * 60)

if __name__ == '__main__':
    main()
