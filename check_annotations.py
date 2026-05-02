"""
检查data目录中的标注信息文件
"""

import scipy.io as sio
import numpy as np
import xml.etree.ElementTree as ET

print("=" * 70)
print("检查标注信息文件")
print("=" * 70)

# ============================================================================
# 1. Walk_paradigmInfo.mat
# ============================================================================
print("\n1. Walk_paradigmInfo.mat")
print("-" * 70)

paradigm_info = sio.loadmat('../data/Walk_paradigmInfo.mat')

for key in paradigm_info.keys():
    if not key.startswith('__'):
        print(f"\n{key}:")
        data = paradigm_info[key]
        print(f"  类型: {type(data)}")
        print(f"  形状: {data.shape if hasattr(data, 'shape') else 'N/A'}")
        
        if isinstance(data, np.ndarray):
            if data.dtype.kind in ['U', 'S', 'O']:  # 字符串类型
                print(f"  内容: {data}")
            elif data.size < 20:
                print(f"  内容: {data}")
            else:
                print(f"  内容: (数据太大，省略)")

# ============================================================================
# 2. Walk_paradigm.xml
# ============================================================================
print("\n\n2. Walk_paradigm.xml")
print("-" * 70)

try:
    tree = ET.parse('../data/Walk_paradigm.xml')
    root = tree.getroot()
    
    print(f"根元素: {root.tag}")
    print(f"属性: {root.attrib}")
    
    def print_element(elem, indent=0):
        prefix = "  " * indent
        print(f"{prefix}{elem.tag}: {elem.attrib}")
        if elem.text and elem.text.strip():
            print(f"{prefix}  文本: {elem.text.strip()}")
        for child in elem:
            print_element(child, indent + 1)
    
    print("\nXML结构:")
    print_element(root)
    
except Exception as e:
    print(f"读取XML失败: {e}")

# ============================================================================
# 3. Walk_settings.txt
# ============================================================================
print("\n\n3. Walk_settings.txt")
print("-" * 70)

try:
    with open('../data/Walk_settings.txt', 'r') as f:
        content = f.read()
        print(content)
except Exception as e:
    print(f"读取失败: {e}")

# ============================================================================
# 4. 检查Walk.mat中是否有其他标注信息
# ============================================================================
print("\n\n4. Walk.mat 中的所有键")
print("-" * 70)

walk_data = sio.loadmat('../data/Walk.mat')

for key in walk_data.keys():
    if not key.startswith('__'):
        data = walk_data[key]
        print(f"\n{key}:")
        print(f"  类型: {type(data)}")
        if hasattr(data, 'shape'):
            print(f"  形状: {data.shape}")
        if hasattr(data, 'dtype'):
            print(f"  数据类型: {data.dtype}")

print("\n" + "=" * 70)
print("检查完成")
print("=" * 70)
