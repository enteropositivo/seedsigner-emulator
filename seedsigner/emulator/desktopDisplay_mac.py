######################################################################
#  Seedsigner desktop display driver and button emulator (macOS)
#
#  by: @EnteroPositivo (Twitter, Gmail, GitHub)
#
#  macOS AppKit only allows NSWindow on the process main thread. Homebrew's Tcl/Tk 9
#  raises NSInternalInconsistencyException if Tk is created on a worker (the original
#  emulator design). This driver runs Tk on the main thread; SeedSigner runs on a worker.



import pathlib
import time

from seedsigner.emulator.virtualGPIO import GPIO
from seedsigner.hardware.buttons import HardwareButtons

from tkinter import *
import tkinter as tk


from PIL import ImageTk

import threading
import os

EMULATOR_VERSION = '0.75'
        
DISPLAY_TYPE__ST7789 = "st7789"
DISPLAY_TYPE__ILI9341 = "ili9341"
DISPLAY_TYPE__ILI9486 = "ili9486"

ALL_DISPLAY_TYPES = [DISPLAY_TYPE__ST7789, DISPLAY_TYPE__ILI9341, DISPLAY_TYPE__ILI9486]


class desktopDisplay(threading.Thread):
    """class for desktop display."""
    root=0
    def __init__(self, display_type: str = DISPLAY_TYPE__ST7789, width: int = 240, height: int = 240):
        self.width = width
        self.height = height
        self.display_type = display_type
        self._ui_thread = None
        self._ready = False

        # Multithreading
        threading.Thread.__init__(self)
        # Do not self.start() — main.py runs this on the process main thread.

    def callback(self):
        self.root.quit()
        self.root.destroy()
        # terminate the main thread forcefully
        pid = os.getpid()
        os.kill(pid,9)

    def _call_on_ui_thread(self, func):
        """Run func on the thread that owns the Tk interpreter."""
        if self._ui_thread is not None and threading.current_thread() is self._ui_thread:
            return func()

        done = threading.Event()
        result = {}

        def wrapper():
            try:
                result["value"] = func()
            except Exception as e:
                result["error"] = e
            finally:
                done.set()

        self.root.after(0, wrapper)
        done.wait()
        if "error" in result:
            raise result["error"]
        return result.get("value")

    def run(self):
        """run thread"""    
        self._ui_thread = threading.current_thread()
        self.root = tk.Tk()
        
        from seedsigner.helpers.version import Version
        title = f"SeedSigner Emulator v{EMULATOR_VERSION} / {Version.get_version_name()}"

        print("*****************************************************");
        print(title);
        print("https://github.com/enteropositivo/seedsigner-emulator");
        print("*****************************************************");

        self.root.title(title)

        self.root.protocol("WM_DELETE_WINDOW", self.callback)
        self.root.geometry(f"{self.width*2}x{self.height+20}+240+240")
        self.root.configure(bg='orange')
        icon_path = pathlib.Path(__file__).resolve().parents[1] / "resources" / "icons" / "emulator_icon.png"
        self._icon = tk.PhotoImage(file=str(icon_path))
        self.root.iconphoto(False, self._icon)
        # ....


        self.label=Label(self.root)
        self.label.pack()

        self.joystick=Frame(self.root)
        self.joystick.pack()
        self.joystick.place(x=20, y=85)
        self.joystick.configure(bg='orange')
        
        self._pixel = tk.PhotoImage(width=1, height=1)
        

        self.btnL = Button(self.joystick, image=self._pixel,  width=20, height=20,  command = HardwareButtons.KEY_LEFT_PIN, bg='white')
        self.btnL.grid(row=1, column=0)
        self.bindButtonClick(self.btnL)

        self.btnR = Button(self.joystick, image=self._pixel,  width=20, height=20, command = HardwareButtons.KEY_RIGHT_PIN, bg='white')
        self.btnR.grid(row=1, column=2)
        self.bindButtonClick(self.btnR)

        self.btnC = Button(self.joystick, image=self._pixel,  width=20, height=20, command = HardwareButtons.KEY_PRESS_PIN)
        self.btnC.grid(row=1, column=1)
        self.bindButtonClick(self.btnC)

        self.btnU = Button(self.joystick, image=self._pixel,  width=20, height=20, command = HardwareButtons.KEY_UP_PIN, bg='white')
        self.btnU.grid(row=0, column=1)
        self.bindButtonClick(self.btnU)

        self.btnD = Button(self.joystick, image=self._pixel,  width=20, height=20, command = HardwareButtons.KEY_DOWN_PIN, bg='white')
        self.btnD.grid(row=2, column=1)
        self.bindButtonClick(self.btnD)

        self.btn1 = Button(self.root, image=self._pixel,  width=40, height=20,  command = HardwareButtons.KEY1_PIN, bg='white')
        self.btn1.place(x=self.width+160, y=60) # Button position dinamically (compatibility with the merged SeedSigner PR #741)
        self.bindButtonClick(self.btn1)

        self.btn2 = Button(self.root, image=self._pixel,  width=40, height=20,  command = HardwareButtons.KEY2_PIN, bg='white')
        self.btn2.place(x=self.width+160, y=116) # Button position dinamically (compatibility with the merged SeedSigner PR #741)
        self.bindButtonClick(self.btn2)

        self.btn3 = Button(self.root, image=self._pixel,  width=40, height=20,  command = HardwareButtons.KEY3_PIN, bg='white')
        self.btn3.place(x=self.width+160, y=172) # Button position dinamically (compatibility with the merged SeedSigner PR #741)
        self.bindButtonClick(self.btn3)

        
        def key_handler(event):
            
            if(event.keysym=="Up"): GPIO.set_input(HardwareButtons.KEY_UP_PIN, GPIO.HIGH)
            if(event.keysym=="Down"): GPIO.set_input(HardwareButtons.KEY_DOWN_PIN, GPIO.HIGH)
            if(event.keysym=="Left"): GPIO.set_input(HardwareButtons.KEY_LEFT_PIN, GPIO.HIGH)
            if(event.keysym=="Right"): GPIO.set_input(HardwareButtons.KEY_RIGHT_PIN, GPIO.HIGH)

            if(event.keysym in ("1", "KP_1") ): GPIO.set_input(HardwareButtons.KEY1_PIN, GPIO.HIGH)
            if(event.keysym in ("2", "KP_2") ): GPIO.set_input(HardwareButtons.KEY2_PIN, GPIO.HIGH)
            if(event.keysym in ("3", "KP_3") ): GPIO.set_input(HardwareButtons.KEY3_PIN, GPIO.HIGH)

            if(event.keysym=="Return"): GPIO.set_input(HardwareButtons.KEY_PRESS_PIN, GPIO.HIGH)

        self.root.bind("<Key>", key_handler)

        self.root.resizable(width = True, height = True)
        self._ready = True
        self.root.mainloop()
     
 
    def bindButtonClick(self, objBtn):
        objBtn.bind("<Button>", self.buttonDown)
        objBtn.bind("<ButtonRelease>", self.buttonUp)

    def buttonDown(self, objBtn):
        gpioID = (objBtn.widget.config('command')[-1])
        GPIO.set_input(gpioID, GPIO.HIGH)

    def buttonUp(self, objBtn):
        gpioID = (objBtn.widget.config('command')[-1])
        GPIO.set_input(gpioID, GPIO.LOW)   

    def setGPIO(self, pin):
        GPIO.fire_raise_event(pin)

    def ShowImage(self,Image2,Xstart,Ystart):
        while not self._ready: time.sleep(0.1)
        imwidth, imheight = Image2.size
        if imwidth != self.width or imheight != self.height:
            if self.display_type == DISPLAY_TYPE__ILI9341: # Re-adapt Image when ILI9341 is selected (compatibility with the merged SeedSigner PR #741)
                # Rotates image for ILI9341(320x240)
                Image2 = Image2.rotate(90, expand=True)
                Image2 = Image2.resize((self.width, self.height))
            else:                
                raise ValueError('Image must be same dimensions as display \
                ({0}x{1}).' .format(self.width, self.height))

        # Copy so the SeedSigner thread can keep mutating the canvas.
        image_copy = Image2.copy()

        def _update():
            self.tkimage= ImageTk.PhotoImage(image_copy, master=self.root)
            self.label.configure(image=self.tkimage)
            self.label.image=self.tkimage
            self.label.place(x=125, y=10)

        self._call_on_ui_thread(_update)
       
    show_image = ShowImage  # Alias to call "ShowImage" as "show_image" (compatibility with the merged SeedSigner PR #741)

    def update_geometry(self): # (compatibility with the merged SeedSigner PR #741)
        """Update window size dynamically"""
        while not self._ready:
            time.sleep(0.1)

        def _update():
            self.root.geometry(f"{self.width*2}x{self.height+20}+240+240")
            self.btn1.place(x=self.width+160, y=60)
            self.btn2.place(x=self.width+160, y=116)
            self.btn3.place(x=self.width+160, y=172)

        self._call_on_ui_thread(_update)

    def invert(self, enabled: bool = True): # (compatibility with the merged SeedSigner PR #741)
        """Invert how the display interprets colors"""
        pass #self.display.invert(enabled)

    def cleanup(self):
        pass


    def clear(self):
        """Clear contents of image buffer"""
 
