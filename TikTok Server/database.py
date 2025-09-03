import mysql.connector
from mysql.connector import pooling
from datetime import date
import json
import settings
from contextlib import contextmanager
import logging

current_date = date.today()
connection_pool = None

@contextmanager
def get_cursor(commit=False):
    """A context manager for handling database connections and cursors."""
    connection_object = connection_pool.get_connection()
    cursor = connection_object.cursor()
    cursor.execute("USE tiktokdb;")
    try:
        yield cursor
        if commit:
            connection_object.commit()
    except Exception:
        logging.error("Error in database transaction, rolling back.", exc_info=True)
        connection_object.rollback()
        raise
    finally:
        cursor.close()
        connection_object.close()

def startDatabase():
    beginDatabaseConnection()
    initDatabase()

def initDatabase():
    with get_cursor(commit=True) as cursor:
        logging.info("Initializing database...")
        cursor.execute("SET sql_notes = 0; ")
        cursor.execute("CREATE SCHEMA IF NOT EXISTS `tiktokdb` ;")
        cursor.execute("SET sql_notes = 0;")
        cursor.execute("set global max_allowed_packet=67108864;")
        cursor.execute("create table IF NOT EXISTS clip_bin (clip_num int NOT NULL AUTO_INCREMENT, PRIMARY KEY (clip_num), clip_id varchar(100), date varchar(40), status varchar(100),  clipwrapper BLOB, filter_name varchar(70));")
        cursor.execute("create table IF NOT EXISTS filters (num int NOT NULL AUTO_INCREMENT, PRIMARY KEY (num), name varchar(70), filterwrapper BLOB);")

        # Add clip_data column if it doesn't exist
        cursor.execute("SELECT COUNT(*) FROM information_schema.columns WHERE table_schema = 'tiktokdb' AND table_name = 'clip_bin' AND column_name = 'clip_data'")
        if cursor.fetchone()[0] == 0:
            logging.info("Adding clip_data column to clip_bin table.")
            cursor.execute("ALTER TABLE clip_bin ADD COLUMN clip_data JSON;")

        # Add filter_data column if it doesn't exist
        cursor.execute("SELECT COUNT(*) FROM information_schema.columns WHERE table_schema = 'tiktokdb' AND table_name = 'filters' AND column_name = 'filter_data'")
        if cursor.fetchone()[0] == 0:
            logging.info("Adding filter_data column to filters table.")
            cursor.execute("ALTER TABLE filters ADD COLUMN filter_data JSON;")

        cursor.execute("SET sql_notes = 1; ")
        logging.info("Database initialized.")

def beginDatabaseConnection():
    global connection_pool
    connection_pool = pooling.MySQLConnectionPool(
    pool_size=32,
        pool_reset_session=True,
      host=settings.databasehost,
      user=settings.databaseuser,
      passwd=settings.databasepassword,
    )
    logging.info("Started database connection pool.")


def addFoundClip(tiktokclip, filterName):
    with get_cursor(commit=True) as cursor:
        id = tiktokclip['id']
        clip_data = json.dumps(tiktokclip)
        query = "INSERT INTO clip_bin(clip_id, date, filter_name, status, clip_data) VALUES(%s, %s, %s, 'FOUND', %s);"
        args = (id, current_date, filterName, clip_data)
        cursor.execute(query, args)

def getFoundClips(filter, limit):
    with get_cursor() as cursor:
        query = "select clip_data FROM clip_bin WHERE filter_name = %s and status = 'FOUND' LIMIT %s;"
        args = (filter,limit)
        cursor.execute(query, args)
        result = cursor.fetchall()
        results = []
        for res in result:
            results.append(json.loads(res[0]))
        return results

def addFilter(filter_name, filterobject):
    with get_cursor(commit=True) as cursor:
        query = "INSERT INTO filters(`name`, `filter_data`) VALUES(%s, %s);"
        filter_data = json.dumps(filterobject)
        args = (filter_name, filter_data)
        cursor.execute(query, args)

