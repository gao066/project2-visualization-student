# Project 2 · Iris 分类器可视化

用 Matplotlib 把训练好的分类器"看到的"东西画出来：二维平面上哪种花占哪块区域、
每个物种的概率怎么分布、三维特征空间里两个物种的分界线长什么样，以及训练过程中
这条分界线是怎么移动的。

仓库地址：<https://github.com/gao066/project2-visualization-student>

数据是 scikit-learn 自带的 Iris，只取花瓣长度 `x₃` 与花瓣宽度 `x₄` 两个特征（单位 cm）。
`main.py` 负责数据划分、标准化与模型拟合，`tasks.py` 只负责画图，两者互不越界。

![二维决策区域](outputs/logistic_regions.png)

## 环境与运行

```bash
python -m venv .venv
.venv/Scripts/activate        # Windows；macOS/Linux 用 source .venv/bin/activate
python -m pip install -r requirements.txt

python main.py                # 生成 Task 1–3 的六张图到 outputs/
python main.py --completed    # 同上，但只要还有未实现的绘图调用就以非零码退出
python task4_learning_replay.py   # Task 4：回放学习过程，生成 GIF 与关键帧图
```

`main.py --completed` 结束时打印 `Unfinished plotting calls: 0`，说明四个函数都已实现。

依赖：`numpy`、`matplotlib`、`scikit-learn`、`Pillow`（Pillow 只在写 GIF 时用到），
版本约束写在 `requirements.txt`。

## 目录结构

```
project2-visualization-student/
├── main.py                      # 数据、划分、标准化、拟合与出图调度（课程提供）
├── tasks.py                     # 四个绘图函数 + Task 4 的 draw_frame 钩子
├── task4_learning_replay.py     # Task 4 扩展：保存状态的逐帧回放
├── requirements.txt
├── data/
│   ├── learning_states.npz      # 301 个 epoch 的 W (2,3) 与 b (3,)
│   └── learning_history.csv     # 每个 epoch 的训练/验证准确率
├── task-sources/                # 课程讲义 Task-1~4.pdf
├── report/                      # 实验报告（docx / pdf / LaTeX 源与配图）
└── outputs/
    ├── logistic_regions.png         # Task 1
    ├── logistic_probabilities.png   # Task 1
    ├── forest_regions.png           # Task 1
    ├── forest_probabilities.png     # Task 1
    ├── boundary_3d.png              # Task 2
    ├── probability_3d.png           # Task 3
    ├── task4_replay_keyframes.png   # Task 4
    ├── task4_accuracy_curves.png    # Task 4
    └── task4_learning_replay.gif    # Task 4
```

## 任务与输出对照

| 任务 | 函数 | 画的什么 | 输出 |
| --- | --- | --- | --- |
| 1 · 二维决策区域 | `plot_regions` | 预测类别区域 + 实测花朵散点 | `logistic_regions.png`、`forest_regions.png` |
| 1 · 类别概率 | `plot_probabilities` | 三个物种各一张 0–1 概率图 | `logistic_probabilities.png`、`forest_probabilities.png` |
| 2 · 三维边界 | `plot_boundary_3d` | `P(virginica)=0.5` 平面 + 100 朵花 | `boundary_3d.png` |
| 3 · 三维概率 | `plot_probability_3d` | 15×11×11 探针的体积概率 | `probability_3d.png` |
| 4 · 扩展 | `draw_frame` | 301 个保存状态的学习过程 | `task4_*.png`、`task4_learning_replay.gif` |

## 实现上的几个要点

**二维区域**里 `contourf` 填的是 `argmax` 后的类别 ID，用 `levels=[-0.5, 0.5, 1.5, 2.5]`
把三个类别分成三条带，再用 `scatter` 把实测花朵压在上面，颜色与区域用同一套色。

**概率图**严格共用 `np.linspace(0, 1, 11)` 这一组 levels 和 `vmin=0, vmax=1`，
否则三张图的颜色不可比——同一个绿色在不同子图里代表不同概率是最常见的坑。

**三维平面**的模型是在原始厘米上拟合的，所以平面直接从系数解出来：
`x₄ = -(w₂x₂ + w₃x₃ + b)/w₄`。这条平面在坐标盒外会一路延伸，画图时裁掉盒外部分，
否则整张图被一张薄片糊住。平面取中性灰、透明度 0.22，是为了不跟 virginica 的墨绿撞色。
代入 x₂=3.00、x₃=5.00 得 x₄=1.57 cm，与讲义一致。

