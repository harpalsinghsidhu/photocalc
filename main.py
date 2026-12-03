import base64
import io
import os
import threading

import requests
from kivy.app import App
from kivy.clock import Clock, mainthread
from kivy.storage.jsonstore import JsonStore
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button 
from kivy.uix.camera import Camera
from kivy.uix.label import Label 
from kivy.uix.popup import Popup 
from kivy.uix.textinput import TextInput
from PIL import Image 

# If Google retires this model name, change it here (see ai.google.dev/gemini-api-/docs/models)
MODEL = "gemini-3.5-flash"
URL = "https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent" % MODEL
PROMPT = (
    "This is a photo of handwritten or printed math on paper. It may be rotated, "
    "upside down or mirrored; read it anyway. Solve it. Reply in exactly this format:\n"
    "PROBLEM: <the problem as written>\n"
    "ANSWER: <final answer only>"
)


class PhotoCalc(App):
    cam = None
    pop = None
    out = None
    
    def build(self):
        self.store = JsonStore(os.path.join(self.user_data_dir, "cfg.json"))
        root = BoxLayout(orientation="horizontal")
        self.left = BoxLayout()
        root.add_widget(self.left)
        side = BoxLayout(orientation="vertical", size_hint_x=0.25, padding=10, spacing=10)
        snap = Button(text="SNAP", font_size="30sp", size_hint_y=0.75)
        snap.bind(on_release=self.snap)
        key = Button(text="API key", size_hint_y=0.25)
        key.bind(on_release=self.ask_key)
        side.add_widget(snap)
        side.add_widget(key)
        root.add_widget(side)
        return root
        
    def on_start(self):
        try:
            from android.permissions import Permission, request_permissions
            
            request_permissions(
                [Permission.CAMERA],
                lambda p, g: Clock.schedule_once(self.start_cam) if all(g) else None,
            )
        except ImportError:
            self.start_cam()
        if not self.store.exists("key"):
            self.ask_key()
            
    def on_pause(self):
        return True
        
    def start_cam(self, *_):
        if self.cam is None:
            self.cam = Camera(index=0, resolution=(1280, 720), play=True)
            self.left.add_widget(self.cam)
            
    # ---------- popups ---------
    def show(self, text):
        box = BoxLayout(orientation="vertical", spacing=10)
        self.out = Label(text=text, font_size="22sp", halign="center", valign="middle")
        self.out.bind(size=lambda w, s: setattr(w, "text_size", s))
        close = Button(text="Close", size_hint_y=0.25)
        box.add_widget(self.out)
        box.add_widget(close)
        self.pop = Popup(title="Result", content=box, size_hint=(0.85, 0.85))
        close.bind(on_release=self.pop.dismiss)
        self.pop.open()
        
    @mainthread
    def set_out(self, text):
        if self.out:
            self.out.text = text 
            
    def ask_key(self, *_):
        box = BoxLayout(orientation="vertical", padding=10, spacing=10)
        box.add_widget(Label(text="Paste your free Gemini API key"))
        inp = TextInput(multiline=False, size_hint_y=None, height=100)
        save = Button(text="Save", size_hint_y=None, height=100)
        box.add_widget(inp)
        box.add_widget(save)
        pop = Popup(title="API key", content=box, size_hint=(0.9, 0.7))
        
        def do_save(*_):
            if inp.text.strip():
                self.store.put("key", v=inp.text.strip())
                pop.dismiss()
                
        save.bind(on_release=do_save)
        pop.open()
        
    # ------------ capture and solve --------------
    def snap(self, *_):
        if not self.store.exists("key"):
            return self.ask_key()
        if self.cam is None or self.cam.texture is None:
            return self.show("Camera not ready.\nAllow camera permission and try again.")
        path = os.path.join(self.user_data_dir, "shot.png")
        self.cam.texture.save(path)
        self.show("Reading...")
        threading.Thread(target=self.solve, args=(path,), daemon=True).start()
        
    def solve(self, path):
        try:
            img = Image.open(path).convert("RGB")
            img.thumbnail((1280, 1280))
            buf = io.BytesIO()
            img.save(buf, "JPEG", quality=85)
            data = base64.b64encode(buf.getvalue()).decode()
            body = {
                "contents": [
                    {
                        "parts": [
                            {"text": PROMPT},
                            {"inline_data": {"mime_type": "image/jpeg", "data": data}},
                        ]
                    }
                ]
            }
            r = requests.post(
                URL,
                json=body,
                headers={"x-goog-api-key": self.store.get("key")["v"]},
                timeout=60,
            )
            if r.status_code != 200:
                msg = "Error %d:\n%s" % (r.status_code, r.text[:300])
            else:
                parts = r.json()["candidates"][0]["content"]["parts"]
                msg = "".join(p.get("text", "") for p in parts).strip()
        except Exception as e:
            msg = "Failed: %s" % e
        self.set_out(msg)
        
        
PhotoCalc().run()
            
