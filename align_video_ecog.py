"""
视频-ECoG对齐脚本
目标：
1. 检测光电二极管信号的跳变（ECoG时间轴）
2. 检测视频左下角闪烁方块的变化（视频时间轴）
3. 建立ECoG采样点与视频帧的映射关系
"""

import numpy as np
import matplotlib.pyplot as plt
import cv2
from pathlib import Path

print("=" * 70)
print("视频-ECoG对齐分析")
print("=" * 70)

# 创建输出目录
output_dir = Path('alignment')
output_dir.mkdir(exist_ok=True)

# ============================================================================
# Part 1: 检测光电二极管跳变（ECoG时间轴）
# ============================================================================
print("\n1. 检测光电二极管信号跳变")
print("-" * 70)

# 加载原始数据
import scipy.io as sio
mat_data = sio.loadmat('../data/Walk.mat')
data = mat_data['y']  # shape: (164, N_samples)
sr = int(mat_data['SR'][0, 0])  # 采样率
photodiode = data[162, :]  # Ch162是光电二极管

print(f"  光电二极管信号长度: {len(photodiode)} 采样点 ({len(photodiode)/sr:.2f} 秒)")
print(f"  信号范围: [{photodiode.min():.3f}, {photodiode.max():.3f}]")
print(f"  信号均值: {photodiode.mean():.3f}")
print(f"  信号标准差: {photodiode.std():.3f}")

# 二值化光电二极管信号
threshold = (photodiode.max() + photodiode.min()) / 2
photodiode_binary = (photodiode > threshold).astype(int)

# 检测跳变：0→1 (上升沿) 和 1→0 (下降沿)
diff = np.diff(photodiode_binary)
rising_edges = np.where(diff == 1)[0] + 1  # 0→1
falling_edges = np.where(diff == -1)[0] + 1  # 1→0
all_edges = np.sort(np.concatenate([rising_edges, falling_edges]))

print(f"\n  检测到的跳变:")
print(f"    上升沿 (0→1): {len(rising_edges)} 个")
print(f"    下降沿 (1→0): {len(falling_edges)} 个")
print(f"    总跳变数: {len(all_edges)} 个")

# 计算跳变间隔
if len(all_edges) > 1:
    intervals = np.diff(all_edges)
    print(f"\n  跳变间隔统计:")
    print(f"    平均间隔: {intervals.mean():.1f} 采样点 ({intervals.mean()/sr*1000:.1f} ms)")
    print(f"    中位数间隔: {np.median(intervals):.1f} 采样点 ({np.median(intervals)/sr*1000:.1f} ms)")
    print(f"    最小间隔: {intervals.min()} 采样点 ({intervals.min()/sr*1000:.1f} ms)")
    print(f"    最大间隔: {intervals.max()} 采样点 ({intervals.max()/sr*1000:.1f} ms)")

# 保存跳变时间点
np.save(output_dir / 'photodiode_edges.npy', all_edges)
np.save(output_dir / 'photodiode_rising_edges.npy', rising_edges)
np.save(output_dir / 'photodiode_falling_edges.npy', falling_edges)

print(f"\n  已保存: {output_dir}/photodiode_edges.npy")

# ============================================================================
# Part 2: 检测视频左下角闪烁方块（视频时间轴）
# ============================================================================
print("\n2. 检测视频左下角闪烁方块")
print("-" * 70)

video_path = '../data/walk.mp4'
if not Path(video_path).exists():
    print(f"  警告: 视频文件不存在: {video_path}")
    print("  请提供正确的视频路径")
