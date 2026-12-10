"""Complete the four original visualization tasks. Keep plotting separate from fitting.

Nothing here fits a model or builds a split: every model, scaler and array arrives
as an argument from main.py. The one piece of state is the scaler registered by the
Task 4 replay script, because that script replays probe grids against saved weights
and needs the same standardisation the model was trained with.
"""
import numpy as np
from matplotlib.colors import BoundaryNorm, ListedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

# The dataset is fixed by main.py (Iris; 0 = setosa, 1 = versicolor, 2 = virginica),
# so the species names and the palette can live here instead of being passed around.
CLASS_NAMES = ("setosa", "versicolor", "virginica")
CLASS_INK = ("#3B6FB6", "#C97B3D", "#2F8F7F")   # measured flowers
CLASS_FILL = ("#DCE8F5", "#F7E3D1", "#D9EDE7")  # predicted regions, pale
INK = "#2B2B2B"
# Neutral grey, not a species colour: the plane must not compete with the two classes
# it separates, and virginica's ink is already a green-teal.
PLANE = "#767676"

CLASS_CMAP = ListedColormap(CLASS_INK)
CLASS_NORM = BoundaryNorm([-0.5, 0.5, 1.5, 2.5], CLASS_CMAP.N)
PROB_LEVELS = np.linspace(0.0, 1.0, 11)

AX_LABEL_2D = (r"$x_3$ · petal length (cm)", r"$x_4$ · petal width (cm)")
AX_LABEL_3D = (r"$x_2$ · sepal width (cm)",
               r"$x_3$ · petal length (cm)",
               r"$x_4$ · petal width (cm)")

_SCALER = None


def use_scaler(scaler):
    """Register the scaler fitted on the training split (Task 4 replay only)."""
    global _SCALER
    _SCALER = scaler


def _standardise(probes):
    if _SCALER is None:
        raise RuntimeError("call tasks.use_scaler(scaler) before drawing replay frames")
    return _SCALER.transform(probes)


def _label_2d(ax, ylabel=True):
    ax.set_xlabel(AX_LABEL_2D[0], color=INK, fontsize=9)
    if ylabel:
        ax.set_ylabel(AX_LABEL_2D[1], color=INK, fontsize=9)
    ax.tick_params(colors=INK, labelsize=8)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)


def _label_3d(ax):
    from matplotlib.ticker import MaxNLocator
    for name, text in zip(("xlabel", "ylabel", "zlabel"), AX_LABEL_3D):
        getattr(ax, "set_" + name)(text, color=INK, fontsize=9)
    # Fewer ticks: three crowded columns of numbers read worse than four round ones.
    for axis in (ax.xaxis, ax.yaxis):
        axis.set_major_locator(MaxNLocator(4))
    ax.zaxis.set_major_locator(MaxNLocator(5))
    ax.tick_params(colors=INK, labelsize=7)


def _flower_handles():
    return [Line2D([], [], marker="o", linestyle="none", markersize=5,
                   markerfacecolor=c, markeredgecolor="white", markeredgewidth=0.5,
                   label=n) for c, n in zip(CLASS_INK, CLASS_NAMES)]


# Task #1, slides 43–46 — 2D decision regions
def plot_regions(ax, xx, yy, region, X, y):
    """Fill the predicted class regions, then overlay the measured flowers."""
    ax.contourf(xx, yy, region, levels=[-0.5, 0.5, 1.5, 2.5],
                colors=CLASS_FILL, alpha=0.9, antialiased=True, zorder=1)
    # A thin line at each colour change keeps the boundary readable on pale fills.
    ax.contour(xx, yy, region, levels=[0.5, 1.5], colors=INK,
               linewidths=0.8, alpha=0.5, zorder=2)

    ax.scatter(X[:, 0], X[:, 1], c=y, cmap=CLASS_CMAP, norm=CLASS_NORM,
               s=12, edgecolors="white", linewidths=0.35, zorder=3)

    _label_2d(ax)
    ax.set_title("Measured flowers over the predicted regions\n"
                 "(decision pattern uses 105 training rows)", fontsize=9, color=INK)
    ax.legend(handles=_flower_handles(), loc="upper left", fontsize=7,
              frameon=True, framealpha=0.9, borderpad=0.4)


