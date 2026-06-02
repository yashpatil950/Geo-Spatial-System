from typing import Iterable

import h3


class H3Service:
    """Wrapper around Uber H3 v4 with helpers for hex aggregation + boundaries."""

    def __init__(self, default_resolution: int = 7) -> None:
        self.default_resolution = default_resolution

    def index(self, lat: float, lon: float, resolution: int | None = None) -> str:
        return h3.latlng_to_cell(lat, lon, resolution or self.default_resolution)

    def index_multi(self, lat: float, lon: float) -> dict[str, str]:
        return {
            "h3_r7": h3.latlng_to_cell(lat, lon, 7),
            "h3_r8": h3.latlng_to_cell(lat, lon, 8),
            "h3_r9": h3.latlng_to_cell(lat, lon, 9),
        }

    def centroid(self, h3_index: str) -> tuple[float, float]:
        lat, lon = h3.cell_to_latlng(h3_index)
        return lat, lon

    def boundary_geojson(self, h3_index: str) -> list[list[float]]:
        # h3.cell_to_boundary returns (lat, lon) tuples — flip to GeoJSON [lon,lat].
        return [[lon, lat] for (lat, lon) in h3.cell_to_boundary(h3_index)]

    def hexagons_for_bbox(
        self, min_lat: float, min_lon: float, max_lat: float, max_lon: float, resolution: int
    ) -> set[str]:
        polygon = h3.LatLngPoly(
            [
                (min_lat, min_lon),
                (min_lat, max_lon),
                (max_lat, max_lon),
                (max_lat, min_lon),
            ]
        )
        return set(h3.polygon_to_cells(polygon, resolution))

    def aggregate_to_hex(
        self, points: Iterable[tuple[float, float]], resolution: int | None = None
    ) -> dict[str, int]:
        res = resolution or self.default_resolution
        out: dict[str, int] = {}
        for lat, lon in points:
            cell = h3.latlng_to_cell(lat, lon, res)
            out[cell] = out.get(cell, 0) + 1
        return out
