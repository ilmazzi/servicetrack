import sys
import sqlite3
import os
import shutil
from pathlib import Path


APP_NAME = "Service Track"


def get_data_dir():
    if getattr(sys, "frozen", False):
        local_app_data = os.getenv("LOCALAPPDATA")
        if local_app_data:
            return Path(local_app_data) / APP_NAME
        return Path.home() / f".{APP_NAME}"
    return Path(__file__).parent


def get_db_path():
    data_dir = get_data_dir()
    data_dir.mkdir(parents=True, exist_ok=True)
    db_path = data_dir / "gestionale.sqlite"

    if getattr(sys, "frozen", False) and not db_path.exists():
        old_db_path = Path(sys.executable).parent / "gestionale.sqlite"
        if old_db_path.exists():
            shutil.copy2(old_db_path, db_path)

    return db_path


DB_PATH = get_db_path()


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS clienti (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ragione_sociale TEXT NOT NULL UNIQUE
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS interventi (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            data TEXT NOT NULL,
            cliente_id INTEGER NOT NULL,
            note TEXT,
            km REAL DEFAULT 0,
            gasolio REAL DEFAULT 0,
            spese_albergo_ristorante REAL DEFAULT 0,
            costo_servizio REAL DEFAULT 0,
            corrispettivo REAL DEFAULT 0,
            iva_percentuale REAL DEFAULT 22,
            iva_importo REAL DEFAULT 0,
            totale REAL DEFAULT 0,
            FOREIGN KEY (cliente_id) REFERENCES clienti(id)
        )
    """)

    conn.commit()
    conn.close()


def add_cliente(ragione_sociale):
    nome = ragione_sociale.strip()
    if not nome:
        raise ValueError("Il nome cliente e' obbligatorio.")

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT OR IGNORE INTO clienti (ragione_sociale) VALUES (?)",
        (nome,),
    )
    cursor.execute("SELECT id FROM clienti WHERE ragione_sociale = ?", (nome,))
    cliente_id = cursor.fetchone()["id"]
    conn.commit()
    conn.close()
    return cliente_id


def list_clienti():
    conn = get_connection()
    clienti = conn.execute(
        "SELECT id, ragione_sociale FROM clienti ORDER BY ragione_sociale"
    ).fetchall()
    conn.close()
    return clienti


def add_intervento(
    data,
    cliente_nome,
    note,
    km,
    gasolio,
    spese_albergo_ristorante,
    costo_servizio,
    iva_percentuale,
):
    cliente_id = add_cliente(cliente_nome)
    corrispettivo = round(
        gasolio + spese_albergo_ristorante + costo_servizio,
        2,
    )
    iva_importo = round(corrispettivo * iva_percentuale / 100, 2)
    totale = round(corrispettivo + iva_importo, 2)

    conn = get_connection()
    conn.execute(
        """
        INSERT INTO interventi (
            data,
            cliente_id,
            note,
            km,
            gasolio,
            spese_albergo_ristorante,
            costo_servizio,
            corrispettivo,
            iva_percentuale,
            iva_importo,
            totale
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            data,
            cliente_id,
            note.strip(),
            km,
            gasolio,
            spese_albergo_ristorante,
            costo_servizio,
            corrispettivo,
            iva_percentuale,
            iva_importo,
            totale,
        ),
    )
    conn.commit()
    conn.close()


def get_intervento(intervento_id):
    conn = get_connection()
    intervento = conn.execute(
        """
        SELECT
            interventi.id,
            interventi.data,
            clienti.ragione_sociale AS cliente,
            interventi.note,
            interventi.km,
            interventi.gasolio,
            interventi.spese_albergo_ristorante,
            interventi.costo_servizio,
            interventi.iva_percentuale
        FROM interventi
        JOIN clienti ON clienti.id = interventi.cliente_id
        WHERE interventi.id = ?
        """,
        (intervento_id,),
    ).fetchone()
    conn.close()
    return intervento


