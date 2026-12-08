"""
EnCampo - Sistema de gestión de dispositivos de campo para áreas protegidas.
"""
import streamlit as st
import leafmap.foliumap as leafmap
import folium
import pandas as pd
import os
from datetime import datetime, timedelta
from html import escape
from branca.element import MacroElement, Template
from config import (DEVICE_TYPES, DEPLOYMENT_STATUS, DEFAULT_STATUSES, MAP_CONFIG, AREA_CONFIG,
                    ICONS_DIR, ICON_SIZE, TIMEZONE, AUTO_REFRESH_SECONDS, REVIEW_WARN_HOURS,
                    REVIEW_LATE_HOURS, OPERATIONAL_STATE_LABELS, DOOR_LABELS, DETAIL_LABELS,
                    DETAIL_HIDDEN)
from data.loader import (load_data, data_fingerprint, db_configured, source_label,
                         get_available_groups)
from utils.geo_utils import load_area_geojson, add_area_layer

@st.cache_data
def get_cached_geojson():
    """Carga el GeoJSON una sola vez y lo cachea."""
    return load_area_geojson(AREA_CONFIG)

# ============================================
# FUNCIONES AUXILIARES
# ============================================
UNKNOWN_DEVICE = {'name': 'Otro', 'color_active': 'green', 'color_inactive': 'gray',
                  'operational_states': [],
                  'icons': {'active': 'camera_trap_active.png', 'inactive': 'camera_trap_inactive.png'}}


def device_cfg(device_type):
    """Configuración del tipo; tolera tipos nuevos que aún no están en config."""
    return DEVICE_TYPES.get(device_type, {**UNKNOWN_DEVICE, 'name': str(device_type)})


def status_cfg(status):
    return DEPLOYMENT_STATUS.get(status, {'label': str(status), 'color': 'gray', 'show_on_map': False})


DOOR_COLOR = '#6a1b9a'  # violeta: puerta cerrada (igual que en la app Trampear)
DOOR_CSS = f"""
<style>
.door-ring {{ position: relative; width: 90px; height: 90px; pointer-events: none; }}
.door-ring span {{
  position: absolute; top: 50%; left: 50%; width: 30px; height: 30px; margin: -15px 0 0 -15px;
  border-radius: 50%; border: 4px solid {DOOR_COLOR}; background: {DOOR_COLOR}33;
  animation: door-pulse 1.6s ease-out infinite;
}}
.door-ring span:nth-child(2) {{ animation-delay: 0.8s; }}
@keyframes door-pulse {{
  0%   {{ transform: scale(0.6); opacity: 0.95; }}
  100% {{ transform: scale(3.0); opacity: 0; }}
}}
</style>
"""
AGO_JS = """
(function () {
  var WARN = __WARN__ * 3600000, LATE = __LATE__ * 3600000;
  function update(el) {
    var ms = Math.max(0, Date.now() - Number(el.getAttribute('data-ts')));
    var h = Math.floor(ms / 3600000), mi = Math.floor((ms % 3600000) / 60000);
    el.textContent = ms >= 48 * 3600000 ? 'hace ' + Math.floor(h / 24) + ' d'
                   : 'hace ' + h + ' h ' + String(mi).padStart(2, '0') + ' min';
    el.style.color = ms >= LATE ? '#c62828' : ms >= WARN ? '#ef6c00' : '#2e7d32';
  }
  function refresh() {
    document.querySelectorAll('.leaflet-popup .ago').forEach(update);
  }
  __MAP__.on('popupopen', refresh);
  setInterval(refresh, 15000);
})();
""".replace('__WARN__', str(REVIEW_WARN_HOURS)).replace('__LATE__', str(REVIEW_LATE_HOURS))
DOOR_RING_HTML = '<div class="door-ring"><span></span><span></span></div>'


def txt(value, default=''):
    """Texto seguro para HTML (los datos vienen de la base): sin None/NaN y escapado."""
    if value is None or (not isinstance(value, str) and pd.isna(value)):
        return escape(default)
    return escape(str(value))


def state_label(state):
    if state is None or pd.isna(state):
        return 'N/A'
    return OPERATIONAL_STATE_LABELS.get(state, state)


def review_clock(ref):
    """(texto, color) del reloj de revisión según la referencia, o None."""
    if ref is None or pd.isna(ref):
        return None
    now = pd.Timestamp.now(tz=TIMEZONE).tz_localize(None)
    hours = (now - ref).total_seconds() / 3600
    if hours < 0:
        hours = 0
    if hours >= 48:
        text = f"hace {int(hours // 24)} d"
    else:
        text = f"hace {int(hours)} h {int((hours % 1) * 60):02d} min"
    color = '#c62828' if hours >= REVIEW_LATE_HOURS else '#ef6c00' if hours >= REVIEW_WARN_HOURS else '#2e7d32'
    return text, color