def getAllSavedFilters():
    with get_cursor() as cursor:
        query = "SELECT name, filter_data FROM filters;"
        cursor.execute(query)
        result = cursor.fetchall()
        results = []
        for res in result:
            results.append([res[0], json.loads(res[1])])
        return results

def getSavedFilterByName(filterName):
    with get_cursor() as cursor:
        query = "SELECT filter_data FROM filters WHERE name = %s;"
        args = (filterName,)
        cursor.execute(query, args)
        result = cursor.fetchall()
        return json.loads(result[0][0])

def getFilterNames():
    with get_cursor() as cursor:
        query = "SELECT name FROM filters;"
        cursor.execute(query)
        result = cursor.fetchall()
        results = []
        for res in result:
            results.append(res[0])
        return results

def getFilterClipCount(filter):
    with get_cursor() as cursor:
        query = "SELECT COUNT(*) FROM clip_bin WHERE filter_name = %s"
        args = (filter,)
        cursor.execute(query, args)
        result = cursor.fetchall()
        results = []
        for res in result:
            results.append(res)
        return results

def getFilterClipCountByStatus(filter,status):
    with get_cursor() as cursor:
        query = "SELECT COUNT(*) FROM clip_bin WHERE filter_name = %s and status = %s"
        args = (filter,status)
        cursor.execute(query, args)
        result = cursor.fetchall()
        results = []
        for res in result:
            results.append(res)
        return results

def getFilterClipsByStatusLimit(filterName, status, limit):
    with get_cursor() as cursor:
        query = "SELECT clip_data FROM clip_bin WHERE filter_name = %s and status = %s LIMIT %s;"
        args = (filterName,status, limit)
        cursor.execute(query, args)
        result = cursor.fetchall()
        results = []
        for res in result:
            results.append(json.loads(res[0]))
        return results

def geClipsByStatusWithoutIds(filterName, status, limit, idlist):
    if not idlist:
        return []
    with get_cursor() as cursor:
        format_strings = ','.join(["%s"] * len(idlist))
        query = f"SELECT clip_data FROM clip_bin WHERE filter_name = %s and status = %s" \
                f" and clip_id not in ({format_strings})" \
                f" LIMIT {int(limit)};"
        args = (filterName, status) + tuple(idlist)
        cursor.execute(query, args)
        result = cursor.fetchall()
        results = []
        for res in result:
            results.append(json.loads(res[0]))
        return results

def getClipById(id):
    with get_cursor() as cursor:
        query = "SELECT clip_data FROM clip_bin WHERE clip_id = %s;"
        args = (id, )
        cursor.execute(query, args)
        result = cursor.fetchall()
        if result:
            return json.loads(result[0][0])
        return None

def getClipsByStatus(status):
    with get_cursor() as cursor:
        query = "SELECT clip_data FROM clip_bin WHERE status = %s;"
        args = (status, )
        cursor.execute(query, args)
        result = cursor.fetchall()
        results = []
        for res in result:
            results.append(json.loads(res[0]))
        return results

def getFilterClipsByStatus(filterName, status):
    with get_cursor() as cursor:
        query = "SELECT clip_data FROM clip_bin WHERE status = %s and filter_name=%s;"
        args = (status, filterName)
        cursor.execute(query, args)
        result = cursor.fetchall()
        results = []
        for res in result:
            results.append(json.loads(res[0]))
        return results

def getAllSavedClipIDs():
    with get_cursor() as cursor:
        query = "SELECT clip_id FROM clip_bin;"
        cursor.execute(query)
        result = cursor.fetchall()
        results = []
        for res in result:
            results.append(res)
        return results

def updateStatus(clip_id, status):
    with get_cursor(commit=True) as cursor:
        query = "UPDATE clip_bin SET status = %s WHERE clip_id = %s;"
        args = (status, clip_id)
        cursor.execute(query, args)

def updateStatusWithClip(clip_id, status, clip):
    with get_cursor(commit=True) as cursor:
        query = "UPDATE clip_bin SET status = %s, clip_data = %s WHERE clip_id = %s;"
        clip_data = json.dumps(clip)
        args = (status, clip_data, clip_id)
        cursor.execute(query, args)
