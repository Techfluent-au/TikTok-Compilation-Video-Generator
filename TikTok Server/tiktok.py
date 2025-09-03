import database
import scriptwrapper
from TikTokAPI import TikTokAPI
import traceback, sys
import settings
from time import sleep
from pymediainfo import MediaInfo
import logging

cookie = {
  "s_v_web_id": settings.s_v_web_id,
  "tt_webid": settings.tt_webid
}

api = TikTokAPI(cookie=cookie)

forceStop = False



def getAllClips(filter, amount, window):
    global all_clips_found, forceStop
    # format the saved_ids by taking it out of tuple form

    bad_ids = []

    for id in database.getAllSavedClipIDs():
        bad_ids.append(id[0])

    clips = []

    filterName = filter[0]
    filterObjectData = filter[1]

    logging.info(f"Looking for all clips for filter {filterName}")


    oldIds = []

    def attemptAddScripts(results, typeofrequest):
        try:
            newIds = []
            amountJustAdded = 0
            parseType = "itemList" if typeofrequest == "Hashtag" else "items"
            for i, tiktok in enumerate(results[parseType]):
                videoURL = None
                author = None
                vidId = None
                createTime = None
                text = None
                diggCount = None
                shareCount = None
                playCount = None
                commentCount = None
                duration = None
                hashtags = None

                try:
                    videoURL = tiktok["video"]["downloadAddr"]
                    author = tiktok["music"]["authorName"]
                    vidId = tiktok["id"]
                    createTime = tiktok["createTime"]
                    text = tiktok["desc"]
                    diggCount = tiktok["stats"]["diggCount"]
                    shareCount = tiktok["stats"]["shareCount"]
                    playCount = tiktok["stats"]["playCount"]
                    commentCount = tiktok["stats"]["commentCount"]
                    duration = tiktok["video"]["duration"]
                except Exception as e:
                    logging.warning("Error parsing data for a tiktok, skipping.")
                    continue

                newIds.append(vidId)

                if vidId in bad_ids:
                    continue

                if vidId in [newclip['id'] for newclip in clips]:
                    continue

                if filterObjectData['likeCount'] is not None:
                    if diggCount < filterObjectData['likeCount']:
                        bad_ids.append(vidId)
                        continue

                if filterObjectData['shareCount'] is not None:
                    if shareCount < filterObjectData['shareCount']:
                        bad_ids.append(vidId)
                        continue

                if filterObjectData['playCount'] is not None:
                    if playCount < filterObjectData['playCount']:
                        bad_ids.append(vidId)
                        continue

                if filterObjectData['commentCount'] is not None:
                    if commentCount < filterObjectData['commentCount']:
                        bad_ids.append(vidId)
                        continue

                tiktok_clip = {
                    "id": vidId,
                    "url": videoURL,
                    "author_name": author,
                    "audio": 1,
                    "isUsed": False,
                    "mp4": f"{author}-{vidId}",
                    "isIntro": False,
                    "vid_duration": None,
                    "createTime": createTime,
                    "text": text,
                    "diggCount": diggCount,
                    "shareCount": shareCount,
                    "playCount": playCount,
                    "commentCount": commentCount,
                    "estDuration": duration,
                }
                clips.append(tiktok_clip)
                amountJustAdded += 1

            return newIds
        except Exception:
            logging.error("Error occurred parsing results: %s", results, exc_info=True)
            return None

    searchAmount = amount

    while True:
        try:
            new_ids = []

            if filterObjectData['searchType'] == "Hashtag":
                hashtags = filterObjectData['inputText']
                count = int(searchAmount / len(hashtags))
                for hashtag in hashtags:
                    logging.info("Looking for %s clips for hashtag %s", count, hashtag)
                    results = api.getVideosByHashTag(hashtag, count)

                    new = attemptAddScripts(results, "Trending")
                    if new is None:
                        break
                    new_ids.append(new)

            elif filterObjectData['searchType'] == "Author":
                authors = filterObjectData['inputText']
                count = int(searchAmount / len(authors))


                for author in authors:
                    logging.info("Looking for %s clips for author %s", count, author)
                    results = api.getVideosByUserName(author, count)

                    new = attemptAddScripts(results, "Trending")
                    if new is None:
                        break
                    new_ids.append(new)
            elif filterObjectData['searchType'] == "Trending":
                logging.info("Looking for %s trending clips", searchAmount)

                results = api.getTrending(searchAmount)


                new = attemptAddScripts(results, "Trending")
                if new is None:
                    break
                new_ids.append(new)

            if new_ids == oldIds:
                logging.info("Found exactly the same ids in two consecutive searches. Terminating search process")
                break

            oldIds = new_ids


            logging.info(f"{len(clips)} unique {filterName} clips found")


            if len(clips) >= amount:
                logging.info("Found enough clips.")
                break
            else:
                searchAmount *= 2


            if forceStop:
                logging.info("Forced Stop Finding Process")
                forceStop = False
                break
        except Exception as e:
            logging.error("Exception occurred downloading, waiting and retrying.", exc_info=True)
            sleep(5)

    logging.info(f"Found {len(clips)} unique clips")
    for clip in clips:
        database.addFoundClip(clip, filterName)

    logging.info("DONE!")
    return clips



def autoDownloadClips(filterName, clips, window):
    global forceStop
    logging.info('Downloading clips...')
    for i, clip in enumerate(clips):
        logging.info("Downloading Clip %s/%s", i + 1, len(clips))
        try:
            api.downloadVideoById(clip['id'], f"{settings.vid_filepath}/{clip['author_name']}-{clip['id']}.mp4")

            media_info = MediaInfo.parse(f"{settings.vid_filepath}/{clip['author_name']}-{clip['id']}.mp4")
            duration = media_info.tracks[0].duration
            clip['vid_duration'] = float(duration) / 1000
            database.updateStatusWithClip(clip['id'], "DOWNLOADED", clip)
        except Exception as e:
            logging.error("Error downloading clip %s", clip['id'], exc_info=True)
            database.updateStatusWithClip(clip['id'], "BAD", clip)

        window.update_log_downloaded_clip.emit(i + 1)
        if forceStop:
            logging.info("Forced Stop Downloading Process")
            forceStop = False
            break
