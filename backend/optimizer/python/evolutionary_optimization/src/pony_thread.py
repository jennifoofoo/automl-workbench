import threading
from ponyge import mane

class PonyThread(threading.Thread):
    def __init__(self):
        threading.Thread.__init__(self)

    def run(self):
        return mane()