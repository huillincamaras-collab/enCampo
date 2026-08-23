"""
EnCampo - Datos simulados para desarrollo y pruebas.

Este módulo simula la estructura de la VIEW all_deployments de Supabase.
Incluye el campo group_code para filtrado por equipo de trabajo.

Cuando se conecte a Supabase, reemplazar la función load_data() por
una query real a la VIEW all_deployments.
"""

import pandas as pd
import random
from datetime import datetime, timedelta


def generate_mock_data():
    """
    Genera datos mock realistas del Parque Nacional Nahuel Huapi.
    
    Distribuye ~50 dispositivos (cámaras trampa, audiomods y trampas exóticas)
    en zonas reales del parque, con diferentes estados, usuarios y equipos.
    
    Returns:
        pd.DataFrame: DataFrame con la estructura de all_deployments
    """
    
    # ============================================
    # ZONAS DEL PARQUE (coordenadas aproximadas)
    # ============================================
    zones = [
        {'name': 'Puerto Blest', 'lat_range': (-41.10, -41.15), 'lon_range': (-71.85, -71.80)},
        {'name': 'Lago Mascardi', 'lat_range': (-41.25, -41.30), 'lon_range': (-71.55, -71.50)},
        {'name': 'Lago Gutiérrez', 'lat_range': (-41.18, -41.22), 'lon_range': (-71.38, -71.35)},
        {'name': 'Cerro Tronador', 'lat_range': (-41.15, -41.20), 'lon_range': (-71.80, -71.75)},
        {'name': 'Villa La Angostura', 'lat_range': (-40.75, -40.80), 'lon_range': (-71.65, -71.60)},
        {'name': 'Lago Nahuel Huapi', 'lat_range': (-41.05, -41.15), 'lon_range': (-71.40, -71.30)},
        {'name': 'Pampa del Hue', 'lat_range': (-40.90, -40.95), 'lon_range': (-71.20, -71.15)},
    ]
    
    # ============================================
    # USUARIOS (personas que activan los dispositivos)
    # ============================================
    users = ['jperez', 'mgarcia', 'lfernandez', 'amartinez', 'crodriguez']
    
    # ============================================
    # EQUIPOS DE TRABAJO (group_code)
    # Incluye None para simular investigadores que no configuraron el código
    # ============================================
    group_codes = [
        'proyecto_puma_2026',
        'equipo_lobo',
        'proyecto_huemul_nahuel',
        'monitoreo_aves_2025',
        'control_exoticos',
        None,  # Simula investigadores que no configuraron el group_code
    ]
    
    # Pesos: 85% con group_code, 15% sin group_code
    group_weights = [17, 17, 17, 17, 17, 15]
    
    deployments = []
    
    # ============================================
    # CÁMARAS TRAMPA (25 dispositivos)
    # ============================================
    for i in range(25):
        zone = random.choice(zones)
        lat = random.uniform(*zone['lat_range'])
        lon = random.uniform(*zone['lon_range'])
        
        # 80% activos, 20% inactivos
        status = random.choices(['active', 'inactive'], weights=[80, 20])[0]
        op_state = random.choice(['recording', 'standby', 'error', 'low_battery'])
        
        # 5% sin coordenadas (simulando GPS fallido)
        if random.random() < 0.05:
            lat, lon = None, None
        
        start_date = datetime.now() - timedelta(days=random.randint(10, 180))
        user = random.choice(users)
        
        deployments.append({
            'id': f'cam_{i+1:03d}',
            'device_id': f'CAM-{random.randint(100, 999)}',
            'device_type': 'camera_trap',
            'user_id': user,
            'group_code': random.choices(group_codes, weights=group_weights)[0],
            'latitude': lat,
            'longitude': lon,
            'start_datetime': start_date,
            'end_datetime': None if status in ['active', 'inactive'] else start_date + timedelta(days=30),
            'started_by': user,
            'ended_by': None if status in ['active', 'inactive'] else random.choice(users),
            'status': status,
            'operational_state': op_state,
            'notes': random.choice([
                '', 'Zona de paso frecuente', 'Cerca de arroyo', 
                'Área de alimentación', 'Sendero principal'
            ]),
            'source_table': 'camera_traps',
            'site_name': zone['name'],
            'location_name': f'Sitio {zone["name"]} {i+1}'
        })
    
    # ============================================
    # AUDIOMODS (15 dispositivos)
    # ============================================
    for i in range(15):
        zone = random.choice(zones)
        lat = random.uniform(*zone['lat_range'])
        lon = random.uniform(*zone['lon_range'])
        
        # 85% activos, 15% inactivos
        status = random.choices(['active', 'inactive'], weights=[85, 15])[0]
        op_state = random.choice(['recording', 'paused', 'full_storage'])
        
        if random.random() < 0.05:
            lat, lon = None, None
        
        start_date = datetime.now() - timedelta(days=random.randint(5, 90))
        user = random.choice(users)
        
        deployments.append({
            'id': f'aud_{i+1:03d}',
            'device_id': f'AUD-{random.randint(100, 999)}',
            'device_type': 'audiomod',
            'user_id': user,
            'group_code': random.choices(group_codes, weights=group_weights)[0],
            'latitude': lat,
            'longitude': lon,
            'start_datetime': start_date,
            'end_datetime': None if status in ['active', 'inactive'] else start_date + timedelta(days=20),
            'started_by': user,
            'ended_by': None if status in ['active', 'inactive'] else random.choice(users),
            'status': status,
            'operational_state': op_state,
            'notes': random.choice([
                '', 'Monitoreo de aves', 'Detección de anuros', 
                'Ruido ambiental', 'Bosque de coihue'
            ]),
            'source_table': 'audiomods',
            'site_name': zone['name'],
            'location_name': f'Sitio {zone["name"]} {i+1}'
        })
    
    # ============================================
    # TRAMPAS EXÓTICAS (10 dispositivos)
    # ============================================
    for i in range(10):
        zone = random.choice(zones)
        lat = random.uniform(*zone['lat_range'])
        lon = random.uniform(*zone['lon_range'])
        
        # 70% activos, 30% inactivos
        status = random.choices(['active', 'inactive'], weights=[70, 30])[0]
        op_state = random.choice([
            'acclimatization', 'baited', 'armed', 'with_capture', 'empty'
        ])
        
        if random.random() < 0.05:
            lat, lon = None, None
        
        start_date = datetime.now() - timedelta(days=random.randint(3, 60))
        user = random.choice(users)
        
        deployments.append({
            'id': f'ext_{i+1:03d}',
            'device_id': f'EXT-{random.randint(100, 999)}',
            'device_type': 'exotic_trap',
            'user_id': user,
            'group_code': random.choices(group_codes, weights=group_weights)[0],
            'latitude': lat,
            'longitude': lon,
            'start_datetime': start_date,
            'end_datetime': None if status in ['active', 'inactive'] else start_date + timedelta(days=15),
            'started_by': user,
            'ended_by': None if status in ['active', 'inactive'] else random.choice(users),
            'status': status,
            'operational_state': op_state,
            'notes': random.choice([
                '', 'Control de visón', 'Control de jabalí', 
                'Zona de alta densidad', 'Cerca de curso de agua'
            ]),
            'source_table': 'exotic_traps',
            'site_name': zone['name'],
            'location_name': f'Sitio {zone["name"]} {i+1}'
        })
    
    return pd.DataFrame(deployments)


