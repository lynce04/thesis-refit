"""
Baseline (E24): decision tree on the signed jump at the anchor.
Usage: python -m src.training.baseline
"""
import numpy as np
from sklearn.tree import DecisionTreeClassifier, export_text
from sklearn.metrics import f1_score, classification_report, confusion_matrix

data = np.load("data/processed/split.npz")
X_train, y_train = data["X_train"], data["y_train"]
X_val, y_val = data["X_val"], data["y_val"]

# 1 feature: jump at the anchor (index 6) minus the point before (index 5)
jump_train = (X_train[:, 6] - X_train[:, 5]).reshape(-1, 1)
jump_val = (X_val[:, 6] - X_val[:, 5]).reshape(-1, 1)

tree = DecisionTreeClassifier(max_depth=3, class_weight="balanced", random_state=0)
tree.fit(jump_train, y_train)

print(export_text(tree, feature_names=["jump_w"]))

pred_val = tree.predict(jump_val)
print(f"Macro-F1 (val): {f1_score(y_val, pred_val, average='macro'):.3f}")
print(classification_report(y_val, pred_val, digits=3))
print(confusion_matrix(y_val, pred_val))