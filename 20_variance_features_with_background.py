#!/usr/bin/env python3
"""
方差特征 + 背景类别的连续预测
结合两者优点：
1. 使用方差特征提高刺激识别准确率（之前达到100%）
2. 加入背景类别减少假阳性
"""

import numpy as np
import yaml
from pathlib import Path
from scipy import signal
from scipy.stats import kurtosis
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import balanced_accuracy_score, classification_report, confusion_matrix
import matplotlib.pyplot as plt

def load_config():
    config_path = Path(__file__).parent.parent / "config.yaml"
    with open(config_path) as f:
        return yaml.safe_load(f)

def bandpass_filter(data, lowcut, highcut, fs, order=4):
    """带通滤波"""
    nyq = 0.5 * fs
    low = lowcut / nyq
    high = highcut / nyq
    b, a = signal.butter(order, [low, high], btype='band')
    return signal.filtfilt(b, a, data, axis=1)

def extract_hilbert_envelope(data, lowcut, highcut, fs):
    """提取希尔伯特包络"""
    filtered = bandpass_filter(data, lowcut, highcut, fs)
    analytic = signal.hilbert(filtered, axis=1)
    envelope = np.abs(analytic)
    return envelope

def extract_variability_features(baseline_gamma, response_gamma):
    """
    提取方差特征（800维）
    包括：标准差、方差、变异系数、峰度
    """
    # Baseline归一化的平均包络（160维）
    baseline_power = np.mean(baseline_gamma, axis=1)
    response_power = np.mean(response_gamma, axis=1)
    baseline_std_for_norm = np.std(baseline_gamma, axis=1)
    baseline_std_for_norm[baseline_std_for_norm == 0] = 1
    normalized_response = (response_power - baseline_power) / baseline_std_for_norm

    # 标准差（160维）
    std_baseline = np.std(baseline_gamma, axis=1)
    std_response = np.std(response_gamma, axis=1)
    std_norm = (std_response - std_baseline) / baseline_std_for_norm

    # 方差比（160维）
    var_baseline = np.var(baseline_gamma, axis=1)
    var_response = np.var(response_gamma, axis=1)
    var_ratio = var_response / (var_baseline + 1e-10)

    # 变异系数差异（160维）
    mean_baseline = np.mean(baseline_gamma, axis=1)
    mean_response = np.mean(response_gamma, axis=1)
    cv_baseline = std_baseline / (mean_baseline + 1e-10)
    cv_response = std_response / (mean_response + 1e-10)
    cv_diff = cv_response - cv_baseline

    # 峰度差异（160维）
    kurt_baseline = kurtosis(baseline_gamma, axis=1)
    kurt_response = kurtosis(response_gamma, axis=1)
    kurt_diff = kurt_response - kurt_baseline

    # 组合所有特征（800维）
    features = np.concatenate([
        normalized_response,  # 160维
        std_norm,            # 160维
        var_ratio,           # 160维
        cv_diff,             # 160维
        kurt_diff            # 160维
    ])

    return features

def parse_annotations(annotation_file):
    """解析标注文件"""
    annotations = []
    with open(annotation_file) as f:
        lines = f.readlines()

    for line in lines[2:]:
        if line.strip() and '|' in line:
            parts = [p.strip() for p in line.split('|')[1:-1]]
            if len(parts) >= 9:
                try:
                    start_sample = int(parts[7])
                    end_sample = int(parts[8])
                    category = parts[5]

                    if end_sample <= start_sample:
                        continue

                    annotations.append({
                        'start_sample': start_sample,
                        'end_sample': end_sample,
                        'category': category
                    })
                except (ValueError, IndexError):
                    continue

    return annotations

def apply_class_strategy(labels, strategy):
    """应用类别合并策略"""
    if strategy == 'merge_both':
        mapping = {
            'Face': 'Human', 'Body': 'Human',
            'Digit': 'Text', 'Hiragana': 'Text', 'Kanji': 'Text'
        }
        return np.array([mapping.get(l, l) for l in labels])
    return np.array(labels)

