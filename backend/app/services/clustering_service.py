from dataclasses import dataclass
from typing import Optional

import numpy as np


@dataclass
class ClusterOut:
    label: int
    size: int
    lat: float
    lon: float
    severity_avg: float
    radius_km: float


class ClusteringService:
    """DBSCAN + HDBSCAN density-based crash clustering on great-circle distance.

    DBSCAN — fixed `eps` (km) for repeatable hotspot grids.
    HDBSCAN — variable density, surfaces hierarchical/intersection-level clusters.
    """

    EARTH_RADIUS_KM = 6371.0088

    @staticmethod
    def _to_radians(coords: np.ndarray) -> np.ndarray:
        return np.radians(coords)

    def dbscan(
        self,
        points: list[tuple[float, float, int]],
        eps_km: float = 0.4,
        min_samples: int = 5,
    ) -> list[ClusterOut]:
        from sklearn.cluster import DBSCAN

        if not points:
            return []
        coords = np.array([(lat, lon) for (lat, lon, _s) in points])
        sev = np.array([s for (_, _, s) in points], dtype=float)

        rad = self._to_radians(coords)
        eps_rad = eps_km / self.EARTH_RADIUS_KM
        labels = DBSCAN(eps=eps_rad, min_samples=min_samples, metric="haversine").fit_predict(rad)
        return self._summarize(coords, sev, labels)

    def hdbscan(
        self, points: list[tuple[float, float, int]], min_cluster_size: int = 8
    ) -> list[ClusterOut]:
        try:
            import hdbscan
        except ImportError:
            return self.dbscan(points)

        if not points:
            return []
        coords = np.array([(lat, lon) for (lat, lon, _s) in points])
        sev = np.array([s for (_, _, s) in points], dtype=float)
        rad = self._to_radians(coords)

        clusterer = hdbscan.HDBSCAN(
            min_cluster_size=min_cluster_size, metric="haversine", core_dist_n_jobs=1
        )
        labels = clusterer.fit_predict(rad)
        return self._summarize(coords, sev, labels)

    def _summarize(
        self, coords: np.ndarray, severity: np.ndarray, labels: np.ndarray
    ) -> list[ClusterOut]:
        out: list[ClusterOut] = []
        for label in sorted({int(l) for l in labels if l != -1}):
            mask = labels == label
            pts = coords[mask]
            sev = severity[mask]
            lat = float(pts[:, 0].mean())
            lon = float(pts[:, 1].mean())

            # rough cluster radius: max haversine distance from centroid
            lat_r = np.radians(pts[:, 0])
            lon_r = np.radians(pts[:, 1])
            clat = np.radians(lat)
            clon = np.radians(lon)
            dlat = lat_r - clat
            dlon = lon_r - clon
            a = np.sin(dlat / 2) ** 2 + np.cos(clat) * np.cos(lat_r) * np.sin(dlon / 2) ** 2
            d_km = 2 * self.EARTH_RADIUS_KM * np.arcsin(np.sqrt(a))
            radius_km = float(d_km.max()) if len(d_km) else 0.0

            out.append(
                ClusterOut(
                    label=int(label),
                    size=int(mask.sum()),
                    lat=lat,
                    lon=lon,
                    severity_avg=float(sev.mean()),
                    radius_km=radius_km,
                )
            )
        out.sort(key=lambda c: c.size, reverse=True)
        return out
