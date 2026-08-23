"""
Utilidades geoespaciales para EnCampo.
"""

import json
import os
import folium


def _simplify_coordinates(coords, precision=6):
    """Reduce la precisión decimal de las coordenadas."""
    if isinstance(coords[0], (int, float)):
        return [round(c, precision) for c in coords]
    return [_simplify_coordinates(c, precision) for c in coords]


def _simplify_geojson(geojson_data, precision=6):
    """Simplifica todas las coordenadas del GeoJSON."""
    if geojson_data.get('type') == 'FeatureCollection':
        for feature in geojson_data.get('features', []):
            geom = feature.get('geometry', {})
            if 'coordinates' in geom:
                geom['coordinates'] = _simplify_coordinates(
                    geom['coordinates'], precision
                )
    return geojson_data


# Polígono aproximado del Parque Nacional Nahuel Huapi (fallback)
NAHUEL_HUAPI_APPROX = {
    "type": "FeatureCollection",
    "features": [
        {
            "type": "Feature",
            "properties": {"name": "Parque Nacional Nahuel Huapi"},
            "geometry": {
                "type": "Polygon",
                "coordinates": [[
                    [-71.95, -40.75], [-71.90, -40.85], [-71.85, -40.95], [-71.80, -41.05],
                    [-71.85, -41.15], [-71.90, -41.25], [-71.85, -41.32], [-71.70, -41.35],
                    [-71.55, -41.30], [-71.40, -41.25], [-71.25, -41.20], [-71.10, -41.15],
                    [-71.05, -41.05], [-71.10, -40.95], [-71.15, -40.85], [-71.25, -40.78],
                    [-71.40, -40.75], [-71.55, -40.72], [-71.70, -40.73], [-71.85, -40.74],
                    [-71.95, -40.75]
                ]]
            }
        }
    ]
}


def load_area_geojson(area_config):
    """Carga el GeoJSON del área de interés y lo simplifica."""
    geojson_path = area_config.get('geojson_path')
    
    if geojson_path and os.path.exists(geojson_path):
        with open(geojson_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        # Simplificar para reducir tamaño y mejorar rendimiento
        return _simplify_geojson(data, precision=6)
    
    return NAHUEL_HUAPI_APPROX


def add_area_layer(m, area_config, geojson_data):
    """Agrega la capa del área de interés al mapa."""
    if geojson_data is None:
        return
    
    style = area_config.get('style', {})
    
    area_layer = folium.GeoJson(
        geojson_data,
        name=area_config.get('name', 'Área de interés'),
        style_function=lambda feature: {
            'color': style.get('color', '#FFD700'),
            'weight': style.get('weight', 3),
            'opacity': style.get('opacity', 0.8),
            'fill': style.get('fill', True),
            'fillColor': style.get('fill_color', '#FFD700'),
            'fillOpacity': style.get('fill_opacity', 0.05),
            'dashArray': style.get('dash_array', '')
        }
    )
    
    area_layer.add_to(m)
    return area_layer