def sample_background_windows(ecog_data, gamma_envelope, annotations, sr,
                              n_background_samples=50, min_gap_ms=1000):
    """
    从非刺激区域采样背景窗口
    """
    n_samples = ecog_data.shape[1]
    min_gap_samples = int(min_gap_ms / 1000 * sr)

    stimulus_mask = np.zeros(n_samples, dtype=bool)
    for ann in annotations:
        start = max(0, ann['start_sample'] - min_gap_samples)
        end = min(n_samples, ann['start_sample'] + min_gap_samples)
        stimulus_mask[start:end] = True

    background_regions = []
    in_background = False
    region_start = 0

    for i in range(n_samples):
        if not stimulus_mask[i] and not in_background:
            region_start = i
            in_background = True
        elif stimulus_mask[i] and in_background:
            if i - region_start > 1200:
                background_regions.append((region_start, i))
            in_background = False

    if in_background and n_samples - region_start > 1200:
        background_regions.append((region_start, n_samples))

    print(f"\n背景区域采样:")
    print(f"  找到 {len(background_regions)} 个背景区域")
    print(f"  总背景时长: {sum(end-start for start, end in background_regions)/sr:.1f}秒")

    background_features = []
    window_size = int(0.3 * sr)
    baseline_size = int(0.3 * sr)

    sampled = 0
    while sampled < n_background_samples and len(background_regions) > 0:
        region_idx = np.random.randint(len(background_regions))
        region_start, region_end = background_regions[region_idx]

        if region_end - region_start > window_size + baseline_size:
            pos = np.random.randint(region_start + baseline_size, region_end - window_size)

            baseline_start = pos - baseline_size
            baseline_end = pos
            window_start = pos
            window_end = pos + window_size

            baseline_gamma = gamma_envelope[:, baseline_start:baseline_end]
            window_gamma = gamma_envelope[:, window_start:window_end]

            # 使用方差特征
            features = extract_variability_features(baseline_gamma, window_gamma)

            background_features.append(features)
            sampled += 1

    print(f"  成功采样 {len(background_features)} 个背景样本")

    return np.array(background_features)

def extract_stimulus_locked_features(ecog_data, gamma_envelope, annotations, sr,
                                     baseline_window=(-0.3, 0.0),
                                     response_window=(0.1, 0.4)):
    """
    提取刺激锁定特征（使用方差特征）
    """
    features_list = []
    labels_list = []
    segment_ids = []

    for seg_id, ann in enumerate(annotations):
        category = ann['category']
        onset_sample = ann['start_sample']

        baseline_start = onset_sample + int(baseline_window[0] * sr)
        baseline_end = onset_sample + int(baseline_window[1] * sr)
        response_start = onset_sample + int(response_window[0] * sr)
        response_end = onset_sample + int(response_window[1] * sr)

        if baseline_start < 0 or response_end >= ecog_data.shape[1]:
            continue

        baseline_gamma = gamma_envelope[:, baseline_start:baseline_end]
        response_gamma = gamma_envelope[:, response_start:response_end]

        # 使用方差特征
        features = extract_variability_features(baseline_gamma, response_gamma)

        features_list.append(features)
        labels_list.append(category)
        segment_ids.append(seg_id)

    features = np.array(features_list)
    labels = np.array(labels_list)
    segment_ids = np.array(segment_ids)

    return features, labels, segment_ids

def predict_continuous(model, gamma_envelope, sr, window_size_ms=300, stride_ms=50,
                      baseline_window_ms=300):
    """
    在整个连续记录上进行滑动窗口预测（使用方差特征）
    """
    window_size_samples = int(window_size_ms / 1000 * sr)
    stride_samples = int(stride_ms / 1000 * sr)
    baseline_samples = int(baseline_window_ms / 1000 * sr)

    n_channels, n_samples = gamma_envelope.shape

    predictions = []
    probabilities = []
    window_centers = []

    print(f"\n连续预测参数:")
    print(f"  窗口大小: {window_size_ms}ms ({window_size_samples}个样本)")
    print(f"  步长: {stride_ms}ms ({stride_samples}个样本)")
    print(f"  Baseline窗口: {baseline_window_ms}ms ({baseline_samples}个样本)")
    print(f"  特征: 方差特征（800维）")
    print(f"  总时长: {n_samples/sr:.1f}秒")

    n_windows = 0
    for start_idx in range(baseline_samples, n_samples - window_size_samples, stride_samples):
        end_idx = start_idx + window_size_samples
        window_center = (start_idx + end_idx) // 2

        baseline_start = start_idx - baseline_samples
        baseline_end = start_idx
        baseline_gamma = gamma_envelope[:, baseline_start:baseline_end]

        window_gamma = gamma_envelope[:, start_idx:end_idx]

        # 使用方差特征
        features = extract_variability_features(baseline_gamma, window_gamma)

        pred = model.predict([features])[0]
        prob = model.predict_proba([features])[0]

        predictions.append(pred)
        probabilities.append(prob)
        window_centers.append(window_center)
        n_windows += 1

    print(f"  总窗口数: {n_windows}")
    print(f"  预测完成")

    return np.array(predictions), np.array(probabilities), np.array(window_centers)

