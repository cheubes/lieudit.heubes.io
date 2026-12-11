"""Geometry questions, answered by the spatial extension of DuckDB."""

import json
from collections.abc import Mapping, Sequence

import duckdb

# Distances are computed in meters, in the French projection (Lambert-93).
PROJECT = "ST_Transform({}, 'EPSG:4326', 'EPSG:2154', always_xy := true)"


class Spatial:
    def __init__(self) -> None:
        self._connection = duckdb.connect()
        self._connection.execute("INSTALL spatial")
        self._connection.execute("LOAD spatial")

    def points_inside(self, footprints: Mapping[str, object]) -> dict[str, tuple[float, float]]:
        """A point (longitude, latitude) that lies inside each GeoJSON footprint."""
        self._load_footprints("footprints", footprints)
        rows = self._connection.execute(
            "SELECT id, ST_X(point), ST_Y(point) FROM "
            "(SELECT id, ST_PointOnSurface(geometry) AS point FROM footprints)"
        ).fetchall()
        return {identifier: (longitude, latitude) for identifier, longitude, latitude in rows}

    def centroids(self, footprints: Mapping[str, object]) -> dict[str, tuple[float, float]]:
        """The centroid (longitude, latitude) of each GeoJSON footprint."""
        self._load_footprints("footprints", footprints)
        rows = self._connection.execute(
            "SELECT id, ST_X(point), ST_Y(point) FROM "
            "(SELECT id, ST_Centroid(geometry) AS point FROM footprints)"
        ).fetchall()
        return {identifier: (longitude, latitude) for identifier, longitude, latitude in rows}

    def containing(
        self, areas: Mapping[str, object], points: Mapping[str, tuple[float, float]]
    ) -> dict[str, str]:
        """The area that contains each point, for the points that are in one."""
        self._load_footprints("areas", areas)
        rows = self._connection.execute(
            "SELECT points.id, min(areas.id) FROM "
            "(SELECT unnest(?::VARCHAR[]) AS id, unnest(?::DOUBLE[]) AS longitude, "
            "unnest(?::DOUBLE[]) AS latitude) AS points "
            "JOIN areas ON ST_Contains(areas.geometry, ST_Point(longitude, latitude)) "
            "GROUP BY points.id",
            [
                list(points),
                [longitude for longitude, _ in points.values()],
                [latitude for _, latitude in points.values()],
            ],
        ).fetchall()
        return dict(rows)

    def distances(
        self,
        footprints: Mapping[str, object],
        pairs: Sequence[tuple[str, tuple[float, float]]],
    ) -> list[float]:
        """Meters between the footprint and the point of each pair, zero inside."""
        self._load_footprints("footprints", footprints)
        rows = self._connection.execute(
            f"SELECT ST_Distance({PROJECT.format('geometry')}, "
            f"{PROJECT.format('ST_Point(longitude, latitude)')}) FROM "
            "(SELECT unnest(range(len(?::VARCHAR[]))) AS position, "
            "unnest(?::VARCHAR[]) AS id, unnest(?::DOUBLE[]) AS longitude, "
            "unnest(?::DOUBLE[]) AS latitude) AS pairs JOIN footprints USING (id) "
            "ORDER BY position",
            [
                (identifiers := [identifier for identifier, _ in pairs]),
                identifiers,
                [longitude for _, (longitude, _) in pairs],
                [latitude for _, (_, latitude) in pairs],
            ],
        ).fetchall()
        return [distance for (distance,) in rows]

    def _load_footprints(self, table: str, footprints: Mapping[str, object]) -> None:
        self._connection.execute(
            f"CREATE OR REPLACE TABLE {table} AS SELECT id, "
            "ST_MakeValid(ST_GeomFromGeoJSON(geojson)) AS geometry FROM "
            "(SELECT unnest(?::VARCHAR[]) AS id, unnest(?::VARCHAR[]) AS geojson)",
            [list(footprints), [json.dumps(geometry) for geometry in footprints.values()]],
        )
