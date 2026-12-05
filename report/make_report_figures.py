"""Render the report figures at print size.

outputs/ is produced for screen viewing (8 x 6 in, small fonts). A report page is
about 15.5 cm wide, so those files would shrink to ~5 pt text. This script calls the
same plotting code in tasks.py on a smaller canvas, so the printed labels stay
around 7 pt. The data split and models below mirror main.py exactly.
"""
from pathlib import Path
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.datasets import load_iris
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import tasks
from task4_learning_replay import load_everything, probe_grid, KEY_EPOCHS

FIGS = ROOT / "report" / "figs"
FIGS.mkdir(parents=True, exist_ok=True)


def pipeline():
    """Same split, scaler, grid and models as main.py."""
    iris = load_iris()
    X, y = iris.data[:, 2:4], iris.target
    train, val = train_test_split(np.arange(len(y)), test_size=0.3,
                                  stratify=y, random_state=42)
    scaler = StandardScaler().fit(X[train])
    xx, yy = np.meshgrid(np.linspace(0.6, 7.3, 160), np.linspace(-0.1, 2.8, 120))
    grid = np.c_[xx.ravel(), yy.ravel()]

    models = {}
    for name, model in (("logistic", LogisticRegression(max_iter=500)),
                        ("forest", RandomForestClassifier(n_estimators=100,
                                                          random_state=42))):
        model.fit(scaler.transform(X[train]), y[train])
        p = model.predict_proba(scaler.transform(grid))
        models[name] = (model, p, model.classes_[p.argmax(1)].reshape(xx.shape))
    return X, y, grid, xx, yy, models


def fig_regions(models, X, y, xx, yy):
    fig, axes = plt.subplots(1, 2, figsize=(8.0, 3.5), layout="constrained",
                             sharey=True)
    for ax, name, tag in zip(axes, ("logistic", "forest"), ("(a)", "(b)")):
        tasks.plot_regions(ax, xx, yy, models[name][2], X, y)
        ax.set_title("")
        ax.text(0.02, 1.06, f"{tag} {name}", transform=ax.transAxes,
                fontsize=10, color=tasks.INK)
    fig.savefig(FIGS / "fig1_regions.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def fig_probabilities(models, xx, yy):
    fig, axes = plt.subplots(2, 3, figsize=(8.4, 5.0), layout="constrained",
                             sharey=True)
    for row, name in enumerate(("logistic", "forest")):
        tasks.plot_probabilities(axes[row], xx, yy, models[name][1].reshape(*xx.shape, -1),
                                 ("setosa", "versicolor", "virginica"))
        axes[row, 0].text(-0.30, 0.5, name, transform=axes[row, 0].transAxes,
                          rotation=90, va="center", ha="center", fontsize=9,
                          color=tasks.INK)
    fig.savefig(FIGS / "fig2_probabilities.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def fig_3d(X, y):
    iris = load_iris()
    mask = y > 0
    X3, y3 = iris.data[mask][:, [1, 2, 3]], y[mask]
    model3 = LogisticRegression(max_iter=1000).fit(X3, y3)

    for name, fn in (("fig3_boundary3d.png", tasks.plot_boundary_3d),
                     ("fig4_probability3d.png", tasks.plot_probability_3d)):
        fig = plt.figure(figsize=(5.4, 4.3))
        ax = fig.add_subplot(projection="3d")
        fn(ax, model3, X3, y3)
        fig.savefig(FIGS / name, dpi=220, bbox_inches="tight")
        plt.close(fig)


def fig_replay():
    X, y, train, val, scaler, weights, biases, history = load_everything()
    tasks.use_scaler(scaler)
    xx, yy, grid = probe_grid()

    fig, axes = plt.subplots(1, 3, figsize=(8.2, 3.1), layout="constrained",
                             sharey=True)
    for ax, e in zip(axes, KEY_EPOCHS):
        tasks.draw_frame(ax, (weights[e], biases[e]), grid, xx.shape, X, y)
        axes[0].set_ylabel(tasks.AX_LABEL_2D[1], color=tasks.INK, fontsize=9)
        ax.set_title(f"epoch {e}   train {history[e, 1]:.1%}   val {history[e, 2]:.1%}",
                     fontsize=8.5, color=tasks.INK)
    fig.savefig(FIGS / "fig5_replay.png", dpi=220, bbox_inches="tight")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(4.6, 3.0), layout="constrained")
    ax.plot(history[:, 0], history[:, 1], color=tasks.CLASS_INK[1], lw=1.4, label="train")
    ax.plot(history[:, 0], history[:, 2], color=tasks.CLASS_INK[2], lw=1.4, label="validation")
    for e in KEY_EPOCHS:
        ax.axvline(e, color=tasks.INK, lw=0.5, ls=":", alpha=0.45)
    ax.annotate("26.7%", (0, history[0, 2]), xytext=(6, -2), textcoords="offset points",
                fontsize=8, color=tasks.INK)
    ax.annotate("91.1%", (300, history[300, 2]), xytext=(6, -10),
                textcoords="offset points", fontsize=8, color=tasks.INK)
    ax.set_xlabel("epoch", fontsize=9, color=tasks.INK)
    ax.set_ylabel("accuracy", fontsize=9, color=tasks.INK)
    ax.set_ylim(0.2, 1.02)
    ax.tick_params(labelsize=8, colors=tasks.INK)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.legend(fontsize=8, frameon=False, loc="lower right")
    fig.savefig(FIGS / "fig6_curves.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    X, y, grid, xx, yy, models = pipeline()
    fig_regions(models, X, y, xx, yy)
    fig_probabilities(models, xx, yy)
    fig_3d(X, y)
    fig_replay()
    for p in sorted(FIGS.glob("*.png")):
        print(p.name, p.stat().st_size // 1024, "KB")