else:
    cap = cv2.VideoCapture(video_path)
    
    if not cap.isOpened():
        print(f"  错误: 无法打开视频文件")
    else:
        # 获取视频信息
        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        duration = total_frames / fps
        
        print(f"  视频信息:")
        print(f"    分辨率: {width} x {height}")
        print(f"    帧率: {fps:.2f} fps")
        print(f"    总帧数: {total_frames}")
        print(f"    时长: {duration:.2f} 秒")
        
        # 定义左下角区域（假设方块在左下角，大小约为视频的1/10）
        roi_size = min(width, height) // 10
        roi_x1, roi_y1 = 0, height - roi_size
        roi_x2, roi_y2 = roi_size, height
        
        print(f"\n  检测区域 (ROI):")
        print(f"    位置: 左下角")
        print(f"    坐标: ({roi_x1}, {roi_y1}) 到 ({roi_x2}, {roi_y2})")
        print(f"    大小: {roi_size} x {roi_size} 像素")
        
        # 逐帧读取并检测亮度
        print(f"\n  正在分析 {total_frames} 帧...")
        frame_brightness = []
        frame_idx = 0
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            # 提取左下角ROI
            roi = frame[roi_y1:roi_y2, roi_x1:roi_x2]
            
            # 转换为灰度并计算平均亮度
            gray_roi = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
            brightness = gray_roi.mean()
            frame_brightness.append(brightness)
            
            frame_idx += 1
            if frame_idx % 1000 == 0:
                print(f"    已处理: {frame_idx}/{total_frames} 帧 ({frame_idx/total_frames*100:.1f}%)")
        
        cap.release()
        
        frame_brightness = np.array(frame_brightness)
        print(f"\n  亮度统计:")
        print(f"    范围: [{frame_brightness.min():.1f}, {frame_brightness.max():.1f}]")
        print(f"    均值: {frame_brightness.mean():.1f}")
        print(f"    标准差: {frame_brightness.std():.1f}")
        
        # 二值化亮度信号
        brightness_threshold = (frame_brightness.max() + frame_brightness.min()) / 2
        brightness_binary = (frame_brightness > brightness_threshold).astype(int)
        
        # 检测亮度跳变
        brightness_diff = np.diff(brightness_binary)
        video_rising = np.where(brightness_diff == 1)[0] + 1  # 暗→亮
        video_falling = np.where(brightness_diff == -1)[0] + 1  # 亮→暗
        video_edges = np.sort(np.concatenate([video_rising, video_falling]))
        
        print(f"\n  检测到的亮度跳变:")
        print(f"    暗→亮: {len(video_rising)} 个")
        print(f"    亮→暗: {len(video_falling)} 个")
        print(f"    总跳变数: {len(video_edges)} 个")
        
        # 计算跳变间隔
        if len(video_edges) > 1:
            video_intervals = np.diff(video_edges)
            print(f"\n  跳变间隔统计:")
            print(f"    平均间隔: {video_intervals.mean():.1f} 帧 ({video_intervals.mean()/fps*1000:.1f} ms)")
            print(f"    中位数间隔: {np.median(video_intervals):.1f} 帧 ({np.median(video_intervals)/fps*1000:.1f} ms)")
            print(f"    最小间隔: {video_intervals.min()} 帧 ({video_intervals.min()/fps*1000:.1f} ms)")
            print(f"    最大间隔: {video_intervals.max()} 帧 ({video_intervals.max()/fps*1000:.1f} ms)")
        
        # 保存结果
        np.save(output_dir / 'video_frame_brightness.npy', frame_brightness)
        np.save(output_dir / 'video_edges.npy', video_edges)
        np.save(output_dir / 'video_rising_edges.npy', video_rising)
        np.save(output_dir / 'video_falling_edges.npy', video_falling)
        
        video_info = {
            'fps': fps,
            'total_frames': total_frames,
            'width': width,
            'height': height,
            'duration': duration,
            'roi': (roi_x1, roi_y1, roi_x2, roi_y2)
        }
        np.save(output_dir / 'video_info.npy', video_info)
        
        print(f"\n  已保存: {output_dir}/video_frame_brightness.npy")
        print(f"  已保存: {output_dir}/video_edges.npy")
        print(f"  已保存: {output_dir}/video_info.npy")

# ============================================================================
# Part 3: 可视化
# ============================================================================
print("\n3. 生成可视化")
print("-" * 70)

fig = plt.figure(figsize=(16, 10))