# Task #1, slides 47–49 — probability maps for each classifier
def plot_probabilities(axes, xx, yy, probabilities, class_names):
    """One panel per species, all panels on the same 0–1 scale.

    probabilities has shape (rows, cols, n_classes); column k belongs to
    class_names[k], which main.py reads off the model's own class order.
    """
    for k, (ax, name) in enumerate(zip(axes, class_names)):
        im = ax.contourf(xx, yy, probabilities[..., k], levels=PROB_LEVELS,
                         cmap="viridis", vmin=0.0, vmax=1.0)
        ax.set_title(f"$P(\\mathrm{{{name}}})$", fontsize=10, color=INK)
        _label_2d(ax, ylabel=(k == 0))

        cbar = ax.figure.colorbar(im, ax=ax, ticks=[0.0, 0.5, 1.0])
        cbar.ax.tick_params(labelsize=7, colors=INK, length=2, pad=1)
        cbar.outline.set_visible(False)


# Task #2, slides 50–52 — binary decision plane
def plot_boundary_3d(ax, model, X, y):
    """Observed flowers plus the plane where P(virginica) = 0.5.

    The model is fitted in raw centimetres, so the plane follows directly from its
    coefficients: solve w2*x2 + w3*x3 + w4*x4 + b = 0 for x4.
    """
    w2, w3, w4 = model.coef_[0]
    b = model.intercept_[0]
    if abs(w4) < 1e-9:
        # The plane is then parallel to x4 and cannot be written as x4 = f(x2, x3).
        raise ValueError("coef_ for x4 is zero: the boundary plane is vertical in this view")

    pad2 = 0.10 * np.ptp(X[:, 0])
    pad3 = 0.10 * np.ptp(X[:, 1])
    x2 = np.linspace(X[:, 0].min() - pad2, X[:, 0].max() + pad2, 200)
    x3 = np.linspace(X[:, 1].min() - pad3, X[:, 1].max() + pad3, 200)
    x2g, x3g = np.meshgrid(x2, x3)
    x4g = -(w2 * x2g + w3 * x3g + b) / w4

    zmin, zmax = X[:, 2].min() - 0.1, X[:, 2].max() + 0.1
    # The plane is infinite; keep only the part that sits inside the plotted box so
    # it reads as a plane through the cloud rather than a wall across the figure.
    x4g = np.where((x4g < zmin) | (x4g > zmax), np.nan, x4g)

    ax.plot_surface(x2g, x3g, x4g, color=PLANE, alpha=0.22,
                    linewidth=0, antialiased=False, shade=False)

    # y holds species ids 1 and 2 (versicolor, virginica), so the palette is indexed
    # directly: a "-1" here would paint versicolor in setosa's blue.
    colours = [CLASS_INK[int(k)] for k in y]
    ax.scatter(X[:, 0], X[:, 1], X[:, 2], c=colours, s=16,
               edgecolors="white", linewidths=0.35, depthshade=False)

    ax.set_xlim(x2[0], x2[-1])
    ax.set_ylim(x3[0], x3[-1])
    ax.set_zlim(zmin, zmax)
    ax.set_box_aspect((1.15, 1.0, 0.85))
    _label_3d(ax)
    ax.set_title("$P(\\mathrm{virginica}) = 0.5$ boundary plane\n"
                 "(50 versicolor + 50 virginica, raw cm)", fontsize=9, color=INK, pad=10)
    ax.view_init(elev=18, azim=-55)
    ax.legend(handles=[
        Line2D([], [], marker="o", linestyle="none", markersize=5,
               markerfacecolor=CLASS_INK[1], markeredgecolor="white", label="versicolor"),
        Line2D([], [], marker="o", linestyle="none", markersize=5,
               markerfacecolor=CLASS_INK[2], markeredgecolor="white", label="virginica"),
        Patch(facecolor=PLANE, alpha=0.4, label="score = 0 plane"),
    ], loc="upper left", fontsize=7, frameon=True, framealpha=0.9, borderpad=0.4)