def fmt_when(ts):
    """Hora exacta corta: 'hoy 14:32' o '15/11 14:32'."""
    if ts is None or pd.isna(ts):
        return '—'
    today = pd.Timestamp.now(tz=TIMEZONE).tz_localize(None).date()
    return ('hoy ' if ts.date() == today else ts.strftime('%d/%m ')) + ts.strftime('%H:%M')


def epoch_ms(ts):
    """Instante (hora local sin zona) -> milisegundos UTC, para calcular el 'hace' en el navegador."""
    return int(ts.tz_localize(TIMEZONE).timestamp() * 1000)


def fmt_dt(value, with_seconds=False):
    if value is None or pd.isna(value):
        return '—'
    return value.strftime('%Y-%m-%d %H:%M:%S' if with_seconds else '%Y-%m-%d %H:%M')


def get_icon_for_device(device_type, status, operational_state=None, scale=1.0):
    """
    Determina qué ícono usar basado en el tipo de dispositivo, estado y estado operativo.
    
    Args:
        device_type (str): Tipo de dispositivo (camera_trap, audiomod, exotic_trap)
        status (str): Estado del deployment (active, inactive)
        operational_state (str): Estado operativo específico (para trampas exóticas)
    
    Returns:
        folium.CustomIcon: Ícono personalizado de folium
    """
    config = device_cfg(device_type)
    icons = config['icons']
    # Activo: ícono normal; cualquier otro estado (finalizado, etc.): ícono apagado
    fallback = icons['active'] if status == 'active' else icons.get(status, icons['inactive'])
    
    # Para trampas exóticas, usar estados específicos si están disponibles
    if device_type == 'exotic_trap' and operational_state:
        icon_filename = icons.get(operational_state, fallback)
    else:
        # Para otros dispositivos, usar active/inactive
        icon_filename = fallback
    
    icon_path = os.path.join(ICONS_DIR, icon_filename)
    
    size = (int(ICON_SIZE[0] * scale), int(ICON_SIZE[1] * scale))
    return folium.CustomIcon(
        icon_path,
        icon_size=size,
        icon_anchor=(size[0] // 2, size[1] // 2)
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
try:
    df = load_data()
except Exception as exc:  # base caída, clave mal, red
    st.error("No se pudo leer la base de datos. Reintentando automáticamente.")
    st.caption(f"Detalle técnico: {type(exc).__name__}")
    if AUTO_REFRESH_SECONDS:
        @st.fragment(run_every=AUTO_REFRESH_SECONDS)
        def _retry():
            st.rerun()
        _retry()
    st.stop()

if df.empty:
    st.info("Todavía no hay deployments registrados.")
    st.stop()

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
    status_options = list(DEPLOYMENT_STATUS.keys())
    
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
            st.session_state['selected_statuses'] = DEFAULT_STATUSES
        
        selected_statuses = st.multiselect(
            "Estado",
            options=status_options,
            default=st.session_state['selected_statuses'],
            format_func=lambda x: status_cfg(x)['label'],
            label_visibility="collapsed"
        )
        st.session_state['selected_statuses'] = selected_statuses
    
    # ============================================
    # FILTRO POR EQUIPO DE TRABAJO
    # ============================================
    available_groups = get_available_groups(df)
    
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
            help="Muestra deployments sin grupo de trabajo (group_name)"
        )
    
    # ============================================
    # FILTRO POR FECHA (SLIDER)
    # ============================================
    with st.expander("📅 Rango de fechas", expanded=False):
        today = pd.Timestamp.now(tz=TIMEZONE).tz_localize(None).date()
        min_date = df['deployment_start'].min().date()
        max_date = max(today, df['deployment_start'].max().date(),
                       df['deployment_end'].max().date() if df['deployment_end'].notna().any() else today)
        if min_date == max_date:  # el slider no admite rango vacío
            max_date = max_date + timedelta(days=1)
        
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
    df['setup_by'] = df['setup_by'].fillna('(sin dato)')
    users = sorted(df['setup_by'].unique())
    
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
        (df['setup_by'].isin(selected_users))
    ]
    
    # Filtro de grupo de trabajo
    if selected_groups or include_no_group:
        group_mask = pd.Series(False, index=filtered_df.index)
        if selected_groups:
            group_mask = group_mask | filtered_df['group_name'].isin(selected_groups)
        if include_no_group:
            group_mask = group_mask | filtered_df['group_name'].isna()
        filtered_df = filtered_df[group_mask]
    else:
        filtered_df = filtered_df.iloc[0:0]
    
    # Filtro de fecha: deployments que estuvieron en el campo en algún momento
    # del rango (empezaron antes de que termine y no habían terminado antes de que empiece).
    # Sin fecha de fin = sigue en el campo hasta hoy.
    range_start = pd.Timestamp(date_range[0])
    range_end = pd.Timestamp(date_range[-1]) + pd.Timedelta(days=1)  # fin del último día
    effective_end = filtered_df['deployment_end'].fillna(pd.Timestamp.now(tz=TIMEZONE).tz_localize(None))
    filtered_df = filtered_df[
        (filtered_df['deployment_start'] < range_end) & (effective_end >= range_start)
    ]
    
    # Métricas
    st.metric("Total dispositivos", len(filtered_df))
    
    # Mostrar métricas por tipo de dispositivo presente en los datos filtrados
    present_types = filtered_df['device_type'].unique()
    if len(present_types) > 0:
        cols = st.columns(len(present_types))
        for i, device_type in enumerate(present_types):
            count = len(filtered_df[filtered_df['device_type'] == device_type])
            cols[i].metric(device_cfg(device_type)['name'], count)
    
    # Leyenda
    st.markdown("---")
    st.markdown("**Leyenda**")
    for device_type, config in DEVICE_TYPES.items():
        st.markdown(f"🟢 {config['name']} (activo)")
        st.markdown(f"⚫ {config['name']} (inactivo / finalizado)")
    st.caption("🚪 Puerta cerrada: ícono de captura, más grande y con anillo violeta que pulsa.")
    st.markdown("---")
    st.caption(f"Fuente: {source_label()}")
    if st.button("🔄 Actualizar ahora", use_container_width=True):
        load_data.clear()
        st.rerun()