# 子图1: 光电二极管原始信号
ax1 = plt.subplot(4, 1, 1)
time_ecog = np.arange(len(photodiode)) / sr
ax1.plot(time_ecog, photodiode, 'b-', linewidth=0.5, alpha=0.7)
ax1.axhline(threshold, color='r', linestyle='--', label=f'Threshold={threshold:.2f}')
ax1.set_xlabel('Time (s)')
ax1.set_ylabel('Photodiode Signal')
ax1.set_title('Photodiode Signal (ECoG Timeline)')
ax1.legend()
ax1.grid(True, alpha=0.3)

# 子图2: 光电二极管二值化 + 跳变标记
ax2 = plt.subplot(4, 1, 2)
ax2.plot(time_ecog, photodiode_binary, 'b-', linewidth=1)
for edge in rising_edges[:50]:  # 只显示前50个
    ax2.axvline(edge/sr, color='g', alpha=0.3, linewidth=0.5)
for edge in falling_edges[:50]:
    ax2.axvline(edge/sr, color='r', alpha=0.3, linewidth=0.5)
ax2.set_xlabel('Time (s)')
ax2.set_ylabel('Binary State')
ax2.set_title(f'Photodiode Binary Signal (Green=Rising, Red=Falling, Total={len(all_edges)} edges)')
ax2.set_ylim([-0.1, 1.1])
ax2.grid(True, alpha=0.3)

# 子图3: 视频亮度信号（如果存在）
if Path(output_dir / 'video_frame_brightness.npy').exists():
    frame_brightness = np.load(output_dir / 'video_frame_brightness.npy')
    video_info = np.load(output_dir / 'video_info.npy', allow_pickle=True).item()
    fps = video_info['fps']
    time_video = np.arange(len(frame_brightness)) / fps
    
    ax3 = plt.subplot(4, 1, 3)
    ax3.plot(time_video, frame_brightness, 'orange', linewidth=0.5, alpha=0.7)
    ax3.axhline(brightness_threshold, color='r', linestyle='--', label=f'Threshold={brightness_threshold:.1f}')
    ax3.set_xlabel('Time (s)')
    ax3.set_ylabel('Brightness')
    ax3.set_title('Video Corner Brightness (Video Timeline)')
    ax3.legend()
    ax3.grid(True, alpha=0.3)
    
    # 子图4: 视频二值化 + 跳变标记
    ax4 = plt.subplot(4, 1, 4)
    ax4.plot(time_video, brightness_binary, 'orange', linewidth=1)
    video_edges = np.load(output_dir / 'video_edges.npy')
    video_rising = np.load(output_dir / 'video_rising_edges.npy')
    video_falling = np.load(output_dir / 'video_falling_edges.npy')
    for edge in video_rising[:50]:
        ax4.axvline(edge/fps, color='g', alpha=0.3, linewidth=0.5)
    for edge in video_falling[:50]:
        ax4.axvline(edge/fps, color='r', alpha=0.3, linewidth=0.5)
    ax4.set_xlabel('Time (s)')
    ax4.set_ylabel('Binary State')
    ax4.set_title(f'Video Binary Signal (Green=Dark→Bright, Red=Bright→Dark, Total={len(video_edges)} edges)')
    ax4.set_ylim([-0.1, 1.1])
    ax4.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig(output_dir / 'alignment_signals.png', dpi=150, bbox_inches='tight')
print(f"  已保存: {output_dir}/alignment_signals.png")

# ============================================================================
# Part 4: 对比分析
# ============================================================================
print("\n4. 对比分析")
print("-" * 70)

print(f"\n  光电二极管跳变数: {len(all_edges)}")
if Path(output_dir / 'video_edges.npy').exists():
    video_edges = np.load(output_dir / 'video_edges.npy')
    print(f"  视频亮度跳变数: {len(video_edges)}")
    print(f"  差异: {abs(len(all_edges) - len(video_edges))} 个")
    
    if len(all_edges) == len(video_edges):
        print(f"\n  ✓ 跳变数量匹配！可以建立一对一映射")
    else:
        print(f"\n  ✗ 跳变数量不匹配，需要进一步分析")

print("\n" + "=" * 70)
print("分析完成！")
print("=" * 70)
print(f"\n所有结果已保存到: {output_dir.absolute()}/")