def update_intervento(
    intervento_id,
    data,
    cliente_nome,
    note,
    km,
    gasolio,
    spese_albergo_ristorante,
    costo_servizio,
    iva_percentuale,
):
    cliente_id = add_cliente(cliente_nome)
    corrispettivo = round(
        gasolio + spese_albergo_ristorante + costo_servizio,
        2,
    )
    iva_importo = round(corrispettivo * iva_percentuale / 100, 2)
    totale = round(corrispettivo + iva_importo, 2)

    conn = get_connection()
    conn.execute(
        """
        UPDATE interventi
        SET
            data = ?,
            cliente_id = ?,
            note = ?,
            km = ?,
            gasolio = ?,
            spese_albergo_ristorante = ?,
            costo_servizio = ?,
            corrispettivo = ?,
            iva_percentuale = ?,
            iva_importo = ?,
            totale = ?
        WHERE id = ?
        """,
        (
            data,
            cliente_id,
            note.strip(),
            km,
            gasolio,
            spese_albergo_ristorante,
            costo_servizio,
            corrispettivo,
            iva_percentuale,
            iva_importo,
            totale,
            intervento_id,
        ),
    )
    conn.commit()
    conn.close()


def list_interventi():
    conn = get_connection()
    interventi = conn.execute(
        """
        SELECT
            interventi.id,
            interventi.data,
            clienti.ragione_sociale AS cliente,
            interventi.note,
            interventi.km,
            interventi.gasolio,
            interventi.spese_albergo_ristorante,
            interventi.costo_servizio,
            ROUND(
                interventi.gasolio
                + interventi.spese_albergo_ristorante
                + interventi.costo_servizio,
                2
            ) AS corrispettivo,
            interventi.iva_percentuale,
            ROUND(
                (
                    interventi.gasolio
                    + interventi.spese_albergo_ristorante
                    + interventi.costo_servizio
                ) * interventi.iva_percentuale / 100,
                2
            ) AS iva_importo,
            ROUND(
                (
                    interventi.gasolio
                    + interventi.spese_albergo_ristorante
                    + interventi.costo_servizio
                ) * (1 + interventi.iva_percentuale / 100),
                2
            ) AS totale
        FROM interventi
        JOIN clienti ON clienti.id = interventi.cliente_id
        ORDER BY interventi.data DESC, interventi.id DESC
        """
    ).fetchall()
    conn.close()
    return interventi


def delete_intervento(intervento_id):
    conn = get_connection()
    conn.execute("DELETE FROM interventi WHERE id = ?", (intervento_id,))
    conn.commit()
    conn.close()


def get_totals():
    conn = get_connection()
    totals = conn.execute(
        """
        SELECT
            COUNT(*) AS interventi,
            COALESCE(SUM(km), 0) AS km,
            COALESCE(SUM(gasolio), 0) AS gasolio,
            COALESCE(SUM(spese_albergo_ristorante), 0) AS spese,
            COALESCE(SUM(costo_servizio), 0) AS costo_servizio,
            COALESCE(
                SUM(gasolio + spese_albergo_ristorante + costo_servizio),
                0
            ) AS corrispettivo,
            COALESCE(
                SUM(
                    (gasolio + spese_albergo_ristorante + costo_servizio)
                    * iva_percentuale / 100
                ),
                0
            ) AS iva,
            COALESCE(
                SUM(
                    (gasolio + spese_albergo_ristorante + costo_servizio)
                    * (1 + iva_percentuale / 100)
                ),
                0
            ) AS totale
        FROM interventi
        """
    ).fetchone()
    conn.close()
    return totals


def _build_report_filters(data_da=None, data_a=None, cliente_id=None):
    filters = []
    params = []

    if data_da:
        filters.append("interventi.data >= ?")
        params.append(data_da)
    if data_a:
        filters.append("interventi.data <= ?")
        params.append(data_a)
    if cliente_id:
        filters.append("interventi.cliente_id = ?")
        params.append(cliente_id)

    if not filters:
        return "", params

    return "WHERE " + " AND ".join(filters), params


