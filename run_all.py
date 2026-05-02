"""
运行所有预处理步骤
"""

import subprocess
import sys
from pathlib import Path

# 所有步骤
steps = [
    ('step0_trim_data.py', 'Step 0: 数据截断 (去除前2秒)'),
    ('step1_load_data.py', 'Step 1: 数据加载与质量检查'),
    ('step2_drift_removal.py', 'Step 2: 去漂移 (2 Hz高通滤波)'),
    ('step3_rereference.py', 'Step 3: 重参考 (CAR)'),
    ('step4_bad_channels.py', 'Step 4: 坏通道检测'),
    ('step5_gamma_extraction.py', 'Step 5: Gamma提取 (110-140 Hz)'),
    ('step6_normalization.py', 'Step 6: 时间平滑与归一化'),
    ('step7_event_detection.py', 'Step 7: 事件检测与同步'),
    ('step8_trial_segmentation.py', 'Step 8: 试次分割'),
]

print("=" * 70)
print("ECoG数据预处理Pipeline - 运行所有步骤")
print("=" * 70)

# 切换到process_0425目录
script_dir = Path(__file__).parent
print(f"\n工作目录: {script_dir}")

success_count = 0
failed_steps = []

for step_file, step_name in steps:
    print("\n" + "=" * 70)
    print(f"运行: {step_name}")
    print("=" * 70)
    
    step_path = script_dir / step_file
    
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
        break  # 出错就停止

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