# ============================================
# CACHE SIMPLE
# Evita regenerar datos en cada refresh de Streamlit
# ============================================
_mock_data_cache = None


def load_data():
    """
    Carga los datos de deployments.
    
    Por ahora devuelve datos mock. Cuando se conecte a Supabase,
    reemplazar esta función por una query real a la VIEW all_deployments.
    
    Returns:
        pd.DataFrame: DataFrame con todos los deployments
    """
    global _mock_data_cache
    if _mock_data_cache is None:
        _mock_data_cache = generate_mock_data()
    return _mock_data_cache


def get_device_details(deployment_id, source_table):
    """
    Simula obtener detalles específicos de un deployment.
    
    En producción, esto haría una query a la tabla específica en Supabase
    usando el deployment_id y la source_table.
    
    Args:
        deployment_id (str): ID del deployment
        source_table (str): Nombre de la tabla origen (camera_traps, audiomods, etc.)
    
    Returns:
        dict: Diccionario con los detalles específicos del dispositivo
    """
    # Datos mock de detalles específicos por tipo
    details = {
        'camera_traps': {
            'camera_height': f'{round(random.uniform(0.5, 2.0), 2)} m',
            'camera_angle': f'{round(random.uniform(-15, 15), 1)}°',
            'camera_distance': f'{round(random.uniform(3, 15), 1)} m',
            'battery_level': f'{random.randint(20, 100)}%',
            'sd_card_free_space': f'{random.randint(10, 95)}%',
            'trigger_interval': f'{random.choice([0, 1, 5, 10, 30])} seg',
            'sensitivity': random.choice(['low', 'medium', 'high'])
        },
        'audiomods': {
            'recording_duration': f'{random.choice([10, 30, 60])} min',
            'sample_rate': f'{random.choice([44100, 48000, 96000])} Hz',
            'storage_used': f'{random.randint(10, 95)}%',
            'microphone_type': random.choice(['omnidirectional', 'directional']),
            'gain_level': f'{random.randint(1, 10)} dB'
        },
        'exotic_traps': {
            'bait_type': random.choice(['carne', 'fruta', 'pescado', 'sintético']),
            'last_check_date': (datetime.now() - timedelta(days=random.randint(1, 10))).strftime('%Y-%m-%d'),
            'capture_count': random.randint(0, 5),
            'trap_model': random.choice(['Egg trap', 'Caja trampa', 'Trampa de pie']),
            'door_status': random.choice(['open', 'closed', 'triggered'])
        }
    }
    
    return details.get(source_table, {})


def get_available_group_codes():
    """
    Devuelve la lista de group_codes disponibles (excluyendo None).
    
    Útil para poblar el filtro de equipos de trabajo en el sidebar.
    
    Returns:
        list: Lista ordenada de group_codes únicos
    """
    df = load_data()
    return sorted(df['group_code'].dropna().unique().tolist())