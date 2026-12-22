"""Inference for the bundled numeric trees. No training library or OpenMP is needed."""

from functools import lru_cache
import numpy as np
from .state import MODEL


class Predictor:
    def __init__(self, key):
        text = (MODEL / (key + ".txt")).read_text(encoding="utf-8")
        parts = text.split("\nend of trees", 1)[0].split("\nTree=")

        def fields(block):
            return dict(line.split("=", 1) for line in block.splitlines() if "=" in line)

        meta = fields(parts[0])
        self.names = meta["feature_names"].split()
        self.binary = meta["objective"] == "binary sigmoid:1"
        if not self.binary and meta["objective"] != "regression":
            raise ValueError("不支持的模型目标")
        # A negative LightGBM node index means leaf -index-1. Store all
        # trees contiguously. Terminal nodes loop to themselves until every
        # tree in the batch has reached a leaf.
        roots = []
        columns = []
        cut = []
        left = []
        right = []
        values = []
        for block in parts[1:]:
            tree = fields(block)
            if (
                tree["num_cat"] != "0"
                or tree["is_linear"] != "0"
                or set(tree["decision_type"].split()) - {"2"}
            ):
                raise ValueError("不支持的决策树格式")
            offset = len(columns)
            roots.append(offset)
            n = int(tree["num_leaves"])
            leaf = offset + n - 1
            for dest, key in ((left, "left_child"), (right, "right_child")):
                dest.extend(offset + i if i >= 0 else leaf - 1 - i for i in map(int, tree[key].split()))
                dest.extend(range(leaf, leaf + n))
            columns.extend(map(int, tree["split_feature"].split()))
            columns.extend([0] * n)
            cut.extend(map(float, tree["threshold"].split()))
            cut.extend([0.0] * n)
            values.extend([0.0] * (n - 1))
            values.extend(map(float, tree["leaf_value"].split()))
        self.roots = np.asarray(roots, dtype=np.int32)
        self.columns = np.asarray(columns, dtype=np.int32)
        self.cut = np.asarray(cut)
        self.left = np.asarray(left, dtype=np.int32)
        self.right = np.asarray(right, dtype=np.int32)
        self.leaves = np.asarray(values)

    def feature_name(self):
        return self.names

    def predict(self, matrix, num_threads=1):
        x = np.ascontiguousarray(matrix, dtype=np.float32)
        if x.ndim != 2 or x.shape[1] != len(self.names) or not np.isfinite(x).all():
            raise ValueError("局势模型输入不完整")
        result = np.empty(len(x))
        for start in range(0, len(x), 256):
            batch = x[start : start + 256]
            rows = np.arange(len(batch))[:, None]
            node = np.broadcast_to(self.roots, (len(batch), len(self.roots)))
            for _ in range(64):
                choice = batch[rows, self.columns[node]] <= self.cut[node]
                next_node = np.where(choice, self.left[node], self.right[node])
                if np.array_equal(next_node, node):
                    break
                node = next_node
            else:
                raise ValueError("模型节点异常")
            result[start : start + len(batch)] = np.cumsum(self.leaves[node], axis=1)[:, -1]
        if self.binary:
            return 1 / (1 + np.exp(-result))
        return result


@lru_cache(maxsize=5)
def model(name):
    return Predictor(name)