# ============================================
# AVISO: trampas con puerta cerrada (posible captura)
# ============================================
closed_df = filtered_df[(filtered_df['door_state'] == 'closed') & (filtered_df['status'] == 'active')]
if len(closed_df):
    def _closed_item(r):
        ago = review_clock(r['door_reported_at'])
        return f"**{r['device_id']}**" + (f" ({ago[0]})" if ago else '')
    st.error(f"🚪 **Puerta cerrada: posible captura** — " + " · ".join(_closed_item(r) for _, r in closed_df.iterrows()))

# ============================================
# ÁREA PRINCIPAL - Mapa
# ============================================
# Filtrar solo los que tienen coordenadas y deben aparecer en el mapa
map_df = filtered_df[
    (filtered_df['latitude'].notna()) &
    (filtered_df['longitude'].notna())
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
    
    m.get_root().header.add_child(folium.Element(DOOR_CSS))
    # El script va como hijo del mapa para ejecutarse DESPUÉS de que el mapa exista.
    ago_script = MacroElement()
    ago_script._template = Template("{% macro script(this, kwargs) %}" + AGO_JS.replace('__MAP__', m.get_name())
                                    + "{% endmacro %}")
    m.add_child(ago_script)
    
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
        
        for _, row in type_df.iterrows():
            scfg = status_cfg(row['status'])
            color = config['color_active'] if row['status'] == 'active' else config['color_inactive']
            door_closed = row['door_state'] == 'closed'
            
            alert = door_closed and row['status'] == 'active'
            icon = get_icon_for_device(device_type, row['status'], row['operational_state'],
                                       scale=1.5 if alert else 1.0)
            
            # Filas opcionales del popup (todo el texto de la base va escapado)
            extra = ''
            if row['device_model'] is not None and not pd.isna(row['device_model']):
                extra += f'<p style="margin: 5px 0; font-size: 12px;"><strong>Modelo:</strong> {txt(row["device_model"])}</p>'
            if row['project'] is not None and not pd.isna(row['project']):
                extra += f'<p style="margin: 5px 0; font-size: 12px;"><strong>Proyecto:</strong> {txt(row["project"])}</p>'
            if row['door_state'] is not None and not pd.isna(row['door_state']):
                door_txt = DOOR_LABELS.get(row['door_state'], row['door_state'])
                door_style = 'color:#6a1b9a;font-weight:bold;' if door_closed else ''
                extra += (f'<p style="margin: 5px 0; font-size: 12px;"><strong>Puerta:</strong> '
                          f'<span style="{door_style}">{"🚪 " if door_closed else ""}{txt(door_txt)}</span>'
                          f' <span style="color:#7f8c8d;">({fmt_dt(row["door_reported_at"])})</span></p>')
            clock = review_clock(row['review_reference_at']) if row['status'] == 'active' else None
            if clock:
                # El «hace X» lo recalcula el navegador al abrir la ficha (clase "ago"):
                # así no queda congelado en el valor de cuando se dibujó el mapa.
                extra += (f'<p style="margin: 5px 0; font-size: 12px;"><strong>Última revisión/armado:</strong> '
                          f'{fmt_when(row["review_reference_at"])} · '
                          f'<span class="ago" data-ts="{epoch_ms(row["review_reference_at"])}" '
                          f'style="color:{clock[1]};font-weight:bold;">{clock[0]}</span></p>')
            if row['notes'] is not None and not pd.isna(row['notes']) and row['notes'] != '':
                extra += f'<p style="margin: 5px 0; font-size: 12px;"><strong>Notas:</strong> {txt(row["notes"])}</p>'
            
            popup_html = f"""
            <div style="font-family: Arial; min-width: 280px;">
                <h4 style="margin: 0 0 10px 0; color: #2c3e50;">{txt(row['device_id'])}</h4>
                <p style="margin: 5px 0; font-size: 12px; color: #7f8c8d;">
                    <strong>Tipo:</strong> {txt(config['name'])}
                </p>
                <p style="margin: 5px 0; font-size: 12px;">
                    <strong>Grupo:</strong> <code>{txt(row['group_name'], '(sin grupo)')}</code>
                </p>
                <p style="margin: 5px 0; font-size: 12px;">
                    <strong>Estado:</strong>
                    <span style="color: {color}; font-weight: bold;">{txt(scfg['label'])}</span>
                </p>
                <p style="margin: 5px 0; font-size: 12px;">
                    <strong>Estado operativo:</strong> {txt(state_label(row['operational_state']))}
                </p>
                <p style="margin: 5px 0; font-size: 12px;">
                    <strong>Inicio:</strong> {fmt_dt(row['deployment_start'])}
                </p>
                <p style="margin: 5px 0; font-size: 12px;">
                    <strong>Colocada por:</strong> {txt(row['setup_by'])}
                </p>
                <p style="margin: 5px 0; font-size: 12px;">
                    <strong>Sitio:</strong> {txt(row['site_name'])}
                </p>
                {extra}
            </div>
            """
            
            tooltip = f"{row['device_id']} ({scfg['label']})"
            if door_closed:
                tooltip += " · 🚪 puerta cerrada"
            if alert:  # anillo que pulsa debajo del ícono (no intercepta clics)
                folium.Marker(
                    location=[row['latitude'], row['longitude']],
                    icon=folium.DivIcon(html=DOOR_RING_HTML, icon_size=(90, 90), icon_anchor=(45, 45)),
                    interactive=False,
                ).add_to(feature_group)
            folium.Marker(
                location=[row['latitude'], row['longitude']],
                popup=folium.Popup(popup_html, max_width=320),
                tooltip=tooltip,
                icon=icon,
                z_index_offset=1000 if alert else 0,  # por encima de los vecinos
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
        'device_id', 'device_type', 'device_model', 'group_name', 'status',
        'operational_state', 'door_state', 'deployment_start', 'setup_by', 'site_name'
    ]].copy()
    
    display_df['device_type'] = display_df['device_type'].map(lambda x: device_cfg(x)['name'])
    display_df['status'] = display_df['status'].map(lambda x: status_cfg(x)['label'])
    display_df['operational_state'] = display_df['operational_state'].map(state_label)
    display_df['door_state'] = display_df['door_state'].map(
        lambda x: '' if x is None or pd.isna(x) else DOOR_LABELS.get(x, x))
    display_df['group_name'] = display_df['group_name'].fillna('(sin grupo)')
    display_df['device_model'] = display_df['device_model'].fillna('')
    
    display_df.columns = [
        'ID Dispositivo', 'Tipo', 'Modelo', 'Grupo', 'Estado', 'Estado Operativo',
        'Puerta', 'Fecha Inicio', 'Colocada por', 'Sitio'
    ]
    
    st.dataframe(display_df, width="stretch", hide_index=True)
    
    st.markdown("### 🔍 Ver detalles completos")
    
    detail_df_all = filtered_df.reset_index(drop=True)
    device_labels = [
        f"{r['device_id']} - {device_cfg(r['device_type'])['name']} - "
        f"{r['group_name'] if pd.notna(r['group_name']) else '(sin grupo)'}"
        for _, r in detail_df_all.iterrows()
    ]
    
    selected_idx = st.selectbox(
        "Seleccionar dispositivo",
        options=range(len(detail_df_all)),
        format_func=lambda i: device_labels[i]
    )
    
    if selected_idx is not None:
        device_row = detail_df_all.iloc[selected_idx]
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("#### Información General")
            st.markdown(f"**ID:** {device_row['device_id']}")
            st.markdown(f"**Tipo:** {device_cfg(device_row['device_type'])['name']}")
            if pd.notna(device_row['device_model']):
                st.markdown(f"**Modelo:** {device_row['device_model']}")
            st.markdown(f"**Grupo:** `{device_row['group_name'] if pd.notna(device_row['group_name']) else '(sin grupo)'}`")
            if pd.notna(device_row['project']):
                st.markdown(f"**Proyecto:** {device_row['project']}")
            st.markdown(f"**Estado:** {status_cfg(device_row['status'])['label']}")
            st.markdown(f"**Estado operativo:** {state_label(device_row['operational_state'])}")
            if pd.notna(device_row['door_state']):
                st.markdown(f"**Puerta:** {DOOR_LABELS.get(device_row['door_state'], device_row['door_state'])}"
                            f" (reportó {fmt_dt(device_row['door_reported_at'])})")
            st.markdown(f"**Sitio:** {device_row['site_name'] if pd.notna(device_row['site_name']) else '—'}")
            st.markdown(f"**Ubicación:** {device_row['location_name'] if pd.notna(device_row['location_name']) else '—'}")
            
            if pd.notna(device_row['latitude']) and pd.notna(device_row['longitude']):
                precision = (f" (±{device_row['coordinate_uncertainty_m']:.0f} m)"
                             if pd.notna(device_row['coordinate_uncertainty_m']) else '')
                st.markdown(f"**Coordenadas:** {device_row['latitude']:.6f}, {device_row['longitude']:.6f}{precision}")
            else:
                st.warning("⚠️ Sin coordenadas registradas")
        
        with col2:
            st.markdown("#### Fechas y Usuarios")
            st.markdown(f"**Inicio:** {fmt_dt(device_row['deployment_start'], True)}")
            st.markdown(f"**Colocada por:** {device_row['setup_by']}")
            
            if pd.notna(device_row['deployment_end']):
                st.markdown(f"**Fin:** {fmt_dt(device_row['deployment_end'], True)}")
                st.markdown(f"**Finalizado por:** {device_row['ended_by'] if pd.notna(device_row['ended_by']) else '—'}")
            else:
                st.markdown("**Fin:** En curso")
            
            if pd.notna(device_row['notes']) and device_row['notes']:
                st.markdown(f"**Notas:** {device_row['notes']}")
            st.markdown(f"**Último cambio:** {fmt_dt(device_row['last_change_at'], True)}")
        
        st.markdown("#### Detalles Específicos")
        details = {DETAIL_LABELS.get(k, k): str(v)
                   for k, v in (device_row['details'] or {}).items() if k not in DETAIL_HIDDEN}
        
        if details:
            detail_df = pd.DataFrame([details]).T
            detail_df.columns = ['Valor']
            st.dataframe(detail_df, width="stretch")
        else:
            st.caption("Sin detalles específicos.")

# ============================================
# ACTUALIZACIÓN AUTOMÁTICA
# Cada AUTO_REFRESH_SECONDS compara una huella barata (cantidad + último cambio).
# Solo si cambió, se invalida el caché y se vuelve a dibujar todo.
# ============================================
if AUTO_REFRESH_SECONDS and db_configured():
    @st.fragment(run_every=AUTO_REFRESH_SECONDS)
    def _watch_changes():
        try:
            fp = data_fingerprint()
        except Exception as exc:  # un fallo de red no debe romper la pantalla, pero se avisa
            st.caption(f"⚠️ No se pudo revisar cambios ({type(exc).__name__}); reintenta en "
                       f"{AUTO_REFRESH_SECONDS} s. Usá «Actualizar ahora» en la barra lateral.")
            return
        if 'data_fp' not in st.session_state:
            st.session_state['data_fp'] = fp
        elif st.session_state['data_fp'] != fp:
            st.session_state['data_fp'] = fp
            load_data.clear()
            st.rerun()
        st.caption(f"🔄 Revisado {datetime.now().strftime('%H:%M:%S')} · se actualiza solo si hay cambios")
    
    _watch_changes()