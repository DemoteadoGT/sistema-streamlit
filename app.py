# ==============================================================================
# PROYECTO: SISTEMA INTEGRAL DE GESTIÓN, CRÉDITOS Y PRÉSTAMOS - YERAR C.A.
# DESCRIPCIÓN: Control de inventario, clientes, ventas a crédito, préstamos de
#              dinero con intereses, vendedores, saltos de cuota, alertas y LOGIN.
# ==============================================================================

import sqlite3
from datetime import datetime, timedelta
import pandas as pd
import streamlit as st

# ------------------------------------------------------------------------------
# CONFIGURACIÓN GENERAL Y ESTILOS
# ------------------------------------------------------------------------------
EMPRESA = "Yerar C.A."

st.set_page_config(
    page_title=f"Sistema Comercial - {EMPRESA}",
    page_icon="🏢",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Estilos CSS Avanzados con Botones de Pestaña GIGANTES
st.markdown(
    """
    <style>
    /* Estilo del contenedor principal */
    .block-container {
        padding-top: 1.2rem;
        padding-bottom: 3rem;
    }
    
    /* Cabecera Hero */
    .hero-header {
        background: linear-gradient(135deg, #1E3A8A 0%, #3B82F6 100%);
        padding: 1.5rem;
        border-radius: 12px;
        color: white;
        margin-bottom: 1.2rem;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
        text-align: center;
    }
    .hero-header h1 {
        color: white !important;
        margin: 0;
        font-weight: 800;
        font-size: 2.2rem !important;
    }
    .hero-header p {
        margin-top: 4px;
        opacity: 0.9;
        font-size: 1.1rem;
    }

    /* ESTILO PARA LOS BOTONES DEL MENÚ PRINCIPAL (PESTAÑAS GIGANTES) */
    div[data-testid="stColumn"] div.stButton > button {
        width: 100% !important;
        height: 4.2rem !important;       /* Altura más grande */
        font-size: 18px !important;       /* Texto más grande */
        font-weight: 700 !important;
        border-radius: 12px !important;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1) !important;
        transition: all 0.2s ease-in-out !important;
    }
    
    /* Efecto al pasar el ratón sobre el botón */
    div[data-testid="stColumn"] div.stButton > button:hover {
        transform: translateY(-3px) !important;
        box-shadow: 0 8px 15px -3px rgba(0, 0, 0, 0.2) !important;
    }

    /* Tarjetas de Métricas */
    [data-testid="stMetricValue"] {
        font-size: 2rem !important;
        font-weight: 800 !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ------------------------------------------------------------------------------
# BASE DE DATOS
# ------------------------------------------------------------------------------
def obtener_conexion():
    """Establece conexión con la base de datos SQLite."""
    conn = sqlite3.connect("yerar_ca.db", check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


CONN = obtener_conexion()
CURSOR = CONN.cursor()


def inicializar_base_datos():
    """Crea la estructura de tablas e incluye campos para cuotas diferidas y usuarios."""
    # Tabla de Usuarios para el Login
    CURSOR.execute(
        """
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """
    )

    CURSOR.execute(
        """
        CREATE TABLE IF NOT EXISTS vendedores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cedula TEXT UNIQUE NOT NULL,
            nombre TEXT NOT NULL,
            telefono TEXT
        )
    """
    )

    CURSOR.execute(
        """
        CREATE TABLE IF NOT EXISTS clientes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cedula TEXT UNIQUE NOT NULL,
            nombre TEXT NOT NULL,
            telefono TEXT,
            direccion TEXT
        )
    """
    )

    CURSOR.execute(
        """
        CREATE TABLE IF NOT EXISTS productos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            codigo TEXT UNIQUE NOT NULL,
            nombre TEXT NOT NULL,
            precio REAL NOT NULL,
            stock INTEGER NOT NULL
        )
    """
    )

    CURSOR.execute(
        """
        CREATE TABLE IF NOT EXISTS creditos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cliente_id INTEGER,
            producto_id INTEGER,
            vendedor_id INTEGER,
            monto_total REAL,
            inicial REAL,
            num_cuotas INTEGER,
            monto_cuota REAL,
            frecuencia_dias INTEGER,
            fecha_inicio TEXT,
            cuotas_diferidas INTEGER DEFAULT 0,
            estado TEXT DEFAULT 'ACTIVO',
            FOREIGN KEY(cliente_id) REFERENCES clientes(id),
            FOREIGN KEY(producto_id) REFERENCES productos(id),
            FOREIGN KEY(vendedor_id) REFERENCES vendedores(id)
        )
    """
    )

    CURSOR.execute(
        """
        CREATE TABLE IF NOT EXISTS prestamos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cliente_id INTEGER,
            vendedor_id INTEGER,
            monto_prestado REAL,
            tasa_interes REAL,
            monto_total_pagar REAL,
            num_cuotas INTEGER,
            monto_cuota REAL,
            frecuencia_dias INTEGER,
            fecha_inicio TEXT,
            cuotas_diferidas INTEGER DEFAULT 0,
            estado TEXT DEFAULT 'ACTIVO',
            FOREIGN KEY(cliente_id) REFERENCES clientes(id),
            FOREIGN KEY(vendedor_id) REFERENCES vendedores(id)
        )
    """
    )

    CURSOR.execute(
        """
        CREATE TABLE IF NOT EXISTS pagos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            credito_id INTEGER,
            monto REAL,
            fecha TEXT,
            FOREIGN KEY(credito_id) REFERENCES creditos(id)
        )
    """
    )

    CURSOR.execute(
        """
        CREATE TABLE IF NOT EXISTS pagos_prestamos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            prestamo_id INTEGER,
            monto REAL,
            fecha TEXT,
            FOREIGN KEY(prestamo_id) REFERENCES prestamos(id)
        )
    """
    )

    try:
        CURSOR.execute("ALTER TABLE creditos ADD COLUMN cuotas_diferidas INTEGER DEFAULT 0")
    except sqlite3.OperationalError:
        pass

    try:
        CURSOR.execute("ALTER TABLE prestamos ADD COLUMN cuotas_diferidas INTEGER DEFAULT 0")
    except sqlite3.OperationalError:
        pass

    # Crear un usuario administrador por defecto si la tabla está vacía
    CURSOR.execute("SELECT COUNT(*) FROM usuarios")
    if CURSOR.fetchone()[0] == 0:
        CURSOR.execute(
            "INSERT INTO usuarios (usuario, password) VALUES (?, ?)",
            ("admin", "admin123")
        )

    CONN.commit()


inicializar_base_datos()


# ------------------------------------------------------------------------------
# MÓDULO DE AUTENTICACIÓN / LOGIN
# ------------------------------------------------------------------------------
def pantalla_login():
    """Renderiza la interfaz de Inicio de Sesión."""
    st.markdown("<br><br>", unsafe_allow_html=True)
    _, col_center, _ = st.columns([1, 1.2, 1])

    with col_center:
        with st.container(border=True):
            st.markdown(
                f"""
                <div style="text-align: center; margin-bottom: 20px;">
                    <h2 style="color: #1E3A8A; font-weight: 800;">🏢 {EMPRESA}</h2>
                    <p style="color: #64748B;">Iniciar Sesión en el Sistema Comercial</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

            usuario_input = st.text_input("👤 Usuario", key="login_user")
            password_input = st.text_input("🔑 Contraseña", type="password", key="login_pass")

            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("🚀 Ingresar", type="primary", use_container_width=True):
                if usuario_input and password_input:
                    CURSOR.execute(
                        "SELECT * FROM usuarios WHERE usuario = ? AND password = ?",
                        (usuario_input, password_input),
                    )
                    user = CURSOR.fetchone()

                    if user:
                        st.session_state.autenticado = True
                        st.session_state.usuario_actual = usuario_input
                        st.success("¡Acceso concedido!")
                        st.rerun()
                    else:
                        st.error("Usuario o contraseña incorrectos.")
                else:
                    st.warning("Por favor ingresa tu usuario y contraseña.")


