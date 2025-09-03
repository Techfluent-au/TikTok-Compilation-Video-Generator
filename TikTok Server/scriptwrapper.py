import subprocess
import os
import math
import datetime
import json
import database
import random
import settings
import logging
current_path = os.path.dirname(os.path.realpath(__file__))


def reformatPartialJson(videojson):
    final_clips = []

    clips = videojson["clips"]
    name = videojson["name"]

    intervalClip = None
    outroClip = None
    for clip in clips:
        id = clip["id"]

        isUpload = clip["isUpload"]
        isIntro = clip["isIntro"]
        isOutro = clip["isOutro"]
        uploadMp4 = clip["mp4"]
        used = clip["keep"]
        isInterval = clip["isInterval"]



        if not used:
            mp4path = "%s/%s.mp4" % (settings.vid_filepath, uploadMp4)
            logging.info("Clip %s is not used, deleting", mp4path)
            os.remove(mp4path)

        if not isUpload:
            oldwrapper = database.getClipById(id)
            database.updateStatus(id, "USED")
            clip["author_name"] = oldwrapper["author_name"]
            final_clips.append(clip)
        else:
            streamer_name = ""
            title = ""

            if not isIntro:
                name = len(uploadMp4.split("/"))
                new_name = (uploadMp4.split("/")[name-1]).replace(".mp4", "")

                channel_url = f"https://www.twitch.tv/{new_name}"
                streamer_name = new_name

            clip["author_name"] = streamer_name
            clip["title"] = title

            if isOutro:
                clip["author_name"] = ""
                outroClip = clip
                continue

            final_clips.append(clip)
        if isInterval:
            clip["author_name"] = ""
            intervalClip = clip
        if not isUpload and intervalClip is not None and not isIntro and used and not isOutro:
            final_clips.append(intervalClip)

    if outroClip is not None:
        final_clips.append(outroClip)

    videojson["clips"] = final_clips
    videojson["name"] = name
    return videojson


def createTwitchVideoFromJSON(videojson):
    final_clips = []

    clips = videojson["clips"]


    for clip in clips:
        logging.info("Processing clip: %s", clip)
        id = clip["id"]
        audio = clip["audio"]
        used = clip["keep"]

        isUpload = clip["isUpload"]
        isIntro = clip["isIntro"]
        uploadMp4 = clip["mp4"]
        uploadDuration = clip["duration"]

        if not isUpload:
            oldwrapper = database.getClipById(id)
            oldwrapper["audio"] = audio
            oldwrapper["isUsed"] = used

            final_clips.append(oldwrapper)
            database.updateStatus(id, "USED")
        else:
            id = "na"
            url = "na"
            streamer_name = "na"
            title = "na"
            channel_url = "na"

            if not isIntro:
                name = len(uploadMp4.split("/"))
                new_name = (uploadMp4.split("/")[name-1]).replace(".mp4", "")

                channel_url = f"https://www.twitch.tv/{new_name}"
                streamer_name = new_name

            wrapper = {
                "id": id,
                "url": url,
                "author_name": streamer_name,
                "audio": audio,
                "isUsed": used,
                "mp4": uploadMp4,
                "isIntro": isIntro,
                "vid_duration": uploadDuration,
                "createTime": 0,
                "text": title,
                "diggCount": 0,
                "shareCount": 0,
                "playCount": 0,
                "commentCount": 0,
                "estDuration": 0,
            }
            final_clips.append(wrapper)

    video = TikTokVideo(final_clips)
    return video


def saveTwitchVideo(video):
    # NOTE: This still uses pickle. The saved video object will now contain
    # dictionaries instead of ClipWrapper objects. This may need to be
    # addressed in the future if these .save files are used.
    random_name = str(random.randint(0, 100000))
    logging.info('Saving video data to VideoData/vid%s.save', random_name)
    with open(f'VideoData/vid{random_name}.save', 'wb') as pickle_file:
        import pickle
        pickle.dump(video, pickle_file)



class TikTokVideo():
    def __init__(self, clips):
        self.clips = clips


