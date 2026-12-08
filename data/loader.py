"""
EnCampo - Carga de deployments.

Fuente real: la vista `encampo.all_deployments` de Supabase (ClapTrap + Trampear),
leída por conexión directa a Postgres con el rol de solo lectura `encampo_reader`.
Las credenciales van en `.streamlit/secrets.toml` (no se sube a git):

    [db]
    host     = "aws-0-REGION.pooler.supabase.com"
    port     = 5432
    dbname   = "postgres"
    user     = "encampo_reader.<ref-del-proyecto>"
    password = "..."

Sin la sección [db] la app usa datos simulados (data/mock_data.py), adaptados
al mismo contrato de columnas, para poder desarrollar sin conexión.
"""
import pandas as pd
import streamlit as st

from config import TIMEZONE, DATA_CACHE_TTL
from data import mock_data

COLUMNS = [
    'uid', 'deployment_id', 'source', 'source_table', 'device_type', 'device_model',
    'device_id', 'site_name', 'location_name', 'latitude', 'longitude',
    'coordinate_uncertainty_m', 'deployment_start', 'deployment_end', 'setup_by',
    'ended_by', 'status', 'operational_state', 'group_name', 'project', 'notes',
    'door_state', 'door_reported_at', 'review_reference_at', 'last_change_at', 'details',
]
TIME_COLUMNS = ['deployment_start', 'deployment_end', 'door_reported_at',
                'review_reference_at', 'last_change_at']

QUERY = "select * from encampo.all_deployments"
# Huella de los datos: cambia si cambia cualquier campo que EnCampo muestra,
# aunque la fuente (ClapTrap) no guarde fecha de modificación.
FINGERPRINT_QUERY = (
    "select count(*) as n, "
    "md5(coalesce(string_agg(concat_ws('|', deployment_id, status, operational_state, "
    "door_state, latitude, longitude, group_name, deployment_end, last_change_at), ',' "
    "order by source, deployment_id), '')) as h "
    "from encampo.all_deployments"
)


def db_configured() -> bool:
    try:
        return 'db' in st.secrets and bool(st.secrets['db'].get('host'))
    except Exception:  # sin secrets.toml
        return False


@st.cache_resource
def _engine():
    from sqlalchemy import create_engine
    from sqlalchemy.engine import URL
    c = st.secrets['db']
    url = URL.create(
        'postgresql+psycopg2',
        username=c['user'], password=c['password'], host=c['host'],
        port=int(c.get('port', 5432)), database=c.get('dbname', 'postgres'),
    )
    return create_engine(
        url, pool_pre_ping=True, pool_size=1, max_overflow=1,
        connect_args={'client_encoding': 'utf8', 'sslmode': c.get('sslmode', 'require'), 'connect_timeout': 10},
    )


def _to_local(series: pd.Series) -> pd.Series:
    """Instantes (UTC o con zona) -> hora local sin zona, para mostrar y comparar."""
    s = pd.to_datetime(series, utc=True, errors='coerce')
    return s.dt.tz_convert(TIMEZONE).dt.tz_localize(None)


def _normalize(df: pd.DataFrame) -> pd.DataFrame:
    for col in COLUMNS:
        if col not in df.columns:
            df[col] = None
    for col in TIME_COLUMNS:
        df[col] = _to_local(df[col])
    df['uid'] = df['source'].astype(str) + ':' + df['deployment_id'].astype(str)
    df['details'] = df['details'].apply(lambda d: d if isinstance(d, dict) else {})
    for col in ('latitude', 'longitude', 'coordinate_uncertainty_m'):
        df[col] = pd.to_numeric(df[col], errors='coerce')
    # Sin fecha de inicio no se puede ubicar en el filtro de fechas
    df = df[df['deployment_start'].notna()]
    return df[COLUMNS].reset_index(drop=True)


def _mock_as_contract() -> pd.DataFrame:
    """Datos simulados con el contrato de la vista (nombres canónicos)."""
    m = mock_data.load_data().copy()
    out = pd.DataFrame({
        'deployment_id': m['id'], 'source': 'mock', 'source_table': m['source_table'],
        'device_type': m['device_type'], 'device_model': None, 'device_id': m['device_id'],
        'site_name': m['site_name'], 'location_name': m['location_name'],
        'latitude': m['latitude'], 'longitude': m['longitude'],
        'coordinate_uncertainty_m': None,
        'deployment_start': m['start_datetime'], 'deployment_end': m['end_datetime'],
        'setup_by': m['started_by'], 'ended_by': m['ended_by'], 'status': m['status'],
        'operational_state': m['operational_state'], 'group_name': m['group_code'],
        'project': None, 'notes': m['notes'], 'door_state': None,
        'door_reported_at': None, 'review_reference_at': None,
        'last_change_at': m['start_datetime'],
    })
    out['details'] = [mock_data.get_device_details(i, t)
                      for i, t in zip(m['id'], m['source_table'])]
    # el mock trae hora local sin zona: se marca como tal para pasar por _normalize
    for col in TIME_COLUMNS:
        out[col] = pd.to_datetime(out[col]).dt.tz_localize(TIMEZONE, nonexistent='shift_forward',
                                                             ambiguous='NaT')
    return out


@st.cache_data(ttl=DATA_CACHE_TTL, show_spinner="Cargando deployments…")
def load_data() -> pd.DataFrame:
    if not db_configured():
        return _normalize(_mock_as_contract())
    df = pd.read_sql(QUERY, _engine())
    return _normalize(df)


def data_fingerprint():
    """Consulta barata para saber si algo cambió (None si no hay base)."""
    if not db_configured():
        return None
    from sqlalchemy import text
    with _engine().connect() as conn:
        row = conn.execute(text(FINGERPRINT_QUERY)).one()
    return (int(row.n), str(row.h))


def source_label() -> str:
    return 'Supabase (vista encampo.all_deployments)' if db_configured() else 'datos simulados'


def get_available_groups(df: pd.DataFrame) -> list:
    return sorted(df['group_name'].dropna().unique().tolist())
