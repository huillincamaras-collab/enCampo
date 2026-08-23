"""
EnCampo - Sistema de gestión de dispositivos de campo para áreas protegidas.
"""
import streamlit as st
import leafmap.foliumap as leafmap
import folium
import pandas as pd
import os
from datetime import datetime, timedelta
from config import DEVICE_TYPES, DEPLOYMENT_STATUS, MAP_CONFIG, AREA_CONFIG, ICONS_DIR, ICON_SIZE
from data.mock_data import load_data, get_device_details, get_available_group_codes
from utils.geo_utils import load_area_geojson, add_area_layer

@st.cache_data
def get_cached_geojson():
    """Carga el GeoJSON una sola vez y lo cachea."""
    return load_area_geojson(AREA_CONFIG)

# ============================================
# FUNCIONES AUXILIARES
# ============================================
def get_icon_for_device(device_type, status, operational_state=None):
    """
    Determina qué ícono usar basado en el tipo de dispositivo, estado y estado operativo.
    
    Args:
        device_type (str): Tipo de dispositivo (camera_trap, audiomod, exotic_trap)
        status (str): Estado del deployment (active, inactive)
        operational_state (str): Estado operativo específico (para trampas exóticas)
    
    Returns:
        folium.CustomIcon: Ícono personalizado de folium
    """
    config = DEVICE_TYPES[device_type]
    icons = config['icons']
    
    # Para trampas exóticas, usar estados específicos si están disponibles
    if device_type == 'exotic_trap' and operational_state:
        if operational_state in icons:
            icon_filename = icons[operational_state]
        else:
            icon_filename = icons[status]
    else:
        # Para otros dispositivos, usar active/inactive
        icon_filename = icons[status]
    
    icon_path = os.path.join(ICONS_DIR, icon_filename)
    
    return folium.CustomIcon(
        icon_path,
        icon_size=ICON_SIZE,
        icon_anchor=(ICON_SIZE[0]//2, ICON_SIZE[1]//2)
    )

# ============================================
# CONFIGURACIÓN DE LA PÁGINA
# ============================================
st.set_page_config(
    page_title="EnCampo - Gestión de Deployments",
    page_icon="🌲",
    layout="wide"
)

# CSS personalizado para sidebar más compacto
st.markdown("""
<style>
section[data-testid="stSidebar"] { width: 280px !important; }
.streamlit-expanderHeader { font-size: 0.9rem !important; padding: 0.3rem 0.5rem !important; }
.stButton > button { font-size: 0.8rem !important; padding: 0.2rem 0.5rem !important; }
</style>
""", unsafe_allow_html=True)

# ============================================
# CARGAR DATOS
# ============================================
df = load_data()

# ============================================
# TÍTULO COMPACTO (Arriba del mapa)
# ============================================
st.markdown(
    """
    <div style="display: flex; align-items: center; gap: 10px; margin-bottom: 10px;">
        <h2 style="margin: 0; font-size: 1.3rem;">🌲 EnCampo</h2>
        <span style="color: #666; font-size: 0.9rem;">Parque Nacional Nahuel Huapi</span>
    </div>
    """,
    unsafe_allow_html=True
)

# ============================================
# SIDEBAR - Filtros y controles
# ============================================
with st.sidebar:
    st.header("🎛️ Filtros")
    
    # ============================================
    # FILTRO POR ESTADO
    # ============================================
    status_options = ['active', 'inactive']
    
    with st.expander("🔘 Estado", expanded=False):
        col1, col2 = st.columns(2)
        with col1:
            if st.button("Todos", use_container_width=True, key="btn_all_status"):
                st.session_state['selected_statuses'] = status_options
                st.rerun()
        with col2:
            if st.button("Ninguno", use_container_width=True, key="btn_clear_status"):
                st.session_state['selected_statuses'] = []
                st.rerun()
        
        if 'selected_statuses' not in st.session_state:
            st.session_state['selected_statuses'] = status_options
        
        selected_statuses = st.multiselect(
            "Estado",
            options=status_options,
            default=st.session_state['selected_statuses'],
            format_func=lambda x: DEPLOYMENT_STATUS[x]['label'],
            label_visibility="collapsed"
        )
        st.session_state['selected_statuses'] = selected_statuses
    
    # ============================================
    # FILTRO POR EQUIPO DE TRABAJO
    # ============================================
    available_groups = get_available_group_codes()
    
    with st.expander("👥 Equipo de trabajo", expanded=False):
        col1, col2 = st.columns(2)
        with col1:
            if st.button("Todos", use_container_width=True, key="btn_all_groups"):
                st.session_state['selected_groups'] = available_groups
                st.rerun()
        with col2:
            if st.button("Ninguno", use_container_width=True, key="btn_clear_groups"):
                st.session_state['selected_groups'] = []
                st.rerun()
        
        if 'selected_groups' not in st.session_state:
            st.session_state['selected_groups'] = available_groups
        
        selected_groups = st.multiselect(
            "Equipo de trabajo",
            options=available_groups,
            default=st.session_state['selected_groups'],
            label_visibility="collapsed"
        )
        st.session_state['selected_groups'] = selected_groups
        
        include_no_group = st.checkbox(
            "Incluir sin equipo",
            value=True,
            help="Muestra deployments sin group_code configurado"
        )
    
    # ============================================
    # FILTRO POR FECHA (SLIDER)
    # ============================================
    with st.expander("📅 Rango de fechas", expanded=False):
        min_date = df['start_datetime'].min().date()
        max_date = df['start_datetime'].max().date()
        
        date_range = st.slider(
            "Rango de fechas",
            min_value=min_date,
            max_value=max_date,
            value=(min_date, max_date),
            format="YYYY-MM-DD",
            label_visibility="collapsed",
            key="date_range_slider"
        )
    
    # ============================================
    # FILTRO POR USUARIO
    # ============================================
    users = sorted(df['user_id'].unique())
    
    with st.expander("👤 Usuario", expanded=False):
        col1, col2 = st.columns(2)
        with col1:
            if st.button("Todos", use_container_width=True, key="btn_all_users"):
                st.session_state['selected_users'] = users
                st.rerun()
        with col2:
            if st.button("Ninguno", use_container_width=True, key="btn_clear_users"):
                st.session_state['selected_users'] = []
                st.rerun()
        
        if 'selected_users' not in st.session_state:
            st.session_state['selected_users'] = users
        
        selected_users = st.multiselect(
            "Usuario",
            options=users,
            default=st.session_state['selected_users'],
            label_visibility="collapsed"
        )
        st.session_state['selected_users'] = selected_users
    
    # ============================================
    # RESUMEN
    # ============================================
    st.markdown("---")
    
    # Aplicar filtros (sin filtro de tipo de dispositivo)
    filtered_df = df[
        (df['status'].isin(selected_statuses)) &
        (df['user_id'].isin(selected_users))
    ]
    
    # Filtro de group_code
    if selected_groups or include_no_group:
        group_mask = pd.Series(False, index=filtered_df.index)
        if selected_groups:
            group_mask = group_mask | filtered_df['group_code'].isin(selected_groups)
        if include_no_group:
            group_mask = group_mask | filtered_df['group_code'].isna()
        filtered_df = filtered_df[group_mask]
    else:
        filtered_df = filtered_df.iloc[0:0]
    
    # Filtro de fecha
    filtered_df = filtered_df[
        (filtered_df['start_datetime'].dt.date >= date_range[0]) &
        (filtered_df['start_datetime'].dt.date <= date_range[1])
    ]
    
    # Métricas
    st.metric("Total dispositivos", len(filtered_df))
    
    # Mostrar métricas por tipo de dispositivo presente en los datos filtrados
    present_types = filtered_df['device_type'].unique()
    if len(present_types) > 0:
        cols = st.columns(len(present_types))
        for i, device_type in enumerate(present_types):
            count = len(filtered_df[filtered_df['device_type'] == device_type])
            cols[i].metric(DEVICE_TYPES[device_type]['name'], count)
    
    # Leyenda
    st.markdown("---")
    st.markdown("**Leyenda**")
    for device_type, config in DEVICE_TYPES.items():
        st.markdown(f"🟢 {config['name']} (activo)")
        st.markdown(f"⚫ {config['name']} (inactivo)")

# ============================================
# ÁREA PRINCIPAL - Mapa
# ============================================
# Filtrar solo los que tienen coordenadas y deben aparecer en el mapa
map_df = filtered_df[
    (filtered_df['latitude'].notna()) &
    (filtered_df['longitude'].notna()) &
    (filtered_df['status'].isin(['active', 'inactive']))
].copy()

if len(map_df) == 0:
    st.warning("No hay dispositivos para mostrar en el mapa con los filtros actuales.")
else:
    # Crear mapa con leafmap (backend folium)
    m = leafmap.Map(
        center=MAP_CONFIG['center'],
        zoom=MAP_CONFIG['zoom'],
        tiles='Esri.WorldImagery'
    )
    
    # ============================================
    # CAPA DEL ÁREA DE INTERÉS (parque)
    # ============================================
    area_geojson = get_cached_geojson()
    add_area_layer(m, AREA_CONFIG, area_geojson)
    
    # Agregar marcadores por tipo de dispositivo (usamos todos los definidos en config)
    for device_type, config in DEVICE_TYPES.items():
        type_df = map_df[map_df['device_type'] == device_type]
        
        # Crear un FeatureGroup (capa) por tipo de dispositivo
        feature_group = folium.FeatureGroup(name=config['name'])
        
        if len(type_df) > 0:
            for idx, row in type_df.iterrows():
                # Determinar color según estado (para el tooltip)
                color = config['color_active'] if row['status'] == 'active' else config['color_inactive']
                group_display = row['group_code'] if row['group_code'] else '(sin equipo)'
                
                # Obtener el ícono personalizado
                icon = get_icon_for_device(
                    device_type, 
                    row['status'], 
                    row['operational_state']
                )
                
                # Crear popup con información HTML
                popup_html = f"""
                <div style="font-family: Arial; min-width: 280px;">
                    <h4 style="margin: 0 0 10px 0; color: #2c3e50;">{row['device_id']}</h4>
                    <p style="margin: 5px 0; font-size: 12px; color: #7f8c8d;">
                        <strong>Tipo:</strong> {config['name']}
                    </p>
                    <p style="margin: 5px 0; font-size: 12px;">
                        <strong>Equipo:</strong> <code>{group_display}</code>
                    </p>
                    <p style="margin: 5px 0; font-size: 12px;">
                        <strong>Estado:</strong> 
                        <span style="color: {color}; font-weight: bold;">
                            {DEPLOYMENT_STATUS[row['status']]['label']}
                        </span>
                    </p>
                    <p style="margin: 5px 0; font-size: 12px;">
                        <strong>Estado operativo:</strong> {row['operational_state'] or 'N/A'}
                    </p>
                    <p style="margin: 5px 0; font-size: 12px;">
                        <strong>Inicio:</strong> {row['start_datetime'].strftime('%Y-%m-%d %H:%M')}
                    </p>
                    <p style="margin: 5px 0; font-size: 12px;">
                        <strong>Usuario:</strong> {row['started_by']}
                    </p>
                    <p style="margin: 5px 0; font-size: 12px;">
                        <strong>Sitio:</strong> {row['site_name']}
                    </p>
                    {f'<p style="margin: 5px 0; font-size: 12px;"><strong>Notas:</strong> {row["notes"]}</p>' if row['notes'] else ''}
                </div>
                """
                
                # Agregar marcador a la capa con ícono personalizado
                folium.Marker(
                    location=[row['latitude'], row['longitude']],
                    popup=folium.Popup(popup_html, max_width=300),
                    tooltip=f"{row['device_id']} ({DEPLOYMENT_STATUS[row['status']]['label']})",
                    icon=icon
                ).add_to(feature_group)
        
        # Agregar la capa al mapa (incluso si está vacía, para que aparezca en el control de capas)
        feature_group.add_to(m)
    
    # Agregar control de capas
    folium.LayerControl(collapsed=True).add_to(m)
    
    # Renderizar mapa
    m.to_streamlit(height=600)

# ============================================
# ÁREA PRINCIPAL - Tabla de datos
# ============================================
st.markdown("---")
st.subheader("📋 Detalle de Deployments")

if len(filtered_df) == 0:
    st.info("No hay dispositivos que coincidan con los filtros seleccionados.")
else:
    display_df = filtered_df[[
        'device_id', 'device_type', 'group_code', 'status',
        'operational_state', 'start_datetime', 'started_by', 'site_name'
    ]].copy()
    
    display_df['device_type'] = display_df['device_type'].map(lambda x: DEVICE_TYPES[x]['name'])
    display_df['status'] = display_df['status'].map(lambda x: DEPLOYMENT_STATUS[x]['label'])
    display_df['group_code'] = display_df['group_code'].fillna('(sin equipo)')
    
    display_df.columns = [
        'ID Dispositivo', 'Tipo', 'Equipo', 'Estado', 'Estado Operativo',
        'Fecha Inicio', 'Usuario', 'Sitio'
    ]
    
    st.dataframe(display_df, width="stretch", hide_index=True)
    
    st.markdown("### 🔍 Ver detalles completos")
    
    device_options = filtered_df['id'].values
    device_labels = [
        f"{filtered_df[filtered_df['id'] == x]['device_id'].values[0]} - "
        f"{DEVICE_TYPES[filtered_df[filtered_df['id'] == x]['device_type'].values[0]]['name']} - "
        f"{filtered_df[filtered_df['id'] == x]['group_code'].fillna('(sin equipo)').values[0]}"
        for x in device_options
    ]
    
    selected_idx = st.selectbox(
        "Seleccionar dispositivo",
        options=range(len(device_options)),
        format_func=lambda i: device_labels[i]
    )
    
    if selected_idx is not None:
        selected_device = device_options[selected_idx]
        device_row = filtered_df[filtered_df['id'] == selected_device].iloc[0]
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("#### Información General")
            st.markdown(f"**ID:** {device_row['device_id']}")
            st.markdown(f"**Tipo:** {DEVICE_TYPES[device_row['device_type']]['name']}")
            st.markdown(f"**Equipo:** `{device_row['group_code'] or '(sin equipo)'}`")
            st.markdown(f"**Estado:** {DEPLOYMENT_STATUS[device_row['status']]['label']}")
            st.markdown(f"**Estado operativo:** {device_row['operational_state'] or 'N/A'}")
            st.markdown(f"**Sitio:** {device_row['site_name']}")
            st.markdown(f"**Ubicación:** {device_row['location_name']}")
            
            if device_row['latitude'] and device_row['longitude']:
                st.markdown(f"**Coordenadas:** {device_row['latitude']:.6f}, {device_row['longitude']:.6f}")
            else:
                st.warning("⚠️ Sin coordenadas registradas")
        
        with col2:
            st.markdown("#### Fechas y Usuarios")
            st.markdown(f"**Inicio:** {device_row['start_datetime'].strftime('%Y-%m-%d %H:%M:%S')}")
            st.markdown(f"**Activado por:** {device_row['started_by']}")
            
            if device_row['end_datetime']:
                st.markdown(f"**Fin:** {device_row['end_datetime'].strftime('%Y-%m-%d %H:%M:%S')}")
                st.markdown(f"**Finalizado por:** {device_row['ended_by']}")
            else:
                st.markdown("**Fin:** En curso")
            
            if device_row['notes']:
                st.markdown(f"**Notas:** {device_row['notes']}")
        
        st.markdown("#### Detalles Específicos")
        details = get_device_details(device_row['id'], device_row['source_table'])
        
        if details:
            detail_df = pd.DataFrame([details]).T
            detail_df.columns = ['Valor']
            st.dataframe(detail_df, width="stretch")