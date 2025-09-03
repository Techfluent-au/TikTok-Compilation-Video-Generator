import os
from PyQt5 import QtWidgets
import settings
import sys
import vidgenUI
import server
import vidGen
from threading import Thread
import logging
import logging_config

class App():
    def __init__(self):
        app = QtWidgets.QApplication(sys.argv)
        app.processEvents()
        renderingScreen = vidgenUI.renderingScreen()
        renderingScreen.show()
        Thread(target=vidGen.renderThread, args = (renderingScreen, )).start()
        Thread(target=server.sendThread).start()

        sys.exit(app.exec_())

if __name__ == "__main__":
    logging_config.setup_logging()
    current_directory = os.path.dirname(os.path.realpath(__file__))
    os.chdir(current_directory)
    logging.info("Changed directory to %s", current_directory)

    settings.generateConfigFile()

    if not os.path.exists(settings.temp_path):
        os.mkdir(f"{settings.temp_path}")
        logging.info("Created %s directory", settings.temp_path)

    if not os.path.exists(settings.final_video_path):
        os.mkdir(f"{settings.final_video_path}")
        logging.info("Created %s directory", settings.final_video_path)

    if not os.path.exists(settings.vid_finishedvids):
        os.mkdir(f"{settings.vid_finishedvids}")
        logging.info("Created %s directory", settings.vid_finishedvids)

    if not os.path.exists(settings.backup_path):
        os.mkdir(f"{settings.backup_path}")
        logging.info("Created %s directory", settings.backup_path)

    start = True
    if settings.useMaximumFps and settings.useMinimumFps:
        logging.error("Selected max fps and minimum fps in the config file. Please only set one to true!")
        start = False

    if start:
        vidGen.deleteAllFilesInPath(settings.vid_finishedvids)
        server.init()
        App()
