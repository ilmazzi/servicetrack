import sys
import sqlite3
import os
import shutil
from calendar import monthrange
from datetime import date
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
        CREATE TABLE IF NOT EXISTS aziende (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ragione_sociale TEXT NOT NULL UNIQUE
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS clienti (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ragione_sociale TEXT NOT NULL UNIQUE
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS liste (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            azienda_id INTEGER NOT NULL,
            nome TEXT NOT NULL,
            detrazione REAL DEFAULT 0,
            created_at TEXT NOT NULL,
            FOREIGN KEY (azienda_id) REFERENCES aziende(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS interventi (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            data TEXT NOT NULL,
            cliente_id INTEGER NOT NULL,
            azienda_id INTEGER,
            lista_id INTEGER,
            note TEXT,
            km REAL DEFAULT 0,
            gasolio REAL DEFAULT 0,
            spese_albergo_ristorante REAL DEFAULT 0,
            costo_servizio REAL DEFAULT 0,
            corrispettivo REAL DEFAULT 0,
            iva_percentuale REAL DEFAULT 22,
            iva_importo REAL DEFAULT 0,
            totale REAL DEFAULT 0,
            FOREIGN KEY (cliente_id) REFERENCES clienti(id),
            FOREIGN KEY (azienda_id) REFERENCES aziende(id),
            FOREIGN KEY (lista_id) REFERENCES liste(id)
        )
    """)
    _ensure_column(cursor, "interventi", "azienda_id", "INTEGER")
    _ensure_column(cursor, "interventi", "lista_id", "INTEGER")
    _migrate_orphan_interventi(conn)

    conn.commit()
    conn.close()


def _ensure_column(cursor, table, column, definition):
    columns = [row[1] for row in cursor.execute(f"PRAGMA table_info({table})")]
    if column not in columns:
        cursor.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def _migrate_orphan_interventi(conn):
    cursor = conn.cursor()
    orphans = cursor.execute(
        """
        SELECT id, azienda_id
        FROM interventi
        WHERE lista_id IS NULL
        """
    ).fetchall()
    if not orphans:
        return

    groups = {}
    for row in orphans:
        groups.setdefault(row["azienda_id"], []).append(row["id"])

    today = date.today().isoformat()
    for azienda_id, intervento_ids in groups.items():
        if azienda_id is None:
            cursor.execute(
                "INSERT OR IGNORE INTO aziende (ragione_sociale) VALUES (?)",
                ("Da assegnare",),
            )
            azienda_id = cursor.execute(
                "SELECT id FROM aziende WHERE ragione_sociale = ?",
                ("Da assegnare",),
            ).fetchone()["id"]
            cursor.execute(
                f"UPDATE interventi SET azienda_id = ? WHERE id IN ({','.join('?' * len(intervento_ids))})",
                [azienda_id, *intervento_ids],
            )

        cursor.execute(
            """
            INSERT INTO liste (azienda_id, nome, detrazione, created_at)
            VALUES (?, ?, 0, ?)
            """,
            (azienda_id, "Lista importata", today),
        )
        lista_id = cursor.lastrowid
        cursor.executemany(
            "UPDATE interventi SET lista_id = ? WHERE id = ?",
            [(lista_id, intervento_id) for intervento_id in intervento_ids],
        )


def add_lista(azienda_nome, nome=""):
    azienda_id = add_azienda(azienda_nome)
    titolo = nome.strip() or f"Lista {date.today().strftime('%d/%m/%Y')}"
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO liste (azienda_id, nome, detrazione, created_at)
        VALUES (?, ?, 0, ?)
        """,
        (azienda_id, titolo, date.today().isoformat()),
    )
    lista_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return lista_id


def get_lista(lista_id):
    conn = get_connection()
    lista = conn.execute(
        """
        SELECT
            liste.id,
            liste.azienda_id,
            liste.nome,
            liste.detrazione,
            liste.created_at,
            aziende.ragione_sociale AS azienda
        FROM liste
        JOIN aziende ON aziende.id = liste.azienda_id
        WHERE liste.id = ?
        """,
        (lista_id,),
    ).fetchone()
    conn.close()
    return lista


def list_liste(azienda_id=None):
    filters = []
    params = []
    if azienda_id:
        filters.append("liste.azienda_id = ?")
        params.append(azienda_id)
    where_sql = ("WHERE " + " AND ".join(filters)) if filters else ""

    conn = get_connection()
    liste = conn.execute(
        f"""
        SELECT
            liste.id,
            liste.nome,
            liste.detrazione,
            liste.created_at,
            liste.azienda_id,
            aziende.ragione_sociale AS azienda,
            COUNT(interventi.id) AS interventi,
            MIN(interventi.data) AS data_da,
            MAX(interventi.data) AS data_a,
            COALESCE(
                SUM(
                    (interventi.gasolio
                    + interventi.spese_albergo_ristorante
                    + interventi.costo_servizio)
                    * (1 + interventi.iva_percentuale / 100)
                ),
                0
            ) AS totale
        FROM liste
        JOIN aziende ON aziende.id = liste.azienda_id
        LEFT JOIN interventi ON interventi.lista_id = liste.id
        {where_sql}
        GROUP BY liste.id
        ORDER BY liste.created_at DESC, liste.id DESC
        """,
        params,
    ).fetchall()
    conn.close()
    return liste


def update_lista(lista_id, nome=None, detrazione=None, azienda_nome=None):
    lista = get_lista(lista_id)
    if lista is None:
        raise ValueError("Lista non trovata.")

    titolo = lista["nome"] if nome is None else nome.strip()
    if not titolo:
        raise ValueError("Il nome della lista e' obbligatorio.")
    importo = lista["detrazione"] if detrazione is None else round(float(detrazione), 2)
    azienda_id = lista["azienda_id"]
    if azienda_nome is not None:
        azienda_id = add_azienda(azienda_nome)

    conn = get_connection()
    conn.execute(
        """
        UPDATE liste
        SET nome = ?, detrazione = ?, azienda_id = ?
        WHERE id = ?
        """,
        (titolo, importo, azienda_id, lista_id),
    )
    conn.execute(
        "UPDATE interventi SET azienda_id = ? WHERE lista_id = ?",
        (azienda_id, lista_id),
    )
    conn.commit()
    conn.close()


def delete_lista(lista_id):
    conn = get_connection()
    conn.execute("DELETE FROM interventi WHERE lista_id = ?", (lista_id,))
    conn.execute("DELETE FROM liste WHERE id = ?", (lista_id,))
    conn.commit()
    conn.close()


def add_azienda(ragione_sociale):
    nome = ragione_sociale.strip()
    if not nome:
        raise ValueError("Il nome azienda e' obbligatorio.")

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT OR IGNORE INTO aziende (ragione_sociale) VALUES (?)",
        (nome,),
    )
    cursor.execute("SELECT id FROM aziende WHERE ragione_sociale = ?", (nome,))
    azienda_id = cursor.fetchone()["id"]
    conn.commit()
    conn.close()
    return azienda_id


def list_aziende():
    conn = get_connection()
    aziende = conn.execute(
        "SELECT id, ragione_sociale FROM aziende ORDER BY ragione_sociale"
    ).fetchall()
    conn.close()
    return aziende


def get_ultimo_periodo():
    conn = get_connection()
    row = conn.execute("SELECT MAX(data) AS ultima FROM interventi").fetchone()
    conn.close()

    today = date.today()
    ultima = None
    if row and row["ultima"]:
        try:
            ultima = date.fromisoformat(row["ultima"])
        except ValueError:
            ultima = None

    riferimento = ultima or today
    inizio = riferimento.replace(day=1)
    if (riferimento.year, riferimento.month) == (today.year, today.month):
        fine = today
    else:
        fine = date(
            riferimento.year,
            riferimento.month,
            monthrange(riferimento.year, riferimento.month)[1],
        )
    return inizio.isoformat(), fine.isoformat()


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
    lista_id,
    data,
    cliente_nome,
    note,
    km,
    gasolio,
    spese_albergo_ristorante,
    costo_servizio,
    iva_percentuale,
):
    lista = get_lista(lista_id)
    if lista is None:
        raise ValueError("Lista non trovata.")
    azienda_id = lista["azienda_id"]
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
            lista_id,
            azienda_id,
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
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            data,
            lista_id,
            azienda_id,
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
            interventi.lista_id,
            interventi.data,
            aziende.ragione_sociale AS azienda,
            clienti.ragione_sociale AS cliente,
            interventi.note,
            interventi.km,
            interventi.gasolio,
            interventi.spese_albergo_ristorante,
            interventi.costo_servizio,
            interventi.iva_percentuale
        FROM interventi
        LEFT JOIN aziende ON aziende.id = interventi.azienda_id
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


def list_interventi(
    data_da=None,
    data_a=None,
    azienda_id=None,
    cliente_id=None,
    lista_id=None,
):
    where_sql, params = _build_intervento_filters(
        data_da, data_a, azienda_id, cliente_id, lista_id
    )
    conn = get_connection()
    interventi = conn.execute(
        f"""
        SELECT
            interventi.id,
            interventi.data,
            aziende.ragione_sociale AS azienda,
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
        LEFT JOIN aziende ON aziende.id = interventi.azienda_id
        JOIN clienti ON clienti.id = interventi.cliente_id
        {where_sql}
        ORDER BY interventi.data DESC, interventi.id DESC
        """,
        params,
    ).fetchall()
    conn.close()
    return interventi


def delete_intervento(intervento_id):
    conn = get_connection()
    conn.execute("DELETE FROM interventi WHERE id = ?", (intervento_id,))
    conn.commit()
    conn.close()


def get_totals(data_da=None, data_a=None, azienda_id=None, cliente_id=None, lista_id=None):
    return get_report_totals(data_da, data_a, azienda_id, cliente_id, lista_id)


def _build_intervento_filters(
    data_da=None,
    data_a=None,
    azienda_id=None,
    cliente_id=None,
    lista_id=None,
):
    filters = []
    params = []

    if data_da:
        filters.append("interventi.data >= ?")
        params.append(data_da)
    if data_a:
        filters.append("interventi.data <= ?")
        params.append(data_a)
    if azienda_id:
        filters.append("interventi.azienda_id = ?")
        params.append(azienda_id)
    if cliente_id:
        filters.append("interventi.cliente_id = ?")
        params.append(cliente_id)
    if lista_id:
        filters.append("interventi.lista_id = ?")
        params.append(lista_id)

    if not filters:
        return "", params

    return "WHERE " + " AND ".join(filters), params


def get_report_mensile(
    data_da=None,
    data_a=None,
    azienda_id=None,
    cliente_id=None,
    lista_id=None,
):
    where_sql, params = _build_intervento_filters(
        data_da, data_a, azienda_id, cliente_id, lista_id
    )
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


def get_report_totals(
    data_da=None,
    data_a=None,
    azienda_id=None,
    cliente_id=None,
    lista_id=None,
):
    where_sql, params = _build_intervento_filters(
        data_da, data_a, azienda_id, cliente_id, lista_id
    )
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


def get_report_dettaglio(
    data_da=None,
    data_a=None,
    azienda_id=None,
    cliente_id=None,
    lista_id=None,
):
    where_sql, params = _build_intervento_filters(
        data_da, data_a, azienda_id, cliente_id, lista_id
    )
    conn = get_connection()
    dettaglio = conn.execute(
        f"""
        SELECT
            interventi.data,
            aziende.ragione_sociale AS azienda,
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
        LEFT JOIN aziende ON aziende.id = interventi.azienda_id
        JOIN clienti ON clienti.id = interventi.cliente_id
        {where_sql}
        ORDER BY interventi.data DESC, clienti.ragione_sociale, interventi.id DESC
        """,
        params,
    ).fetchall()
    conn.close()
    return dettaglio