# ------------------------------------------------------------------------------
# MÓDULOS DEL SISTEMA
# ------------------------------------------------------------------------------


def modulo_panel_control():
    """Módulo 1: Alertas Generales de Morosidad y Resumen General"""
    st.markdown("## 🚨 Panel de Control y Alertas de Cobro")
    st.caption("Monitoreo unificado de créditos de electrodomésticos y préstamos de dinero.")

    hoy = datetime.now().date()

    total_cred_act = pd.read_sql_query("SELECT COUNT(*) as total FROM creditos WHERE estado = 'ACTIVO'", CONN).iloc[0]['total']
    total_prest_act = pd.read_sql_query("SELECT COUNT(*) as total FROM prestamos WHERE estado = 'ACTIVO'", CONN).iloc[0]['total']
    
    q_cred = """
        SELECT c.id, cl.nombre AS cliente, cl.telefono, p.nombre AS producto, v.nombre AS vendedor,
               c.monto_cuota, c.frecuencia_dias, c.fecha_inicio, c.num_cuotas,
               COALESCE(c.cuotas_diferidas, 0) AS diferidas,
               (SELECT COALESCE(SUM(monto), 0) FROM pagos WHERE credito_id = c.id) AS total_pagado
        FROM creditos c
        JOIN clientes cl ON c.cliente_id = cl.id
        JOIN productos p ON c.producto_id = p.id
        LEFT JOIN vendedores v ON c.vendedor_id = v.id
        WHERE c.estado = 'ACTIVO'
    """
    creditos = pd.read_sql_query(q_cred, CONN)
    morosos_cred = []

    for _, row in creditos.iterrows():
        m_cuota = row["monto_cuota"]
        if not m_cuota or m_cuota <= 0:
            continue

        cuotas_pagadas = int(row["total_pagado"] // m_cuota)
        cuotas_saltadas = int(row["diferidas"])
        fecha_inicio = datetime.strptime(row["fecha_inicio"], "%Y-%m-%d").date()
        
        frec_dias = int(row["frecuencia_dias"])
        dias_delta = int((cuotas_pagadas + cuotas_saltadas + 1) * frec_dias)
        proxima_fecha = fecha_inicio + timedelta(days=dias_delta)

        if hoy > proxima_fecha and cuotas_pagadas < row["num_cuotas"]:
            dias_atraso = (hoy - proxima_fecha).days
            morosos_cred.append({
                "N°": row["id"],
                "Cliente": row["cliente"],
                "Teléfono": row["telefono"],
                "Producto": row["producto"],
                "Frecuencia": f"Cada {frec_dias} días",
                "Próx. Vencimiento": proxima_fecha.strftime("%d/%m/%Y"),
                "Atraso": f"{dias_atraso} días"
            })

    q_prest = """
        SELECT pr.id, cl.nombre AS cliente, cl.telefono, v.nombre AS vendedor,
               pr.monto_cuota, pr.frecuencia_dias, pr.fecha_inicio, pr.num_cuotas,
               COALESCE(pr.cuotas_diferidas, 0) AS diferidas,
               (SELECT COALESCE(SUM(monto), 0) FROM pagos_prestamos WHERE prestamo_id = pr.id) AS total_pagado
        FROM prestamos pr
        JOIN clientes cl ON pr.cliente_id = cl.id
        LEFT JOIN vendedores v ON pr.vendedor_id = v.id
        WHERE pr.estado = 'ACTIVO'
    """
    prestamos = pd.read_sql_query(q_prest, CONN)
    morosos_prest = []

    for _, row in prestamos.iterrows():
        m_cuota = row["monto_cuota"]
        if not m_cuota or m_cuota <= 0:
            continue

        cuotas_pagadas = int(row["total_pagado"] // m_cuota)
        cuotas_saltadas = int(row["diferidas"])
        fecha_inicio = datetime.strptime(row["fecha_inicio"], "%Y-%m-%d").date()
        
        frec_dias = int(row["frecuencia_dias"])
        dias_delta = int((cuotas_pagadas + cuotas_saltadas + 1) * frec_dias)
        proxima_fecha = fecha_inicio + timedelta(days=dias_delta)

        if hoy > proxima_fecha and cuotas_pagadas < row["num_cuotas"]:
            dias_atraso = (hoy - proxima_fecha).days
            morosos_prest.append({
                "N°": row["id"],
                "Cliente": row["cliente"],
                "Teléfono": row["telefono"],
                "Frecuencia": f"Cada {frec_dias} días",
                "Próx. Vencimiento": proxima_fecha.strftime("%d/%m/%Y"),
                "Atraso": f"{dias_atraso} días"
            })

    m_col1, m_col2, m_col3 = st.columns(3)
    m_col1.metric("Créditos de Equipos Activos", total_cred_act)
    m_col2.metric("Préstamos Financieros Activos", total_prest_act)
    m_col3.metric("Casos en Morosidad", len(morosos_cred) + len(morosos_prest), delta_color="inverse")

    st.markdown("---")

    col_a, col_b = st.columns(2)

    with col_a:
        with st.container(border=True):
            st.markdown("### 📦 Créditos de Electrodomésticos")
            if morosos_cred:
                st.error(f"⚠️ **{len(morosos_cred)}** crédito(s) en mora:")
                st.dataframe(pd.DataFrame(morosos_cred), use_container_width=True, hide_index=True)
            else:
                st.success("✅ Al día con todos los créditos de electrodomésticos.")

    with col_b:
        with st.container(border=True):
            st.markdown("### 💸 Préstamos de Dinero")
            if morosos_prest:
                st.error(f"⚠️ **{len(morosos_prest)}** préstamo(s) en mora:")
                st.dataframe(pd.DataFrame(morosos_prest), use_container_width=True, hide_index=True)
            else:
                st.success("✅ Al día con todos los préstamos de dinero.")


def modulo_inventario():
    """Módulo 2: Control de Inventario"""
    st.markdown("## 📦 Control de Inventario")

    tab_ver, tab_agregar, tab_editar, tab_eliminar = st.tabs(
        ["📋 Stock Actual", "➕ Nuevo / Reponer", "✏️ Editar Producto", "🗑️ Eliminar Producto"]
    )

    with tab_ver:
        prods = pd.read_sql_query(
            "SELECT id AS 'ID', codigo AS 'Código', nombre AS 'Producto', precio AS 'Precio ($)', stock AS 'Disponible' FROM productos",
            CONN,
        )
        st.dataframe(
            prods,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Precio ($)": st.column_config.NumberColumn(format="$%.2f"),
                "Disponible": st.column_config.NumberColumn(format="%d uds"),
            },
        )

    with tab_agregar:
        col_nuevo, col_existente = st.columns(2)

        with col_nuevo:
            with st.container(border=True):
                st.markdown("#### Registrar Nuevo Producto")
                cod = st.text_input("Código de Producto", key="inv_cod")
                nom = st.text_input("Nombre / Modelo", key="inv_nom")
                precio = st.number_input("Precio de Contado ($)", min_value=0.0, step=10.0, key="inv_precio")
                cant = st.number_input("Cantidad Inicial", min_value=1, step=1, key="inv_cant")

                if st.button("Registrar Producto", key="btn_reg_prod", type="primary"):
                    if cod and nom:
                        try:
                            CURSOR.execute(
                                "INSERT INTO productos (codigo, nombre, precio, stock) VALUES (?,?,?,?)",
                                (cod, nom, precio, cant),
                            )
                            CONN.commit()
                            st.success("Producto agregado al catálogo.")
                            st.rerun()
                        except sqlite3.IntegrityError:
                            st.error("El código ya pertenece a otro producto.")
                    else:
                        st.warning("Completa los campos obligatorios.")

        with col_existente:
            with st.container(border=True):
                st.markdown("#### Reponer / Sumar Stock")
                prods_df = pd.read_sql_query("SELECT id, nombre, stock FROM productos", CONN)
                if not prods_df.empty:
                    opciones = {f"{r['nombre']} (Stock: {r['stock']})": r["id"] for _, r in prods_df.iterrows()}
                    prod_seleccionado = st.selectbox("Selecciona Producto", list(opciones.keys()), key="inv_rep_prod")
                    add_cant = st.number_input("Cantidad a Añadir", min_value=1, step=1, key="inv_rep_cant")

                    if st.button("Aumentar Inventario", key="btn_add_stock"):
                        p_id = opciones[prod_seleccionado]
                        CURSOR.execute("UPDATE productos SET stock = stock + ? WHERE id = ?", (add_cant, p_id))
                        CONN.commit()
                        st.success("Inventario actualizado.")
                        st.rerun()

    with tab_editar:
        st.markdown("#### Editar Datos de un Producto")
        prods_df = pd.read_sql_query("SELECT * FROM productos", CONN)
        if not prods_df.empty:
            mapa_edit = {f"{r['codigo']} - {r['nombre']}": r["id"] for _, r in prods_df.iterrows()}
            p_sel_edit = st.selectbox("Selecciona Producto a Editar", list(mapa_edit.keys()), key="inv_edit_sel")
            p_id_edit = mapa_edit[p_sel_edit]

            p_data = prods_df[prods_df["id"] == p_id_edit].iloc[0]

            with st.form("form_editar_prod"):
                nuevo_cod = st.text_input("Código", value=p_data["codigo"])
                nuevo_nom = st.text_input("Nombre / Modelo", value=p_data["nombre"])
                nuevo_precio = st.number_input("Precio ($)", min_value=0.0, value=float(p_data["precio"]), step=5.0)
                nuevo_stock = st.number_input("Stock Total", min_value=0, value=int(p_data["stock"]), step=1)

                if st.form_submit_button("Guardar Cambios", type="primary"):
                    try:
                        CURSOR.execute(
                            "UPDATE productos SET codigo = ?, nombre = ?, precio = ?, stock = ? WHERE id = ?",
                            (nuevo_cod, nuevo_nom, nuevo_precio, nuevo_stock, p_id_edit),
                        )
                        CONN.commit()
                        st.success("Producto modificado correctamente.")
                        st.rerun()
                    except sqlite3.IntegrityError:
                        st.error("El código ya está siendo usado por otro producto.")
        else:
            st.info("No hay productos registrados para editar.")

    with tab_eliminar:
        st.markdown("#### Eliminar Producto del Catálogo")
        prods_df = pd.read_sql_query("SELECT id, codigo, nombre FROM productos", CONN)
        if not prods_df.empty:
            mapa_del = {f"{r['codigo']} - {r['nombre']}": r["id"] for _, r in prods_df.iterrows()}
            p_sel_del = st.selectbox("Selecciona Producto a Eliminar", list(mapa_del.keys()), key="inv_del_sel")
            p_id_del = mapa_del[p_sel_del]

            st.warning("⚠️ Precaución: Esta acción borrará el producto del inventario.")
            if st.button("🗑️ Eliminar Producto", key="btn_del_prod"):
                en_uso = pd.read_sql_query(f"SELECT id FROM creditos WHERE producto_id = {p_id_del}", CONN)
                if not en_uso.empty:
                    st.error("No se puede eliminar el producto porque tiene historial de créditos asociados.")
                else:
                    CURSOR.execute("DELETE FROM productos WHERE id = ?", (p_id_del,))
                    CONN.commit()
                    st.success("Producto eliminado exitosamente.")
                    st.rerun()
        else:
            st.info("No hay productos para eliminar.")


def modulo_prestamos_dinero():
    """Módulo 3: Préstamos de Dinero"""
    st.markdown("## 💸 Alquiler y Préstamo de Dinero")

    t1, t2 = st.tabs(["📝 Registrar Nuevo Préstamo", "💰 Cobros y Abonos"])

    with t1:
        clientes = pd.read_sql_query("SELECT id, cedula || ' - ' || nombre AS info FROM clientes", CONN)
        vendedores = pd.read_sql_query("SELECT id, nombre FROM vendedores", CONN)

        if clientes.empty or vendedores.empty:
            st.warning("⚠️ Debes registrar al menos un cliente y un vendedor antes de procesar préstamos.")
            return

        m_cli = {r["info"]: r["id"] for _, r in clientes.iterrows()}
        m_ven = {r["nombre"]: r["id"] for _, r in vendedores.iterrows()}

        with st.container(border=True):
            c1, c2 = st.columns(2)
            cli_sel = c1.selectbox("Cliente Solicitante", list(m_cli.keys()), key="prest_cli_sel")
            ven_sel = c2.selectbox("Vendedor / Empleado que Despacha", list(m_ven.keys()), key="prest_ven_sel")

            col_a, col_b, col_c, col_d, col_e = st.columns(5)
            monto = col_a.number_input("Monto Préstamo ($)", min_value=10.0, step=10.0, key="prest_monto")
            interes_pct = col_b.number_input("% Interés", min_value=0.0, value=10.0, step=1.0, key="prest_interes")
            num_cuotas = col_c.number_input("N° Cuotas", min_value=1, value=4, key="prest_cuotas")
            frecuencia = col_d.selectbox("Frecuencia", ["Semanal (7 días)", "Quincenal (15 días)", "Mensual (30 días)"], key="prest_frec")
            fecha_inicio_prest = col_e.date_input("Fecha Inicio Cobro", value=datetime.now().date(), key="prest_fecha_inicio")

            frec_dias = 7 if "Semanal" in frecuencia else (15 if "Quincenal" in frecuencia else 30)
            total_pagar = monto + (monto * (interes_pct / 100))
            monto_cuota = total_pagar / num_cuotas if num_cuotas > 0 else 0

            st.info(
                f"💵 **Capital:** ${monto:.2f} | **Interés:** {interes_pct}% | **Total a Devolver:** ${total_pagar:.2f}\n\n"
                f"📅 Plan: **{num_cuotas}** cuotas de **${monto_cuota:.2f}** (Inicio: **{fecha_inicio_prest.strftime('%d/%m/%Y')}**, cada **{frec_dias}** días)"
            )

            if st.button("Aprobar Préstamo", key="btn_aprobar_prest", type="primary"):
                CURSOR.execute(
                    """
                    INSERT INTO prestamos (cliente_id, vendedor_id, monto_prestado, tasa_interes, monto_total_pagar, num_cuotas, monto_cuota, frecuencia_dias, fecha_inicio, cuotas_diferidas)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
                """,
                    (
                        m_cli[cli_sel],
                        m_ven[ven_sel],
                        monto,
                        interes_pct,
                        total_pagar,
                        num_cuotas,
                        monto_cuota,
                        frec_dias,
                        fecha_inicio_prest.strftime("%Y-%m-%d"),
                    ),
                )
                CONN.commit()
                st.success("Préstamo otorgado y registrado correctamente.")
                st.rerun()

    with t2:
        query = """
            SELECT pr.id, cl.nombre AS cliente, v.nombre AS vendedor, pr.monto_total_pagar, pr.estado
            FROM prestamos pr
            JOIN clientes cl ON pr.cliente_id = cl.id
            LEFT JOIN vendedores v ON pr.vendedor_id = v.id
            ORDER BY pr.id DESC
        """
        p_df = pd.read_sql_query(query, CONN)

        if p_df.empty:
            st.info("No hay préstamos registrados.")
            return

        m_prest = {
            f"N° {r['id']} - {r['cliente']} (Atendido por: {r['vendedor']}) [{r['estado']}]": r["id"]
            for _, r in p_df.iterrows()
        }
        p_sel = st.selectbox("Buscar Préstamo", list(m_prest.keys()), key="prest_buscar_sel")
        p_id = m_prest[p_sel]

        p_row = pd.read_sql_query(f"SELECT * FROM prestamos WHERE id = {p_id}", CONN).iloc[0]
        pagos_df = pd.read_sql_query(
            f"SELECT id AS 'N° Pago', monto AS 'Monto ($)', fecha AS 'Fecha' FROM pagos_prestamos WHERE prestamo_id = {p_id}",
            CONN,
        )

        total_abonado = pagos_df["Monto ($)"].sum() if not pagos_df.empty else 0.0
        saldo_pendiente = max(p_row["monto_total_pagar"] - total_abonado, 0.0)
        
        m_cuota = p_row["monto_cuota"]
        cuotas_pagadas = int(total_abonado // m_cuota) if m_cuota and m_cuota > 0 else 0
        cuotas_saltadas = int(p_row.get("cuotas_diferidas", 0) or 0)
        frec_dias = int(p_row["frecuencia_dias"])

        fecha_emision = datetime.strptime(p_row["fecha_inicio"], "%Y-%m-%d").date()
        dias_delta = int((cuotas_pagadas + cuotas_saltadas + 1) * frec_dias)
        proxima_fecha = fecha_emision + timedelta(days=dias_delta)

        st.markdown(
            f"📅 **Inicio de Cobro:** `{fecha_emision.strftime('%d/%m/%Y')}` | "
            f"🔁 **Frecuencia:** `Cada {frec_dias} días` | "
            f"⏳ **Próximo Pago:** `{proxima_fecha.strftime('%d/%m/%Y')}` | "
            f"⏭️ **Cuotas Saltadas:** `{cuotas_saltadas}`"
        )

        m1, m2, m3 = st.columns(3)
        m1.metric("Monto Total + Interés", f"${p_row['monto_total_pagar']:.2f}")
        m2.metric("Total Abonado", f"${total_abonado:.2f}")
        m3.metric("Saldo Pendiente", f"${saldo_pendiente:.2f}")

        st.dataframe(pagos_df, use_container_width=True, hide_index=True)

        st.markdown("---")
        c_pago, c_admin = st.columns(2)

        with c_pago:
            with st.container(border=True):
                if p_row["estado"] == "ACTIVO" and saldo_pendiente > 0:
                    val_sugerido = float(min(p_row["monto_cuota"], saldo_pendiente)) if p_row["monto_cuota"] > 0 else 1.0
                    monto_ingresado = st.number_input(
                        "Monto de Abono ($)",
                        min_value=0.01,
                        value=val_sugerido,
                        key="prest_monto_abono"
                    )

                    monto_a_cobrar = min(monto_ingresado, saldo_pendiente)
                    if monto_ingresado > saldo_pendiente:
                        st.warning(f"ℹ️ El monto ingresado superaba la deuda restante (${saldo_pendiente:.2f}). Se abonará exactamente ${monto_a_cobrar:.2f}.")

                    col_btn1, col_btn2 = st.columns(2)
                    if col_btn1.button("Registrar Abono", key="btn_abono_prest", type="primary"):
                        CURSOR.execute(
                            "INSERT INTO pagos_prestamos (prestamo_id, monto, fecha) VALUES (?, ?, ?)",
                            (p_id, monto_a_cobrar, datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
                        )
                        if (saldo_pendiente - monto_a_cobrar) <= 0:
                            CURSOR.execute("UPDATE prestamos SET estado = 'FINALIZADO' WHERE id = ?", (p_id,))
                        CONN.commit()
                        st.success(f"Abono de ${monto_a_cobrar:.2f} registrado con éxito.")
                        st.rerun()

                    if col_btn2.button("⏭️ Saltar / Diferir Cuota", key="btn_saltar_prest"):
                        CURSOR.execute("UPDATE prestamos SET cuotas_diferidas = cuotas_diferidas + 1 WHERE id = ?", (p_id,))
                        CONN.commit()
                        siguiente_fecha = proxima_fecha + timedelta(days=frec_dias)
                        st.warning(f"Cuota diferida. El siguiente cobro pasa al {siguiente_fecha.strftime('%d/%m/%Y')}.")
                        st.rerun()
                else:
                    st.success("Préstamo completamente saldado.")

        with c_admin:
            with st.container(border=True):
                st.markdown("#### Opciones Administrativas")
                if st.button("🏁 Finalizar Préstamo Manualmente", key="btn_fin_prest"):
                    CURSOR.execute("UPDATE prestamos SET estado = 'FINALIZADO' WHERE id = ?", (p_id,))
                    CONN.commit()
                    st.warning("Préstamo marcado como Finalizado.")
                    st.rerun()

                if st.button("🗑️ Eliminar Préstamo", key="btn_del_prest"):
                    CURSOR.execute("DELETE FROM pagos_prestamos WHERE prestamo_id = ?", (p_id,))
                    CURSOR.execute("DELETE FROM prestamos WHERE id = ?", (p_id,))
                    CONN.commit()
                    st.error("Préstamo y sus cobros eliminados.")
                    st.rerun()


def modulo_creditos_electrodomesticos():
    """Módulo 4: Otorgar y Cobrar Créditos de Electrodomésticos"""
    st.markdown("## 📝 Créditos de Electrodomésticos")

    t1, t2 = st.tabs(["📝 Otorgar Nuevo Crédito", "💰 Gestor de Cobros"])

    with t1:
        clientes = pd.read_sql_query("SELECT id, cedula || ' - ' || nombre AS info FROM clientes", CONN)
        productos = pd.read_sql_query("SELECT id, nombre, precio FROM productos WHERE stock > 0", CONN)
        vendedores = pd.read_sql_query("SELECT id, nombre FROM vendedores", CONN)

        if clientes.empty or productos.empty or vendedores.empty:
            st.warning("⚠️ Se requiere registrar al menos un cliente, un producto con stock y un vendedor para procesar la venta.")
            return

        mapa_clientes = {row["info"]: row["id"] for _, row in clientes.iterrows()}
        mapa_productos = {f"{row['nombre']} (${row['precio']:.2f})": row for _, row in productos.iterrows()}
        mapa_vendedores = {row["nombre"]: row["id"] for _, row in vendedores.iterrows()}

        with st.container(border=True):
            c1, c2, c3 = st.columns(3)
            cliente_sel = c1.selectbox("Seleccionar Cliente", list(mapa_clientes.keys()), key="cred_cli_sel")
            prod_sel = c2.selectbox("Seleccionar Electrodoméstico", list(mapa_productos.keys()), key="cred_prod_sel")
            vendedor_sel = c3.selectbox("Vendedor / Empleado que Despacha", list(mapa_vendedores.keys()), key="cred_ven_sel")

            prod_info = mapa_productos[prod_sel]

            col1, col2, col3, col4 = st.columns(4)
            inicial = col1.number_input("Inicial ($)", min_value=0.0, max_value=float(prod_info["precio"]), key="cred_inicial")
            num_cuotas = col2.number_input("Número de Cuotas", min_value=1, value=4, key="cred_cuotas")
            frecuencia = col3.selectbox("Frecuencia de Pago", ["Semanal (7 días)", "Quincenal (15 días)", "Mensual (30 días)"], key="cred_frec")
            fecha_inicio_cred = col4.date_input("Fecha Inicio Cobro", value=datetime.now().date(), key="cred_fecha_inicio")

            frec_dias = 7 if "Semanal" in frecuencia else (15 if "Quincenal" in frecuencia else 30)
            monto_financiar = prod_info["precio"] - inicial
            cuota_calculada = monto_financiar / num_cuotas if num_cuotas > 0 else 0

            st.info(
                f"📊 **Resumen:** Restante: **${monto_financiar:.2f}** | **{num_cuotas}** cuotas de **${cuota_calculada:.2f}** "
                f"(Inicio: **{fecha_inicio_cred.strftime('%d/%m/%Y')}**, paga cada **{frec_dias}** días) | Despachado por: **{vendedor_sel}**"
            )

            if st.button("Aprobar y Emitir Crédito", key="btn_emitir_cred", type="primary"):
                CURSOR.execute(
                    """
                    INSERT INTO creditos (cliente_id, producto_id, vendedor_id, monto_total, inicial, num_cuotas, monto_cuota, frecuencia_dias, fecha_inicio, cuotas_diferidas)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
                """,
                    (
                        mapa_clientes[cliente_sel],
                        prod_info["id"],
                        mapa_vendedores[vendedor_sel],
                        prod_info["precio"],
                        inicial,
                        num_cuotas,
                        cuota_calculada,
                        frec_dias,
                        fecha_inicio_cred.strftime("%Y-%m-%d"),
                    ),
                )

                CURSOR.execute("UPDATE productos SET stock = stock - 1 WHERE id = ?", (prod_info["id"],))
                CONN.commit()
                st.success("Crédito emitido y asignado al vendedor con éxito.")
                st.rerun()

    with t2:
        query = """
            SELECT c.id, cl.nombre AS cliente, p.nombre AS producto, v.nombre AS vendedor, c.monto_total, c.inicial, c.estado
            FROM creditos c
            JOIN clientes cl ON c.cliente_id = cl.id
            JOIN productos p ON c.producto_id = p.id
            LEFT JOIN vendedores v ON c.vendedor_id = v.id
            ORDER BY c.id DESC
        """
        creditos = pd.read_sql_query(query, CONN)

        if creditos.empty:
            st.info("No hay créditos de electrodomésticos registrados.")
            return

        mapa_creditos = {
            f"N° {r['id']} - {r['cliente']} ({r['producto']}) - Despachó: {r['vendedor']} [{r['estado']}]": r["id"]
            for _, r in creditos.iterrows()
        }
        seleccion = st.selectbox("Buscar Crédito", list(mapa_creditos.keys()), key="cred_buscar_sel")
        cred_id = mapa_creditos[seleccion]

        credito_row = pd.read_sql_query(f"SELECT * FROM creditos WHERE id = {cred_id}", CONN).iloc[0]
        pagos_df = pd.read_sql_query(
            f"SELECT id AS 'N° Pago', monto AS 'Monto ($)', fecha AS 'Fecha' FROM pagos WHERE credito_id = {cred_id}",
            CONN,
        )

        total_abonado = pagos_df["Monto ($)"].sum() if not pagos_df.empty else 0.0
        saldo_restante = max((credito_row["monto_total"] - credito_row["inicial"]) - total_abonado, 0.0)
        
        m_cuota = credito_row["monto_cuota"]
        cuotas_pagadas = int(total_abonado // m_cuota) if m_cuota and m_cuota > 0 else 0
        cuotas_saltadas = int(credito_row.get("cuotas_diferidas", 0) or 0)
        frec_dias = int(credito_row["frecuencia_dias"])

        fecha_emision = datetime.strptime(credito_row["fecha_inicio"], "%Y-%m-%d").date()
        dias_delta = int((cuotas_pagadas + cuotas_saltadas + 1) * frec_dias)
        proxima_fecha = fecha_emision + timedelta(days=dias_delta)

        st.markdown(
            f"📅 **Inicio de Cobro:** `{fecha_emision.strftime('%d/%m/%Y')}` | "
            f"🔁 **Frecuencia:** `Cada {frec_dias} días` | "
            f"⏳ **Próximo Pago:** `{proxima_fecha.strftime('%d/%m/%Y')}` | "
            f"⏭️ **Cuotas Saltadas:** `{cuotas_saltadas}`"
        )

        m1, m2, m3 = st.columns(3)
        m1.metric("Precio del Producto", f"${credito_row['monto_total']:.2f}")
        m2.metric("Total Abonado", f"${total_abonado + credito_row['inicial']:.2f}")
        m3.metric("Saldo Pendiente", f"${saldo_restante:.2f}")

        st.dataframe(pagos_df, use_container_width=True, hide_index=True)

        st.markdown("---")
        col_pago, col_admin = st.columns(2)

        with col_pago:
            with st.container(border=True):
                if credito_row["estado"] == "ACTIVO" and saldo_restante > 0:
                    val_sugerido = float(min(credito_row["monto_cuota"], saldo_restante)) if credito_row["monto_cuota"] > 0 else 1.0
                    monto_ingresado = st.number_input(
                        "Monto a Cobrar ($)",
                        min_value=0.01,
                        value=val_sugerido,
                        key="cred_monto_pago"
                    )

                    monto_a_cobrar = min(monto_ingresado, saldo_restante)
                    if monto_ingresado > saldo_restante:
                        st.warning(f"ℹ️ El monto ingresado superaba el saldo pendiente (${saldo_restante:.2f}). Se registrarán exactamente ${monto_a_cobrar:.2f}.")

                    col_btn1, col_btn2 = st.columns(2)
                    if col_btn1.button("Registrar Pago", key="btn_cobro_cred", type="primary"):
                        CURSOR.execute(
                            "INSERT INTO pagos (credito_id, monto, fecha) VALUES (?, ?, ?)",
                            (cred_id, monto_a_cobrar, datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
                        )

                        if (saldo_restante - monto_a_cobrar) <= 0:
                            CURSOR.execute("UPDATE creditos SET estado = 'FINALIZADO' WHERE id = ?", (cred_id,))

                        CONN.commit()
                        st.success(f"Pago de ${monto_a_cobrar:.2f} registrado con éxito.")
                        st.rerun()

                    if col_btn2.button("⏭️ Saltar / Diferir Cuota", key="btn_saltar_cred"):
                        CURSOR.execute("UPDATE creditos SET cuotas_diferidas = cuotas_diferidas + 1 WHERE id = ?", (cred_id,))
                        CONN.commit()
                        siguiente_fecha = proxima_fecha + timedelta(days=frec_dias)
                        st.warning(f"Cuota diferida. El siguiente cobro pasa al {siguiente_fecha.strftime('%d/%m/%Y')}.")
                        st.rerun()
                else:
                    st.success("Crédito completamente saldado.")

        with col_admin:
            with st.container(border=True):
                st.markdown("#### Opciones Administrativas")
                if st.button("🏁 Finalizar Crédito Manualmente", key="btn_fin_cred"):
                    CURSOR.execute("UPDATE creditos SET estado = 'FINALIZADO' WHERE id = ?", (cred_id,))
                    CONN.commit()
                    st.warning("Crédito marcado como Finalizado.")
                    st.rerun()

                if st.button("🗑️ Eliminar Crédito", key="btn_del_cred"):
                    CURSOR.execute("DELETE FROM pagos WHERE credito_id = ?", (cred_id,))
                    CURSOR.execute("DELETE FROM creditos WHERE id = ?", (cred_id,))
                    CONN.commit()
                    st.error("Crédito y sus pagos asociados han sido eliminados.")
                    st.rerun()


def modulo_clientes():
    """Módulo 5: Gestión de Clientes"""
    st.markdown("## 👤 Gestión de Clientes")

    t1, t2 = st.tabs(["📋 Directorio de Clientes", "➕ Registrar Cliente"])

    with t1:
        clientes = pd.read_sql_query("SELECT id AS 'ID', cedula AS 'Cédula', nombre AS 'Nombre', telefono AS 'Teléfono', direccion AS 'Dirección' FROM clientes", CONN)
        st.dataframe(clientes, use_container_width=True, hide_index=True)

    with t2:
        with st.container(border=True):
            st.markdown("#### Nuevo Cliente")
            c1, c2 = st.columns(2)
            cedula = c1.text_input("Cédula / Identificación", key="cli_ced")
            nombre = c2.text_input("Nombre Completo", key="cli_nom")
            telefono = c1.text_input("Teléfono de Contacto", key="cli_tel")
            direccion = c2.text_input("Dirección de Habitación", key="cli_dir")

            if st.button("Guardar Cliente", key="btn_reg_cli", type="primary"):
                if cedula and nombre:
                    try:
                        CURSOR.execute(
                            "INSERT INTO clientes (cedula, nombre, telefono, direccion) VALUES (?, ?, ?, ?)",
                            (cedula, nombre, telefono, direccion)
                        )
                        CONN.commit()
                        st.success("Cliente registrado correctamente.")
                        st.rerun()
                    except sqlite3.IntegrityError:
                        st.error("Ya existe un cliente con esa Cédula.")
                else:
                    st.warning("Cédula y Nombre son campos obligatorios.")


def modulo_vendedores():
    """Módulo 6: Gestión de Vendedores"""
    st.markdown("## 👔 Gestión de Vendedores")

    t1, t2 = st.tabs(["📋 Equipo de Ventas", "➕ Registrar Vendedor"])

    with t1:
        vendedores = pd.read_sql_query("SELECT id AS 'ID', cedula AS 'Cédula', nombre AS 'Nombre', telefono AS 'Teléfono' FROM vendedores", CONN)
        st.dataframe(vendedores, use_container_width=True, hide_index=True)

    with t2:
        with st.container(border=True):
            st.markdown("#### Nuevo Vendedor")
            c1, c2 = st.columns(2)
            cedula = c1.text_input("Cédula", key="ven_ced")
            nombre = c2.text_input("Nombre Completo", key="ven_nom")
            telefono = st.text_input("Teléfono", key="ven_tel")

            if st.button("Guardar Vendedor", key="btn_reg_ven", type="primary"):
                if cedula and nombre:
                    try:
                        CURSOR.execute(
                            "INSERT INTO vendedores (cedula, nombre, telefono) VALUES (?, ?, ?)",
                            (cedula, nombre, telefono)
                        )
                        CONN.commit()
                        st.success("Vendedor registrado con éxito.")
                        st.rerun()
                    except sqlite3.IntegrityError:
                        st.error("Ya existe un vendedor con esta cédula.")
                else:
                    st.warning("Por favor completa los campos obligatorios.")


# ------------------------------------------------------------------------------
# NAVEGACIÓN PRINCIPAL (PESTAÑAS GIGANTES SUPERIORES Y CONTROL DE SESIÓN)
# ------------------------------------------------------------------------------
def main():
    # Inicializar variable de estado para saber si el usuario ha iniciado sesión
    if "autenticado" not in st.session_state:
        st.session_state.autenticado = False

    # 1. SI NO ESTÁ AUTENTICADO: Muestra la pantalla de Login y detiene la ejecución
    if not st.session_state.autenticado:
        pantalla_login()
        return

    # 2. SI ESTÁ AUTENTICADO: Muestra la cabecera y el sistema completo
    col_title, col_user = st.columns([4, 1])
    with col_title:
        st.markdown(
            f"""
            <div class="hero-header">
                <h1>🏢 {EMPRESA}</h1>
                <p>Sistema Integral de Control Comercial, Gestión de Créditos y Préstamos</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col_user:
        st.markdown(f"**Bienvenido(a),** `{st.session_state.get('usuario_actual', 'Usuario')}`")
        if st.button("🚪 Cerrar Sesión", key="btn_logout"):
            st.session_state.autenticado = False
            st.rerun()

    # Estado de la sesión para la pestaña activa del menú principal
    if "pestana_activa" not in st.session_state:
        st.session_state.pestana_activa = "📊 Panel de Control"

    # Fila de Botones Grandes (Menú Superior)
    c1, c2, c3, c4, c5, c6 = st.columns(6)

    with c1:
        if st.button("📊 Panel", use_container_width=True, type="primary" if st.session_state.pestana_activa == "📊 Panel de Control" else "secondary"):
            st.session_state.pestana_activa = "📊 Panel de Control"
            st.rerun()

    with c2:
        if st.button("📦 Inventario", use_container_width=True, type="primary" if st.session_state.pestana_activa == "📦 Inventario" else "secondary"):
            st.session_state.pestana_activa = "📦 Inventario"
            st.rerun()

    with c3:
        if st.button("💸 Préstamos", use_container_width=True, type="primary" if st.session_state.pestana_activa == "💸 Préstamos de Dinero" else "secondary"):
            st.session_state.pestana_activa = "💸 Préstamos de Dinero"
            st.rerun()

    with c4:
        if st.button("📺 Créditos", use_container_width=True, type="primary" if st.session_state.pestana_activa == "📺 Créditos Electrodomésticos" else "secondary"):
            st.session_state.pestana_activa = "📺 Créditos Electrodomésticos"
            st.rerun()

    with c5:
        if st.button("👤 Clientes", use_container_width=True, type="primary" if st.session_state.pestana_activa == "👤 Clientes" else "secondary"):
            st.session_state.pestana_activa = "👤 Clientes"
            st.rerun()

    with c6:
        if st.button("👔 Vendedores", use_container_width=True, type="primary" if st.session_state.pestana_activa == "👔 Vendedores" else "secondary"):
            st.session_state.pestana_activa = "👔 Vendedores"
            st.rerun()

    st.markdown("---")

    # Enrutamiento de la pestaña seleccionada
    opcion = st.session_state.pestana_activa

    if opcion == "📊 Panel de Control":
        modulo_panel_control()
    elif opcion == "📦 Inventario":
        modulo_inventario()
    elif opcion == "💸 Préstamos de Dinero":
        modulo_prestamos_dinero()
    elif opcion == "📺 Créditos Electrodomésticos":
        modulo_creditos_electrodomesticos()
    elif opcion == "👤 Clientes":
        modulo_clientes()
    elif opcion == "👔 Vendedores":
        modulo_vendedores()


if __name__ == "__main__":
    main()