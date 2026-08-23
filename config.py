"""
EnCampo - Configuración global de la aplicación.
"""
import os

# ============================================
# TIPOS DE DISPOSITIVOS
# ============================================
DEVICE_TYPES = {
    'camera_trap': {
        'name': 'Cámara Trampa',
        'color_active': 'green',
        'color_inactive': 'gray',
        'operational_states': ['recording', 'standby', 'error', 'low_battery'],
        'icons': {
            'active': 'camera_trap_active.png',
            'inactive': 'camera_trap_inactive.png'
        }
    },
    'audiomod': {
        'name': 'Audiomod',
        'color_active': 'blue',
        'color_inactive': 'gray',
        'operational_states': ['recording', 'paused', 'full_storage'],
        'icons': {
            'active': 'audiomod_active.png',
            'inactive': 'audiomod_inactive.png'
        }
    },
    'exotic_trap': {
        'name': 'Trampa Exótica',
        'color_active': 'red',
        'color_inactive': 'gray',
        'operational_states': ['acclimatization', 'baited', 'armed', 'with_capture', 'empty'],
        'icons': {
            'active': 'exotic_trap_active.png',
            'inactive': 'exotic_trap_inactive.png',
            'baited': 'exotic_trap_active.png',
            'with_capture': 'exotic_trap_triggered.png',
            'armed': 'exotic_trap_active.png'
        }
    }
}

# ============================================
# ESTADOS DE DEPLOYMENT
# ============================================
DEPLOYMENT_STATUS = {
    'active': {'label': 'Activo', 'color': 'green', 'show_on_map': True},
    'inactive': {'label': 'Inactivo', 'color': 'gray', 'show_on_map': True},
    'completed': {'label': 'Completado', 'color': 'blue', 'show_on_map': False},
    'lost': {'label': 'Perdido', 'color': 'red', 'show_on_map': False}
}

# ============================================
# CONFIGURACIÓN DEL MAPA
# ============================================
MAP_CONFIG = {
    'center': [-41.13, -71.31],
    'zoom': 9,
    'basemap': 'Esri.WorldImagery',
    'height': '600px'
}

# ============================================
# CONFIGURACIÓN DEL ÁREA DE INTERÉS
# ============================================
AREA_CONFIG = {
    'name': 'Parque Nacional Nahuel Huapi',
    'geojson_path': 'assets/areas/nahuel_huapi.geojson',
    'style': {
        'color': '#FFD700',
        'weight': 3,
        'opacity': 0.8,
        'fill': True,
        'fill_color': '#FFD700',
        'fill_opacity': 0.05,
        'dash_array': '5, 5'
    }
}

# ============================================
# CONFIGURACIÓN DE ÍCONOS
# ============================================
ICONS_DIR = os.path.join(os.path.dirname(__file__), 'assets', 'icons')
ICON_SIZE = (40, 40)  # Tamaño de los íconos en el mapa