**三维概率**要注意列序：这个二分类模型的 `classes_` 是 `[1, 2]`（versicolor、virginica），
virginica 在第 1 列（从 0 数），不是三分类时的第 2 列。代码里用
`np.where(model.classes_ == 2)` 按类名取列，不靠记忆。

**三维散点的配色**同样按类名取：`y` 里存的是 1 和 2，直接 `CLASS_INK[int(k)]` 就是橙与墨绿，
再减 1 会把 versicolor 画成 setosa 的蓝、virginica 画成 versicolor 的橙，图例和点就对不上了。
空心圈外面套一圈白色描边，是因为 viridis 中段本身就是青绿，墨绿圈单靠颜色浮不出来。

## Task 4：回放学习过程

问题：**训练过程中，分类器划的区域是怎么变的？**

`learning_states.npz` 存了 301 个 epoch 的权重与偏置，`learning_history.csv` 存了每个
epoch 的训练/验证准确率。回放时不重新训练，固定花朵位置，只把 `(W, b)` 逐帧换掉：
`argmax(scaler.transform(probe) @ W + b)`。探针网格与 `main.py` 的完全相同，
标准化用的是在训练集上拟合的那个 scaler。

| epoch | 训练准确率 | 验证准确率 | 落在自己区域外的花 |
| --- | --- | --- | --- |
| 0 | 26.7% | 26.7% | 110 / 150 |
| 15 | 70.5% | 68.9% | 45 / 150 |
| 300 | 97.1% | 91.1% | 7 / 150 |

epoch 300 的预测区域与 `main.py` 里 logistic 回归的区域有 94.2% 的网格点一致，
说明回放用的确实是同一套划分和标准化，只是把训练过程中的中间状态展示出来。

![学习过程关键帧](outputs/task4_replay_keyframes.png)

## 结果摘要

固定划分下（105 训练 / 45 验证，`random_state=42`）：

- logistic 回归 41/45 = 91.1%，随机森林 43/45 = 95.6%，setosa 的 15 朵两个模型全对。
- 两个模型都错的是 77 号样本（versicolor，花瓣 5.0×1.7 cm，被判成 virginica）和
  106 号（virginica，4.5×1.7 cm，被判成 versicolor）。这两朵花瓣宽度都是 1.7 cm，
  长度相差 0.5 cm，正好卡在两类交界处。
- logistic 另外错了两朵小尺寸的 virginica（5.1×1.5 与 5.6×1.4 cm），随机森林把它们分对了，
  因为树模型可以直接在花瓣宽度上切一刀，而线性边界只能是一条斜线。

## 实验报告

`report/` 里是同一份报告的三种形式，正文 7 页（上限 8 页），六张图三张表：

- `实验报告_高晨翔_2025681114.docx`：主交付，按学校模板排的封面 + 正文 + 批阅页
- `实验报告_高晨翔_2025681114.pdf`：同一份文件的导出，方便直接看页数
- `main.tex`：同一内容的 LaTeX 源，在 Overleaf 上用 **XeLaTeX** 编译（需 Noto Serif CJK SC）

重新生成的方式：

```bash
python -m pip install -r report/requirements-report.txt
python report/make_report_figures.py   # 按印刷尺寸重绘 report/figs/ 下的六张图
python report/build_report.py          # 生成 docx（需要 python-docx）
python report/export_pdf.py            # 用 Word 导出 pdf 并打印页数（需要 pywin32 + Word）
```

`report/figs/` 里的图不是 `outputs/` 的简单复制：屏幕版是 8 × 6 英寸、字号偏小，直接印在
15.5 cm 宽的版心里只剩 5 pt 左右，所以报告用的图是用同一套 `tasks.py` 函数在小画布上重绘的，
打印出来大约 7 pt。`report/make_report_figures.py` 复刻了 `main.py` 的划分与模型参数，
保证和 `outputs/` 的结论一致。

## 作者

高晨翔（2025681114），深圳大学人工智能学院，Python 程序设计课程 Project 2。
实验报告见 `report/`。
