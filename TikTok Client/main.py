from PyQt5 import QtWidgets
from threading import Thread
import settings
import clientUI
import os
import client
import sys
import logging
import logging_config

current_path = os.path.dirname(os.path.realpath(__file__))
script = None
menu = None
class App():
    def __init__(self):
        global menu
        app = QtWidgets.QApplication(sys.argv)
        app.processEvents()

        login = clientUI.LoginWindow()
        login.show()


        Thread(target=client.VideoGeneratorRenderStatus).start()

        sys.exit(app.exec_())

def init():
    app = App()



sys._excepthook = sys.excepthook
def exception_hook(exctype, value, traceback):
    logging.error("Unhandled exception:", exc_info=(exctype, value, traceback))
    sys._excepthook(exctype, value, traceback)
    sys.exit(1)
sys.excepthook = exception_hook


def getFileNames(file_path):
    files = [os.path.splitext(filename)[0] for filename in os.listdir(file_path)]
    return files



def deleteAllFilesInPath(path):
    for file in os.listdir(path):
        file_path = os.path.join(path, file)
        try:
            if os.path.isfile(file_path):
                os.unlink(file_path)
        except Exception as e:
            logging.error("Error deleting file %s: %s", file_path, e)

if __name__ == "__main__":
    logging_config.setup_logging()
    current_directory = os.path.dirname(os.path.realpath(__file__))
    os.chdir(current_directory)
    logging.info("Changed directory to %s", current_directory)

    settings.generateConfigFile()
    if not os.path.exists("TempClips"):
        os.mkdir("TempClips")
        os.mkdir("FirstClips")
        os.mkdir("Intros")
        os.mkdir("Outros")
        os.mkdir("Finished Videos")
        os.mkdir("Intervals")
        os.mkdir("Save Data")
        logging.info("Created temporary directories.")


    else:
        deleteAllFilesInPath("TempClips")
        logging.info("Cleaned temporary directories.")

    client.requestGames()
    init()
