"""Save geometry counts and an inspectable front/back rendering of the fixture."""

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from environment import OUTPUT, write_json
from scene_io import read_meshes, read_shell, tissue_paths


def draw_tissue(ax, index, vertices, triangles):
    color = plt.get_cmap("tab20")(index)
    ax.tripcolor(
        vertices[:, 1],
        vertices[:, 2],
        triangles,
        facecolors=[index] * len(triangles),
        cmap="tab20",
        vmin=0,
        vmax=19,
        alpha=0.55,
    )
    ax.plot(vertices[:, 1], vertices[:, 2], ".", color=color, ms=0.5)


def draw(ax, shell, tissues, back):
    xyz, faces = shell
    ax.triplot(xyz[:, 1], xyz[:, 2], faces, lw=0.15, color="#b8b9ba", zorder=0)
    for index, (vertices, triangles) in enumerate(tissues):
        draw_tissue(ax, index, vertices, triangles)
    ax.set(xlabel="Y (model units)", ylabel="Z (model units)", title=back, aspect="equal")
    ax.grid(alpha=0.15)


def main():
    folder = sorted((OUTPUT / "captures").glob("fixture-*/audit-*"))[-1]
    tissues = [read_meshes(path)[0] for path in tissue_paths(folder)]
    record = dict(
        folder=str(folder), tissues=[dict(vertices=len(v), faces=len(f)) for v, f in tissues]
    )
    write_json(OUTPUT / "geometry-counts.json", record)
    fig, ax = plt.subplots(figsize=(9, 12))
    draw(ax, read_shell(folder), tissues, "Synthetic muscles: front/back overlay, 58-SCP guide")
    fig.tight_layout()
    fig.savefig(OUTPUT / "synthetic-fixture.png", dpi=150)
    print(json.dumps(record))


if __name__ == "__main__":
    main()
