"""Bake rotating softbox shadows into the shared statues after a shape change.

Run from the repository root with Blender's bundled Python and NumPy:
blender -b --factory-startup --python-exit-code 1 --python _tools/bake_body_light.py
Append e.g. -- mesh-female.js mesh-gym-girl.js to bake only those statues.
Copy the changed modules to app/src/body/ after checking the results.
"""

import base64
import json
import sys
from pathlib import Path

from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

BODY = Path(__file__).resolve().parents[1] / "_shared" / "body"


def shadows(points, normals, faces):
    tree = BVHTree.FromPolygons(points.tolist(), faces.tolist(), all_triangles=True)
    # A spiral of directions covers the softbox at all eight yaw angles.
    count = 384
    i = np.arange(count)
    phi = np.pi * (3 - np.sqrt(5)) * i
    y = 1 - 1.4 * (i + .5) / count
    r = np.sqrt(1 - y*y)
    directions = np.stack([r * np.cos(phi), y, r * np.sin(phi)], axis=1)
    rays = [Vector(d) for d in directions]
    # Inverse yaw of the viewer's key direction. Use a broad falloff around it.
    a = np.arange(8) * np.pi / 4
    x, y, z = -.621, .557, .551
    keys = np.stack([x*np.cos(a) - z*np.sin(a), np.full(8, y),
                     x*np.sin(a) + z*np.cos(a)], axis=1)
    area = np.exp(6.4 * (directions @ keys.T - 1))

    # Work in millimetres. Offset rays and discount very close hits so that
    # quantized facets don't cast sharp shadows onto their own neighbours.
    weights = (normals @ directions.T).clip(min=0)
    blocked = np.zeros_like(weights, dtype=np.float32)
    for i, point in enumerate(points):
        origin = Vector(point + .55 * normals[i])
        for j in np.flatnonzero(weights[i]):
            distance = tree.ray_cast(origin, rays[j], 1400)[3]
            if distance is not None:
                blocked[i, j] = distance
    blocked = 1 - np.exp(-1.3 * blocked)
    shade = ((weights * blocked) @ area) / (weights @ area + .025 * area.sum(0))

    # Blend slightly with adjacent vertices to reduce noise along the penumbra.
    rows = faces.ravel()
    neighbours = np.roll(faces, 1, axis=1).ravel()
    total = np.zeros_like(shade)
    np.add.at(total, rows, shade[neighbours])
    degree = np.bincount(rows, minlength=len(points))
    return .76 * shade + .24 * total / np.maximum(1, degree[:, None])


def encode(shade):
    # Cluster similar eight-angle profiles. One byte per vertex indexes a
    # 1 KiB palette. Each palette byte contains two opposite 4-bit samples.
    order = np.argsort(shade.sum(axis=1))
    centres = shade[order[np.linspace(0, len(order) - 1, 256, dtype=int)]]
    for _ in range(10):
        # Squared distance, omitting the term common to all centres.
        distance = (centres**2).sum(axis=1) - 2 * (shade @ centres.T)
        indices = distance.argmin(axis=1)
        sizes = np.bincount(indices, minlength=256)
        total = np.zeros_like(centres)
        np.add.at(total, indices, shade)
        np.divide(total, sizes[:, None], out=centres, where=sizes[:, None] > 0)
    palette = np.rint(centres.clip(0, 1) * 15).astype(np.uint8)
    packed = palette[:, :4] + 16 * palette[:, 4:]
    return base64.b64encode(packed.tobytes() + indices.astype(np.uint8).tobytes()).decode()


def bake(path):
    print("Baking", path.name, flush=True)
    source = path.read_text()
    mesh = json.loads(source.split("export default", 1)[1].strip().rstrip(";"))

    def triples(key, dtype):
        return np.frombuffer(base64.b64decode(mesh[key]), dtype=dtype).reshape(-1, 3)

    shade = shadows(triples("p", "<i2") / 10, triples("n", "i1") / 127, triples("f", "<u2"))
    encoded = encode(shade)
    if "keyOcclusion" in mesh:
        source = source.replace(mesh["keyOcclusion"], encoded, 1)
    else:
        end = source.rindex("}")
        source = source[:end].rstrip() + ',\n"keyOcclusion":"' + encoded + '"\n' + source[end:]
    path.write_text(source)


if __name__ == "__main__":
    models = {path.name for path in BODY.glob("mesh*.js")}
    selected = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sorted(models)
    if not selected or not set(selected) <= models:
        raise ValueError(f"Choose one or more of {sorted(models)}")
    for name in selected:
        bake(BODY / name)
