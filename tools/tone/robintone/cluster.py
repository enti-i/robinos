# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Deterministic k-means clustering in OKLab and seed selection."""
from __future__ import annotations

from dataclasses import dataclass

from .color import Vector, format_hex, oklab_to_lch, oklch_to_rgb, rgb_to_oklab
from .palette import CLUSTERS, ITERATIONS

# Minimum OKLCH chroma for a cluster to count as a color seed.
MIN_SEED_CHROMA = 0.03


@dataclass(frozen=True)
class Cluster:
    """One cluster center in OKLab with its member count."""

    center: Vector
    count: int

    @property
    def chroma(self) -> float:
        return oklab_to_lch(self.center)[1]


def _distance(first: Vector, second: Vector) -> float:
    return (first[0] - second[0]) ** 2 + (first[1] - second[1]) ** 2 + (first[2] - second[2]) ** 2


def _initial_centers(points: list[Vector], k: int) -> list[Vector]:
    """Pick deterministic, spread-out starting centers from sorted points."""
    ordered = sorted(points)
    if k >= len(ordered):
        return list(ordered)
    if k == 1:
        return [ordered[len(ordered) // 2]]
    return [ordered[index * (len(ordered) - 1) // (k - 1)] for index in range(k)]


def kmeans(pixels: list[tuple[int, int, int]], k: int = CLUSTERS, iterations: int = ITERATIONS) -> list[Cluster]:
    """Cluster 8-bit sRGB pixels in OKLab; returns clusters sorted by size."""
    if not pixels:
        raise ValueError("cannot cluster an empty image")
    # Sorting makes the result independent of the pixel order.
    points = sorted(rgb_to_oklab(tuple(c / 255 for c in pixel)) for pixel in pixels)
    k = max(1, min(k, len(set(points))))
    centers = _initial_centers(points, k)
    assignments = [0] * len(points)
    for _ in range(iterations):
        changed = False
        for index, point in enumerate(points):
            best = min(range(len(centers)), key=lambda c: (_distance(point, centers[c]), c))
            if best != assignments[index]:
                assignments[index] = best
                changed = True
        sums = [[0.0, 0.0, 0.0] for _ in centers]
        counts = [0] * len(centers)
        for point, cluster in zip(points, assignments):
            counts[cluster] += 1
            total = sums[cluster]
            for axis in range(3):
                total[axis] += point[axis]
        centers = [
            (
                sums[i][0] / counts[i],
                sums[i][1] / counts[i],
                sums[i][2] / counts[i],
            )
            if counts[i]
            else centers[i]
            for i in range(len(centers))
        ]
        if not changed:
            break
    counts = [0] * len(centers)
    for cluster in assignments:
        counts[cluster] += 1
    clusters = [Cluster(center, count) for center, count in zip(centers, counts) if count]
    clusters.sort(key=lambda cluster: (-cluster.count, cluster.center))
    return clusters


def seed_from_pixels(pixels: list[tuple[int, int, int]]) -> str:
    """Return the dominant chromatic cluster color, or dominant gray as fallback."""
    clusters = kmeans(pixels)
    chromatic = [cluster for cluster in clusters if cluster.chroma >= MIN_SEED_CHROMA]
    chosen = max(chromatic or clusters, key=lambda cluster: (cluster.count, -cluster.chroma))
    return format_hex(oklch_to_rgb(*oklab_to_lch(chosen.center)))


def auto_mode(pixels: list[tuple[int, int, int]]) -> str:
    """Pick dark mode for dark images and light mode for bright images."""
    if not pixels:
        raise ValueError("cannot inspect an empty image")
    total = sum(0.2126 * r + 0.7152 * g + 0.0722 * b for r, g, b in pixels)
    average = total / len(pixels) / 255
    return "dark" if average < 0.5 else "light"
