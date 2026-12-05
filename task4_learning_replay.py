"""Task 4 extension: replay the saved classifier states as a learning animation.

The question this answers: how do the predicted petal-length / petal-width regions
change while the classifier trains? Every frame is a saved (W, b) pair, so nothing
is retrained here — the flower positions stay fixed and only the parameters move.

Run with:  python task4_learning_replay.py
"""
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter
from sklearn.datasets import load_iris
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

import tasks

OUT = Path("outputs")
KEY_EPOCHS = (0, 15, 300)
FRAME_STRIDE = 3  # 301 saved states -> 101 frames, about 6.7 s at 15 fps


def load_everything():
    """Rebuild exactly the split and scaler main.py uses."""
    iris = load_iris()
    X, y = iris.data[:, 2:4], iris.target
    train, val = train_test_split(np.arange(len(y)), test_size=0.3,
                                  stratify=y, random_state=42)
    scaler = StandardScaler().fit(X[train])

    states = np.load("data/learning_states.npz")
    history = np.loadtxt("data/learning_history.csv", delimiter=",", skiprows=1)
    return X, y, train, val, scaler, states["weights"], states["biases"], history


def probe_grid():
    xx, yy = np.meshgrid(np.linspace(0.6, 7.3, 160), np.linspace(-0.1, 2.8, 120))
    return xx, yy, np.c_[xx.ravel(), yy.ravel()]


def replay_frames(X, y, weights, biases, history, xx, yy, grid):
    """Yield one painted frame per saved state (used by the GIF writer)."""
    epochs = list(range(0, weights.shape[0], FRAME_STRIDE))
    if epochs[-1] != weights.shape[0] - 1:
        epochs.append(weights.shape[0] - 1)

    fig, ax = plt.subplots(figsize=(6.6, 4.8), layout="constrained")

    def update(e):
        ax.clear()
        tasks.draw_frame(ax, (weights[e], biases[e]), grid, xx.shape, X, y)
        train_acc, val_acc = history[e, 1], history[e, 2]
        ax.set_title(f"epoch {e}   train {train_acc:.1%}   validation {val_acc:.1%}",
                     fontsize=10, color=tasks.INK)
        return []

    anim = FuncAnimation(fig, update, frames=epochs, interval=66, blit=False)
    anim.save(OUT / "task4_learning_replay.gif", writer=PillowWriter(fps=15),
              dpi=100)
    plt.close(fig)
    return epochs


def key_frames(X, y, X_std, weights, biases, history, xx, yy, grid):
    """Three snapshots side by side — the version that goes into the report."""
    fig, axes = plt.subplots(1, len(KEY_EPOCHS), figsize=(11.4, 3.9),
                             layout="constrained", sharey=True)
    mismatch = {}
    for ax, e in zip(axes, KEY_EPOCHS):
        tasks.draw_frame(ax, (weights[e], biases[e]), grid, xx.shape, X, y)
        # Count the flowers that fall outside their own region, using the same two features.
        predicted = (X_std @ weights[e] + biases[e]).argmax(axis=1)
        mismatch[e] = int((predicted != y).sum())
        ax.set_title(f"epoch {e}\ntrain {history[e, 1]:.1%} · validation {history[e, 2]:.1%}\n"
                     f"{mismatch[e]} of 150 flowers outside their region",
                     fontsize=9, color=tasks.INK)
        ax.collections[0].set_rasterized(True)
    fig.suptitle("Replaying saved (W, b) states on the same petal grid",
                 fontsize=11, color=tasks.INK)
    fig.savefig(OUT / "task4_replay_keyframes.png", dpi=160)
    plt.close(fig)
    return mismatch


def accuracy_curves(history):
    fig, ax = plt.subplots(figsize=(6.4, 3.6), layout="constrained")
    epoch = history[:, 0]
    ax.plot(epoch, history[:, 1], color=tasks.CLASS_INK[1], lw=1.6, label="train (105 rows)")
    ax.plot(epoch, history[:, 2], color=tasks.CLASS_INK[2], lw=1.6, label="validation (45 rows)")
    for e in KEY_EPOCHS:
        ax.axvline(e, color=tasks.INK, lw=0.6, ls=":", alpha=0.5)
        ax.plot(e, history[e, 2], "o", color=tasks.CLASS_INK[2], ms=5)
        ax.annotate(f"{history[e, 2]:.1%}", (e, history[e, 2]), textcoords="offset points",
                    xytext=(6, -12), fontsize=8, color=tasks.INK)
    ax.set_xlabel("epoch", color=tasks.INK, fontsize=9)
    ax.set_ylabel("accuracy", color=tasks.INK, fontsize=9)
    ax.set_ylim(0.2, 1.02)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.tick_params(colors=tasks.INK, labelsize=8)
    ax.legend(fontsize=8, frameon=False, loc="lower right")
    ax.set_title("Accuracy across the 301 saved states", fontsize=10, color=tasks.INK)
    fig.savefig(OUT / "task4_accuracy_curves.png", dpi=160)
    plt.close(fig)


def main():
    OUT.mkdir(exist_ok=True)
    X, y, train, val, scaler, weights, biases, history = load_everything()
    tasks.use_scaler(scaler)  # the replay standardises probes the same way the model was fitted
    xx, yy, grid = probe_grid()

    mismatch = key_frames(X, y, scaler.transform(X), weights, biases, history, xx, yy, grid)
    accuracy_curves(history)
    epochs = replay_frames(X, y, weights, biases, history, xx, yy, grid)

    print("saved states:", weights.shape[0], "| i.e. epochs 0..%d" % (weights.shape[0] - 1))
    for e in KEY_EPOCHS:
        print(f"epoch {e:>3}: train {history[e, 1]:.4f}  val {history[e, 2]:.4f}  "
              f"flowers outside their region: {mismatch[e]}/150")
    print("frames written:", len(epochs))


if __name__ == "__main__":
    main()
