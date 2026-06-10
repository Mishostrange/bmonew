import cv2
import asyncio
from robot.core.event_bus import bus, Events

class EmotionVisionService:
    def __init__(self, camera_index=0):
        self.camera_index = camera_index
        self.is_running = False
        
        # In a real scenario, you'd load a lightweight ONNX emotion model here:
        # self.net = cv2.dnn.readNetFromONNX('emotion_fer2013.onnx')
        self.face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')

    async def start(self):
        self.is_running = True
        # Run vision loop in a background task
        asyncio.create_task(self._vision_loop())
        
    def stop(self):
        self.is_running = False

    async def _vision_loop(self):
        # We use cv2.VideoCapture. On a Raspberry Pi, this connects to the Pi Camera or USB Camera
        cap = cv2.VideoCapture(self.camera_index)
        
        # Drop frame rate to save CPU (e.g. process 1 frame per second)
        while self.is_running:
            ret, frame = cap.read()
            if not ret:
                await asyncio.sleep(1)
                continue
                
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = self.face_cascade.detectMultiScale(gray, 1.3, 5)
            
            if len(faces) > 0:
                await bus.publish(Events.FACE_DETECTED, True)
                
                # Here we would run the emotion model on the cropped face ROI
                # For now, we mock the emotion detection
                # x, y, w, h = faces[0]
                # roi_gray = gray[y:y+h, x:x+w]
                # emotion = self.predict_emotion(roi_gray)
                
                # Mock emotion
                detected_emotion = "happy"
                await bus.publish(Events.EMOTION_DETECTED, detected_emotion)
            else:
                await bus.publish(Events.FACE_DETECTED, False)
                
            # Sleep to yield control and run at 1 FPS
            await asyncio.sleep(1.0)
            
        cap.release()

vision_service = EmotionVisionService()
