"""
运行改进版预处理Pipeline
整合两个repo的优势
"""

import subprocess
import sys
from pathlib import Path

# 改进版步骤
steps = [
    ('step0_trim_data.py', 'Step 0: 数据截断 (去除前5秒)'),
    ('step1_load_data.py', 'Step 1: 数据加载与质量检查'),
    ('step2_improved_preprocessing.py', 'Step 2: 去漂移 + 陷波滤波 (50Hz及谐波)'),
    ('step3_rereference.py', 'Step 3: 重参考 (CAR)'),
    ('step4_bad_channels.py', 'Step 4: 坏通道检测'),
    ('step4_time_offset_correction.py', 'Step 4b: 时间偏移校正'),
    ('step5_multiband_extraction.py', 'Step 5: 多频段特征提取 (6个频段)'),
    ('step6_multiband_normalization.py', 'Step 6: 多频段归一化'),
    ('step7_event_detection.py', 'Step 7: 事件检测与同步'),
    ('step8_trial_segmentation_improved.py', 'Step 8: 试次分割与Baseline归一化'),
]

print("=" * 70)
print("ECoG数据预处理Pipeline (改进版)")
print("整合Repo 1和Repo 2的优势")
print("=" * 70)

script_dir = Path(__file__).parent
print(f"\n工作目录: {script_dir}")

print("\n改进点:")
print("  ✓ 陷波滤波去除50Hz工频及谐波")
print("  ✓ 时间偏移校正 (ECoG与光电二极管同步)")
print("  ✓ 多频段特征提取 (theta, alpha, beta, low/high gamma)")
print("  ✓ 标准时间窗口 (Baseline [-300,0], Response [100,400])")
print("  ✓ Baseline归一化")

success_count = 0
failed_steps = []

for step_file, step_name in steps:
    print("\n" + "=" * 70)
    print(f"运行: {step_name}")
    print("=" * 70)
    
    step_path = script_dir / step_file
    
    if not step_path.exists():
        print(f"\n⚠ 跳过: {step_file} 不存在")
        continue
    
    try:
        result = subprocess.run(
            [sys.executable, str(step_path)],
            cwd=script_dir,
            check=True,
            capture_output=False,
            text=True
        )
        print(f"\n✓ {step_name} 完成!")
        success_count += 1
    except subprocess.CalledProcessError as e:
        print(f"\n✗ {step_name} 失败!")
        print(f"错误: {e}")
        failed_steps.append(step_name)
        
        # 询问是否继续
        response = input("\n是否继续运行后续步骤? (y/n): ")
        if response.lower() != 'y':
            break

# 总结
print("\n" + "=" * 70)
print("Pipeline运行完成!")
print("=" * 70)
print(f"\n成功: {success_count}/{len(steps)} 步骤")

if failed_steps:
    print(f"\n失败的步骤:")
    for step in failed_steps:
        print(f"  - {step}")
else:
    print("\n所有步骤都成功完成! ✓")
    print("\n输出文件位置:")
    print(f"  - 数据: {script_dir / 'data'}/")
    print(f"  - 图表: {script_dir / 'figures'}/")
    print("\n提取的特征:")
    print("  - theta (4-8 Hz)")
    print("  - alpha (8-13 Hz)")
    print("  - beta (13-30 Hz)")
    print("  - low_gamma (30-70 Hz)")
    print("  - high_gamma (70-150 Hz)")
    print("  - broadband_gamma (110-140 Hz) - 主要特征")
