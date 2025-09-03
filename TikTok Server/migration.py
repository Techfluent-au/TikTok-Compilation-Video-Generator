import database
import pickle
import json
import scriptwrapper
from scriptwrapper import Filter

def migrate_clip_bin():
    """
    Migrates the clip_bin table from pickled blobs to JSON.
    """
    print("Migrating clip_bin table...")
    with database.get_cursor(commit=True) as cursor:
        cursor.execute("SELECT clip_num, clipwrapper FROM clip_bin WHERE clipwrapper IS NOT NULL;")
        rows = cursor.fetchall()
        for row in rows:
            clip_num, clipwrapper_blob = row
            try:
                clip_wrapper = pickle.loads(clipwrapper_blob)
                clip_data = {
                    "id": clip_wrapper.id,
                    "url": clip_wrapper.url,
                    "author_name": clip_wrapper.author_name,
                    "audio": clip_wrapper.audio,
                    "isUsed": clip_wrapper.isUsed,
                    "mp4": clip_wrapper.mp4,
                    "isIntro": clip_wrapper.isIntro,
                    "vid_duration": clip_wrapper.vid_duration,
                    "createTime": clip_wrapper.createTime,
                    "text": clip_wrapper.text,
                    "diggCount": clip_wrapper.diggCount,
                    "shareCount": clip_wrapper.shareCount,
                    "playCount": clip_wrapper.playCount,
                    "commentCount": clip_wrapper.commentCount,
                    "estDuration": clip_wrapper.estDuration,
                }
                json_data = json.dumps(clip_data)
                cursor.execute("UPDATE clip_bin SET clip_data = %s WHERE clip_num = %s;", (json_data, clip_num))
            except Exception as e:
                print(f"Could not migrate clip_bin row {clip_num}: {e}")
    print("clip_bin migration complete.")

def migrate_filters():
    """
    Migrates the filters table from pickled blobs to JSON.
    """
    print("Migrating filters table...")
    with database.get_cursor(commit=True) as cursor:
        cursor.execute("SELECT num, filterwrapper FROM filters WHERE filterwrapper IS NOT NULL;")
        rows = cursor.fetchall()
        for row in rows:
            num, filterwrapper_blob = row
            try:
                filter_wrapper = pickle.loads(filterwrapper_blob)
                filter_data = {
                    "searchType": filter_wrapper.searchType,
                    "inputText": filter_wrapper.inputText,
                    "likeCount": filter_wrapper.likeCount,
                    "shareCount": filter_wrapper.shareCount,
                    "playCount": filter_wrapper.playCount,
                    "commentCount": filter_wrapper.commentCount,
                }
                json_data = json.dumps(filter_data)
                cursor.execute("UPDATE filters SET filter_data = %s WHERE num = %s;", (json_data, num))
            except Exception as e:
                print(f"Could not migrate filters row {num}: {e}")
    print("filters migration complete.")

def drop_old_columns():
    """
    Drops the old BLOB columns from the tables.
    """
    print("Dropping old columns...")
    with database.get_cursor(commit=True) as cursor:
        cursor.execute("ALTER TABLE clip_bin DROP COLUMN clipwrapper;")
        cursor.execute("ALTER TABLE filters DROP COLUMN filterwrapper;")
    print("Old columns dropped.")

if __name__ == "__main__":
    # We need to be in the TikTok Server directory for this to work
    import os
    os.chdir(os.path.dirname(os.path.realpath(__file__)))

    import settings
    settings.generateConfigFile()
    database.startDatabase()
    migrate_clip_bin()
    migrate_filters()
    print("Migration complete. You can now update the application code to use the new JSON columns.")
    print("Once the application is updated and verified, you can run this script again with the --drop-old-columns flag to remove the old BLOB columns.")
