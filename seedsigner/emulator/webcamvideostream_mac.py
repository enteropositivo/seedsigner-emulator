from threading import Thread
import time

try:
    import cv2
except ImportError:  # opencv-python is optional until the camera is used
    cv2 = None


def _open_capture(index: int):
    return cv2.VideoCapture(index, cv2.CAP_AVFOUNDATION)


class WebcamVideoStream:
    def __init__(self, resolution=(320, 240), framerate=32, format="bgr", **kwargs):
        if cv2 is None:
            raise ImportError("No module named 'cv2'")

        self.resolution = resolution
        self.camera = None
        for index in range(4):
            capture = _open_capture(index)
            if capture is not None and capture.isOpened():
                self.camera = capture
                break
            if capture is not None:
                capture.release()

        if self.camera is None:
            raise RuntimeError("Could not open a webcam")

        self.set_resolution(resolution)

        self.frame = None
        self.should_stop = False
        self.is_stopped = True

    def start(self):
        t = Thread(target=self.update, args=())
        t.daemon = True
        t.start()
        self.is_stopped = False
        return self

    def hasCamera(self):
        return self.camera is not None and self.camera.isOpened()

    def update(self):
        try:
            if not self.hasCamera():
                return

            while not self.should_stop:
                ret, stream = self.camera.read()
                # macOS often returns empty frames while the camera is warming up
                # (or if the selected device is not producing images).
                if not ret or stream is None or getattr(stream, "size", 0) == 0:
                    time.sleep(0.05)
                    continue

                stream = cv2.resize(stream, (self.resolution[0], self.resolution[1]))
                stream = cv2.cvtColor(stream, cv2.COLOR_BGR2RGB)
                self.frame = stream
                time.sleep(0.05)
        finally:
            self.is_stopped = True
            self.should_stop = False

    def read(self):
        return self.frame

    @staticmethod
    def single_frame():
        if cv2 is None:
            raise ImportError("No module named 'cv2'")
        for index in range(4):
            cap = _open_capture(index)
            if cap is None or not cap.isOpened():
                if cap is not None:
                    cap.release()
                continue
            ret, frame = cap.read()
            cap.release()
            if ret and frame is not None and getattr(frame, "size", 0) != 0:
                return frame
        raise RuntimeError("Could not capture a webcam frame")

    def stop(self):
        self.should_stop = True
        while not self.is_stopped:
            time.sleep(0.01)
        if self.camera is not None:
            self.camera.release()
            self.camera = None

    def set_resolution(self, resolution):
        self.resolution = resolution
        self.camera.set(3, resolution[0])
        self.camera.set(4, resolution[1])