class ClipWrapper():

    def __init__(self, id, url, author_name, createTime, text, diggCount, shareCount, playCount, commentCount, duration):
        self.id = id
        self.url = url
        self.author_name = author_name
        self.audio = 1
        self.isUsed = False
        self.mp4 = "%s-%s" % (author_name, id)
        self.isIntro = False
        self.vid_duration = None
        self.createTime = createTime
        self.text = text
        self.diggCount = diggCount
        self.shareCount = shareCount
        self.playCount = playCount
        self.commentCount = commentCount
        self.estDuration = duration


class ScriptWrapper():
    def __init__(self, script):
        self.rawScript = script
        self.scriptMap = []
        self.setupScriptMap()


    def addClipAtStart(self, clip):
        self.rawScript = [clip] + self.rawScript
        self.scriptMap = [True] + self.scriptMap


    def addScriptWrapper(self, scriptwrapper):
        self.rawScript = self.rawScript + scriptwrapper.rawScript
        self.scriptMap = self.scriptMap + scriptwrapper.scriptMap


    def moveDown(self, i):
        if i > 0:
            copy1 = self.scriptMap[i-1]
            copy2 = self.rawScript[i-1]

            self.scriptMap[i-1] = self.scriptMap[i]
            self.rawScript[i-1] = self.rawScript[i]

            self.scriptMap[i] = copy1
            self.rawScript[i] = copy2
        else:
            logging.warning("already at bottom!")

    def moveUp(self, i):
        if i < len(self.scriptMap) - 1:
            copy1 = self.scriptMap[i+1]
            copy2 = self.rawScript[i+1]

            self.scriptMap[i+1] = self.scriptMap[i]
            self.rawScript[i+1] = self.rawScript[i]

            self.scriptMap[i] = copy1
            self.rawScript[i] = copy2
        else:
            logging.warning("already at top!")

    def setupScriptMap(self):
        for mainComment in self.rawScript:
            line = False
            self.scriptMap.append(line)


    def keep(self, mainCommentIndex):
        self.scriptMap[mainCommentIndex] = True

    def skip(self, mainCommentIndex):
        self.scriptMap[mainCommentIndex] = False

    def setCommentStart(self, x, start):
        self.rawScript[x]["start_cut"] = start

    def setCommentEnd(self, x, end):
        self.rawScript[x]["end_cut"] = end

    def getCommentData(self, x, y):
        return self.rawScript[x][y]

    def getCommentAmount(self):
        return len(self.scriptMap)

    def getEditedCommentThreadsAmount(self):
        return len([commentThread for commentThread in self.scriptMap if commentThread[0] is True])

    def getEditedCommentAmount(self):
        commentThreads = ([commentThread for commentThread in self.scriptMap])
        count = 0
        for commentThread in commentThreads:
            for comment in commentThread:
                if comment is True:
                    count += 1
        return count

    def getEditedWordCount(self):
        commentThreads = ([commentThread for commentThread in self.scriptMap])
        word_count = 0
        for x, commentThread in enumerate(commentThreads):
            for y, comment in enumerate(commentThread):
                if comment is True:
                    word_count += len(self.rawScript[x][y]["text"].split(" "))
        return word_count

    def getEditedCharacterCount(self):
        commentThreads = ([commentThread for commentThread in self.scriptMap])
        word_count = 0
        for x, commentThread in enumerate(commentThreads):
            for y, comment in enumerate(commentThread):
                if comment is True:
                    word_count += len(self.rawScript[x][y]["text"])
        return word_count


    def getCommentInformation(self, x):
        return self.rawScript[x]


    def getKeptClips(self):
        final_script = []
        for i, clip in enumerate(self.scriptMap):
            if clip:
                final_script.append(self.rawScript[i])
        return final_script


class Filter():
    def __init__(self, searchType, inputText, likeCount, shareCount, playCount, commentCount):

        # trending author hashtags
        self.searchType = searchType

        # string or list
        self.inputText = inputText

        self.likeCount = likeCount
        self.shareCount = shareCount
        self.playCount = playCount
        self.commentCount = commentCount