def evaluate_predictions_at_stimuli(predictions, window_centers, annotations, sr):
    """
    在标注的刺激片段上评估预测性能
    """
    y_true = []
    y_pred = []

    for ann in annotations:
        category = ann['category']
        onset_sample = ann['start_sample']

        response_start = onset_sample + int(0.1 * sr)
        response_end = onset_sample + int(0.4 * sr)

        mask = (window_centers >= response_start) & (window_centers <= response_end)
        window_preds = predictions[mask]

        if len(window_preds) > 0:
            unique, counts = np.unique(window_preds, return_counts=True)
            majority_pred = unique[np.argmax(counts)]

            y_true.append(category)
            y_pred.append(majority_pred)

    return np.array(y_true), np.array(y_pred)

def plot_continuous_predictions_with_background(predictions, window_centers, annotations, sr,
                                               class_names, output_path):
    """
    可视化连续预测结果
    """
    time_seconds = window_centers / sr

    class_to_num = {cls: i for i, cls in enumerate(class_names)}
    pred_nums = np.array([class_to_num[p] for p in predictions])

    fig, ax = plt.subplots(figsize=(20, 6))

    ax.plot(time_seconds, pred_nums, 'b-', alpha=0.3, linewidth=0.5)
    ax.scatter(time_seconds, pred_nums, c=pred_nums, cmap='tab10', s=1, alpha=0.5)

    for ann in annotations:
        onset_time = ann['start_sample'] / sr
        category = ann['category']

        if category in class_to_num:
            cat_num = class_to_num[category]

            ax.axvline(onset_time, color='red', alpha=0.3, linewidth=1, linestyle='--')

            response_start = onset_time + 0.1
            response_end = onset_time + 0.4
            ax.axvspan(response_start, response_end, alpha=0.1, color='green')

            ax.text(onset_time, cat_num, category, fontsize=6, rotation=90,
                   verticalalignment='bottom')

    ax.set_xlabel('Time (seconds)', fontsize=12)
    ax.set_ylabel('Predicted Class', fontsize=12)
    ax.set_yticks(range(len(class_names)))
    ax.set_yticklabels(class_names)
    ax.set_title('Continuous Prediction: Variance Features + Background Class', fontsize=14)
    ax.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig(output_path, dpi=150)
    print(f"\n预测可视化已保存到: {output_path}")
    plt.close()

