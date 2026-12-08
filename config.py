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
    'error': {'label': 'Con error', 'color': 'orange', 'show_on_map': False},
    'lost': {'label': 'Perdido', 'color': 'red', 'show_on_map': False}
}
# 'inactive' está reservado: equipo en el campo pero apagado/inactivado
# (p. ej. trampa vacía con puerta cerrada). Ninguna fuente lo emite todavía.
# Estados que se muestran en los filtros por defecto:
DEFAULT_STATUSES = [k for k, v in DEPLOYMENT_STATUS.items() if v['show_on_map']]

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

# ============================================
# DATOS (Supabase, vista encampo.all_deployments)
# ============================================
TIMEZONE = 'America/Argentina/Buenos_Aires'  # para mostrar fechas
DATA_CACHE_TTL = 20        # segundos que se reutiliza una consulta
AUTO_REFRESH_SECONDS = 20  # cada cuánto se busca si hubo cambios (0 = apagado)

# Reloj de revisión de trampas de captura viva (igual que la app Trampear)
REVIEW_WARN_HOURS = 12
REVIEW_LATE_HOURS = 24

# ============================================
# ETIQUETAS EN CASTELLANO
# ============================================
OPERATIONAL_STATE_LABELS = {
    'recording': 'Grabando', 'standby': 'En espera', 'error': 'Error',
    'low_battery': 'Batería baja', 'paused': 'Pausado', 'full_storage': 'Memoria llena',
    'acclimatization': 'Aclimatación', 'baited': 'Cebada', 'armed': 'Armada',
    'with_capture': 'Posible captura', 'empty': 'Disparada sin captura',
}

DOOR_LABELS = {'open': 'Abierta', 'closed': 'CERRADA'}

# Claves del jsonb `details` -> etiqueta
DETAIL_LABELS = {
    'camera_height_m': 'Altura de la cámara (m)',
    'camera_angle_deg': 'Ángulo (°)',
    'detection_distance_m': 'Distancia de detección (m)',
    'trap_type': 'Tipo de trampa', 'doors': 'Puertas', 'sensor_id': 'Sensor',
    'bait': 'Cebo', 'target_species': 'Especie objetivo',
    'target_species_scientific': 'Nombre científico',
    'last_operator_event': 'Último evento del operador',
    'captured_animals': 'Animales capturados',
    'captured_target_animals': 'Capturados de la especie objetivo',
    'end_reason': 'Motivo de cierre', 'end_notes': 'Notas de cierre',
}
DETAIL_HIDDEN = {'trap_type_id'}