# Task #3, slide 53 — probabilities in 3D
def plot_probability_3d(ax, model, X, y):
    """Colour a 3D probe grid by P(virginica); flowers stay as open circles."""
    n2, n3, n4 = 15, 11, 11
    x2 = np.linspace(X[:, 0].min(), X[:, 0].max(), n2)
    x3 = np.linspace(X[:, 1].min(), X[:, 1].max(), n3)
    x4 = np.linspace(X[:, 2].min(), X[:, 2].max(), n4)
    g2, g3, g4 = np.meshgrid(x2, x3, x4, indexing="ij")
    probes = np.c_[g2.ravel(), g3.ravel(), g4.ravel()]

    p = model.predict_proba(probes)
    # classes_ is [1, 2] here, so virginica is column 1: read it by name, not by habit.
    q = p[:, int(np.where(model.classes_ == 2)[0][0])]

    sc = ax.scatter(probes[:, 0], probes[:, 1], probes[:, 2], c=q,
                    cmap="viridis", vmin=0.0, vmax=1.0, s=7, alpha=0.45,
                    linewidths=0, depthshade=False)

    # Observed flowers as hollow rings, drawn twice: a white under-ring keeps them
    # legible where the viridis probes are the same green as virginica's ink.
    for k in (1, 2):
        own = y == k
        ax.scatter(X[own, 0], X[own, 1], X[own, 2], facecolors="none",
                   edgecolors="white", s=34, linewidths=2.6, depthshade=False)
        ax.scatter(X[own, 0], X[own, 1], X[own, 2], facecolors="none",
                   edgecolors=CLASS_INK[k], s=34, linewidths=1.2, depthshade=False)

    _label_3d(ax)
    ax.set_box_aspect((1.15, 1.0, 0.85))
    ax.set_title(f"$P(\\mathrm{{virginica}})$ on a {n2} × {n3} × {n4} probe grid",
                 fontsize=9, color=INK, pad=10)
    ax.view_init(elev=20, azim=-60)

    cbar = ax.figure.colorbar(sc, ax=ax, shrink=0.62, pad=0.17, ticks=[0.0, 0.5, 1.0])
    cbar.set_label("P(virginica) at probe", fontsize=7, color=INK, labelpad=6)
    cbar.ax.tick_params(labelsize=7, colors=INK, length=2, pad=1)
    cbar.outline.set_visible(False)
    ax.legend(handles=[
        Line2D([], [], marker="o", linestyle="none", markersize=5,
               markerfacecolor="none", markeredgecolor=CLASS_INK[1],
               markeredgewidth=1.0, label="versicolor (observed)"),
        Line2D([], [], marker="o", linestyle="none", markersize=5,
               markerfacecolor="none", markeredgecolor=CLASS_INK[2],
               markeredgewidth=1.0, label="virginica (observed)"),
    ], loc="upper left", fontsize=7, frameon=True, framealpha=0.9, borderpad=0.4)


# Task #4, slides 54–57 — optional hook for a saved-state extension
def draw_frame(ax, state, grid, shape, X, y):
    """Draw one saved (W, b) state on the same petal grid, without retraining.

    grid holds probe coordinates in centimetres and is standardised here with the
    scaler registered by use_scaler(); state is a (W, b) pair from
    learning_states.npz. Returns the predicted region so the caller can title it.
    """
    W, b = state
    region = (_standardise(grid) @ W + b).argmax(axis=1).reshape(shape)
    xx = grid[:, 0].reshape(shape)
    yy = grid[:, 1].reshape(shape)

    ax.contourf(xx, yy, region, levels=[-0.5, 0.5, 1.5, 2.5],
                colors=CLASS_FILL, alpha=0.9, antialiased=True)
    ax.contour(xx, yy, region, levels=[0.5, 1.5], colors=INK,
               linewidths=0.8, alpha=0.5)
    ax.scatter(X[:, 0], X[:, 1], c=y, cmap=CLASS_CMAP, norm=CLASS_NORM,
               s=10, edgecolors="white", linewidths=0.3, zorder=3)
    ax.set_xlim(xx.min(), xx.max())
    ax.set_ylim(yy.min(), yy.max())
    _label_2d(ax)
    return region