def main():
    print("="*70)
    print("方差特征 + 背景类别的连续预测")
    print("="*70)

    config = load_config()

    base_dir = Path(__file__).parent.parent
    ecog_path = base_dir / config['data']['ecog_path']
    annotation_file = base_dir / config['data']['annotation_path']

    sr = config['data']['sampling_rate']
    class_strategy = config['task']['class_strategy']

    gamma_low = 110
    gamma_high = 140

    print(f"\n数据参数:")
    print(f"  采样率: {sr} Hz")
    print(f"  高频gamma: {gamma_low}-{gamma_high} Hz")
    print(f"  类别策略: {class_strategy}")
    print(f"  特征: 方差特征（800维）")
    print(f"  包含背景类别: 是")

    print("\n加载数据...")
    ecog_data = np.load(ecog_path)
    print(f"ECoG数据形状: {ecog_data.shape}")
    print(f"总时长: {ecog_data.shape[1]/sr:.1f}秒")

    print("解析标注...")
    all_annotations = parse_annotations(annotation_file)
    stimulus_annotations = [a for a in all_annotations if a['category'] != 'bg']
    print(f"刺激标注数: {len(stimulus_annotations)}")

    print(f"\n提取高频gamma包络...")
    gamma_envelope = extract_hilbert_envelope(ecog_data, gamma_low, gamma_high, sr)

    # 步骤1: 提取刺激特征
    print("\n步骤1: 提取刺激特征（方差特征）")
    stim_features, stim_labels, segment_ids = extract_stimulus_locked_features(
        ecog_data, gamma_envelope, stimulus_annotations, sr
    )
    stim_labels = apply_class_strategy(stim_labels, class_strategy)

    print(f"刺激样本数: {len(stim_features)}")
    print(f"特征维度: {stim_features.shape[1]}")

    # 步骤2: 采样背景特征
    print("\n步骤2: 采样背景特征（方差特征）")
    bg_features = sample_background_windows(
        ecog_data, gamma_envelope, stimulus_annotations, sr,
        n_background_samples=50
    )

    # 步骤3: 合并训练数据
    print("\n步骤3: 合并训练数据")
    train_features = np.vstack([stim_features, bg_features])
    train_labels = np.concatenate([stim_labels, ['Background'] * len(bg_features)])

    print(f"总训练样本数: {len(train_features)}")
    unique_classes, counts = np.unique(train_labels, return_counts=True)
    print(f"\n类别分布:")
    for cls, cnt in zip(unique_classes, counts):
        print(f"  {cls}: {cnt}")

    # 步骤4: 训练模型
    print("\n步骤4: 训练模型")
    model = LogisticRegression(max_iter=1000, random_state=42, C=1.0, class_weight='balanced')
    model.fit(train_features, train_labels)
    print("模型训练完成")

    # 步骤5: 连续预测
    print("\n步骤5: 在整个视频上进行连续预测")
    predictions, probabilities, window_centers = predict_continuous(
        model, gamma_envelope, sr,
        window_size_ms=300,
        stride_ms=50
    )

    # 步骤6: 评估
    print("\n步骤6: 评估预测性能（在标注的刺激片段）")

    ann_labels = [ann['category'] for ann in stimulus_annotations]
    ann_labels = apply_class_strategy(ann_labels, class_strategy)
    for i, ann in enumerate(stimulus_annotations):
        ann['category'] = ann_labels[i]

    y_true, y_pred = evaluate_predictions_at_stimuli(
        predictions, window_centers, stimulus_annotations, sr
    )

    ba = balanced_accuracy_score(y_true, y_pred)
    acc = np.mean(y_true == y_pred)

    print(f"\n总体性能（刺激片段）:")
    print(f"  Balanced Accuracy: {ba*100:.2f}%")
    print(f"  Accuracy: {acc*100:.2f}%")
    print(f"  评估样本数: {len(y_true)}")

    print(f"\n各类别性能:")
    stim_classes = np.unique(stim_labels)
    for cls in stim_classes:
        mask = y_true == cls
        if np.sum(mask) > 0:
            cls_acc = np.mean(y_pred[mask] == y_true[mask])
            correct = np.sum(y_pred[mask] == y_true[mask])
            total = np.sum(mask)
            print(f"  {cls:8s}: {cls_acc*100:5.2f}% ({correct}/{total})")

    # 混淆矩阵
    print(f"\n混淆矩阵（刺激片段，包含Background预测）:")
    all_classes = list(stim_classes) + ['Background']
    cm = confusion_matrix(y_true, y_pred, labels=all_classes)
    header = "真实\\预测"
    print(f"{header:<12s}", end="")
    for cls in all_classes:
        print(f"{cls:>12s}", end="")
    print()
    for i, cls in enumerate(stim_classes):
        print(f"{cls:<12s}", end="")
        for j in range(len(all_classes)):
            print(f"{cm[i,j]:>12d}", end="")
        print()

    # 步骤7: 可视化
    print("\n步骤7: 可视化连续预测")
    output_dir = base_dir / "output" / "variance_features_with_background"
    output_dir.mkdir(parents=True, exist_ok=True)

    plot_continuous_predictions_with_background(
        predictions, window_centers, stimulus_annotations, sr,
        class_names=unique_classes,
        output_path=output_dir / "continuous_predictions_variance_bg.png"
    )

    # 保存结果
    print("\n保存结果...")
    np.save(output_dir / "predictions.npy", predictions)
    np.save(output_dir / "probabilities.npy", probabilities)
    np.save(output_dir / "window_centers.npy", window_centers)

    results = {
        'method': 'variance_features_with_background',
        'feature_dim': 800,
        'ba': float(ba),
        'acc': float(acc),
        'n_train_samples': len(train_features),
        'n_stimulus_samples': len(stim_features),
        'n_background_samples': len(bg_features),
        'n_prediction_windows': len(predictions),
        'window_size_ms': 300,
        'stride_ms': 50,
        'class_performance': {
            cls: {
                'accuracy': float(np.mean(y_pred[y_true == cls] == y_true[y_true == cls])),
                'n_samples': int(np.sum(y_true == cls))
            }
            for cls in stim_classes
        }
    }

    with open(output_dir / "results.yaml", 'w') as f:
        yaml.dump(results, f, default_flow_style=False)

    print(f"\n结果已保存到: {output_dir}/")

    # 统计预测分布
    print("\n预测统计（整个视频）:")
    print(f"  总预测窗口数: {len(predictions)}")
    pred_unique, pred_counts = np.unique(predictions, return_counts=True)
    print(f"  预测类别分布:")
    for cls, cnt in zip(pred_unique, pred_counts):
        print(f"    {cls}: {cnt} ({cnt/len(predictions)*100:.1f}%)")

    print("\n" + "="*70)
    print("完成！")
    print("="*70)

if __name__ == "__main__":
    main()