def get_report_mensile(data_da=None, data_a=None, cliente_id=None):
    where_sql, params = _build_report_filters(data_da, data_a, cliente_id)
    conn = get_connection()
    report = conn.execute(
        f"""
        SELECT
            substr(data, 1, 7) AS mese,
            COUNT(*) AS interventi,
            COALESCE(SUM(km), 0) AS km,
            COALESCE(SUM(gasolio), 0) AS gasolio,
            COALESCE(SUM(spese_albergo_ristorante), 0) AS spese,
            COALESCE(SUM(costo_servizio), 0) AS costo_servizio,
            COALESCE(
                SUM(gasolio + spese_albergo_ristorante + costo_servizio),
                0
            ) AS corrispettivo,
            COALESCE(
                SUM(
                    (gasolio + spese_albergo_ristorante + costo_servizio)
                    * iva_percentuale / 100
                ),
                0
            ) AS iva,
            COALESCE(
                SUM(
                    (gasolio + spese_albergo_ristorante + costo_servizio)
                    * (1 + iva_percentuale / 100)
                ),
                0
            ) AS totale
        FROM interventi
        {where_sql}
        GROUP BY mese
        ORDER BY mese DESC
        """,
        params,
    ).fetchall()
    conn.close()
    return report


def get_report_totals(data_da=None, data_a=None, cliente_id=None):
    where_sql, params = _build_report_filters(data_da, data_a, cliente_id)
    conn = get_connection()
    totals = conn.execute(
        f"""
        SELECT
            COUNT(*) AS interventi,
            COALESCE(SUM(km), 0) AS km,
            COALESCE(SUM(gasolio), 0) AS gasolio,
            COALESCE(SUM(spese_albergo_ristorante), 0) AS spese,
            COALESCE(SUM(costo_servizio), 0) AS costo_servizio,
            COALESCE(
                SUM(gasolio + spese_albergo_ristorante + costo_servizio),
                0
            ) AS corrispettivo,
            COALESCE(
                SUM(
                    (gasolio + spese_albergo_ristorante + costo_servizio)
                    * iva_percentuale / 100
                ),
                0
            ) AS iva,
            COALESCE(
                SUM(
                    (gasolio + spese_albergo_ristorante + costo_servizio)
                    * (1 + iva_percentuale / 100)
                ),
                0
            ) AS totale
        FROM interventi
        {where_sql}
        """,
        params,
    ).fetchone()
    conn.close()
    return totals


def get_report_dettaglio(data_da=None, data_a=None, cliente_id=None):
    where_sql, params = _build_report_filters(data_da, data_a, cliente_id)
    conn = get_connection()
    dettaglio = conn.execute(
        f"""
        SELECT
            interventi.data,
            clienti.ragione_sociale AS cliente,
            interventi.note,
            interventi.km,
            interventi.gasolio,
            interventi.spese_albergo_ristorante,
            interventi.costo_servizio,
            ROUND(
                interventi.gasolio
                + interventi.spese_albergo_ristorante
                + interventi.costo_servizio,
                2
            ) AS corrispettivo,
            interventi.iva_percentuale,
            ROUND(
                (
                    interventi.gasolio
                    + interventi.spese_albergo_ristorante
                    + interventi.costo_servizio
                ) * interventi.iva_percentuale / 100,
                2
            ) AS iva,
            ROUND(
                (
                    interventi.gasolio
                    + interventi.spese_albergo_ristorante
                    + interventi.costo_servizio
                ) * (1 + interventi.iva_percentuale / 100),
                2
            ) AS totale
        FROM interventi
        JOIN clienti ON clienti.id = interventi.cliente_id
        {where_sql}
        ORDER BY interventi.data DESC, clienti.ragione_sociale, interventi.id DESC
        """,
        params,
    ).fetchall()
    conn.close()
    return dettaglio