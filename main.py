import io
import threading
import webbrowser
from datetime import datetime
import requests
from tkinter import *
from tkinter import font as tkfont
from PIL import Image, ImageTk, ImageDraw, ImageOps
import os
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("NEWS_API_KEY")
URL = f"https://newsapi.org/v2/top-headlines?country=us&apiKey={API_KEY}"

IMG_W, IMG_H = 400, 520

# ---------- THEME: "Night Edition" ----------
BG, PANEL, LINE = "#0E1013", "#171A1F", "#2A2E34"
TEXT, DESC, MUTED = "#F2EFE8", "#B4B8BF", "#7E838B"
ACCENT, ACCENT_HOVER, ACCENT_PRESS = "#D4F23C", "#E6FF6B", "#B9D42B"
GHOST_HOVER, GHOST_PRESS, OFF_TEXT = "#1F2329", "#2A2F36", "#44484F"


# ---------- Rounded button (drawn on a Canvas) ----------
class RoundButton(Canvas):
    def __init__(self, parent, text, command, font, primary=False, width=130, height=46):
        super().__init__(parent, width=width, height=height, bg=BG,
                         highlightthickness=0, cursor="hand2")
        self.command = command
        self.enabled = True
        self.primary = primary

        if primary:
            self.normal, self.hover, self.press = ACCENT, ACCENT_HOVER, ACCENT_PRESS
            self.border, self.text_color = ACCENT, BG
        else:
            self.normal, self.hover, self.press = BG, GHOST_HOVER, GHOST_PRESS
            self.border, self.text_color = LINE, TEXT

        r = 14
        points = [r, 1, width - r, 1, width - 1, 1, width - 1, r,
                  width - 1, height - r, width - 1, height - 1, width - r, height - 1,
                  r, height - 1, 1, height - 1, 1, height - r, 1, r, 1, 1]
        self.shape = self.create_polygon(points, smooth=True, fill=self.normal, outline=self.border)
        self.label = self.create_text(width / 2, height / 2, text=text, font=font, fill=self.text_color)

        self.bind("<Enter>", lambda e: self.paint(self.hover))
        self.bind("<Leave>", lambda e: self.paint(self.normal))
        self.bind("<ButtonPress-1>", lambda e: self.paint(self.press))
        self.bind("<ButtonRelease-1>", self.release)

    def paint(self, color):
        if self.enabled:
            self.itemconfig(self.shape, fill=color)

    def release(self, event):
        if not self.enabled:
            return
        inside = 0 <= event.x <= self.winfo_width() and 0 <= event.y <= self.winfo_height()
        self.paint(self.hover if inside else self.normal)
        if inside:
            self.command()

    def set_enabled(self, enabled):
        self.enabled = enabled
        if enabled:
            self.itemconfig(self.shape, fill=self.normal, outline=self.border)
            self.itemconfig(self.label, fill=self.text_color)
            self.config(cursor="hand2")
        else:
            self.itemconfig(self.shape, fill=BG, outline=LINE)
            self.itemconfig(self.label, fill=OFF_TEXT)
            self.config(cursor="arrow")


class NewsApp:

    def __init__(self):
        self.data = None
        self.current = 1
        self.image_cache = {}

        self.load_gui()
        threading.Thread(target=self.fetch_data, daemon=True).start()
        self.root.mainloop()

    # ---------- window ----------
    def load_gui(self):
        self.root = Tk()
        self.root.geometry("960x600")
        self.root.title("News App")
        self.root.resizable(0, 0)
        self.root.configure(background=BG)

        available = set(tkfont.families())

        def pick(*names):
            for n in names:
                if n in available:
                    return n
            return "TkDefaultFont"

        self.head_font = pick("Georgia", "Palatino", "Times New Roman", "DejaVu Serif")
        self.ui_font = pick("Segoe UI", "SF Pro Text", "Helvetica Neue", "Helvetica", "DejaVu Sans")

        main = Frame(self.root, bg=BG)
        main.pack(fill="both", expand=True, padx=44, pady=40)

        # LEFT: image
        self.img_label = Label(main, bg=BG, bd=0, highlightthickness=0)
        self.img_label.pack(side="left", anchor="n")

        # RIGHT: content
        right = Frame(main, bg=BG)
        right.pack(side="left", fill="both", expand=True, padx=(44, 0))

        # bottom parts are packed first so they always stay visible
        btn_row = Frame(right, bg=BG)
        btn_row.pack(side="bottom", fill="x")
        btn_row.columnconfigure((0, 1, 2), weight=1)

        btn_font = (self.ui_font, 11, "bold")
        self.prev_button = RoundButton(btn_row, "←  Previous", lambda: self.go(-1), btn_font)
        self.prev_button.grid(row=0, column=0, sticky="w")
        self.read_button = RoundButton(btn_row, "Read story", self.open_current_link, btn_font,
                                       primary=True, width=140)
        self.read_button.grid(row=0, column=1)
        self.next_button = RoundButton(btn_row, "Next  →", lambda: self.go(1), btn_font)
        self.next_button.grid(row=0, column=2, sticky="e")

        # progress bar
        self.progress = Canvas(right, height=4, bg=LINE, highlightthickness=0)
        self.progress.pack(side="bottom", fill="x", pady=(0, 24))
        self.progress_fill = self.progress.create_rectangle(0, 0, 0, 4, fill=ACCENT, width=0)

        # top row: label + counter
        top = Frame(right, bg=BG)
        top.pack(fill="x")
        Label(top, text="TOP HEADLINES · US", font=(self.ui_font, 9, "bold"),
              bg=BG, fg=ACCENT).pack(side="left")
        self.counter = Label(top, text="", font=(self.ui_font, 9, "bold"), bg=BG, fg=MUTED)
        self.counter.pack(side="right")

        # source and date
        self.meta = Label(right, text="", font=(self.ui_font, 10), bg=BG, fg=MUTED, anchor="w")
        self.meta.pack(fill="x", pady=(30, 10))

        # headline
        self.heading = Label(right, text="Loading today's headlines…",
                             font=(self.head_font, 25, "bold"), bg=BG, fg=TEXT,
                             wraplength=420, justify="left", anchor="nw")
        self.heading.pack(fill="x")

        # small accent line
        Frame(right, bg=ACCENT, width=48, height=3).pack(anchor="w", pady=18)

        # description
        self.details = Label(right, text="", font=(self.ui_font, 12), bg=BG, fg=DESC,
                             wraplength=420, justify="left", anchor="nw")
        self.details.pack(fill="x")

        # keyboard shortcuts
        self.root.bind("<Left>", lambda e: self.go(-1))
        self.root.bind("<Right>", lambda e: self.go(1))
        self.root.bind("<Return>", lambda e: self.open_current_link())

        for b in (self.prev_button, self.read_button, self.next_button):
            b.set_enabled(False)
        self.show_image(self.make_placeholder("LOADING"))

    # ---------- fetching (background) ----------
    def fetch_data(self):
        try:
            data = requests.get(URL, timeout=10).json()
            if len(data["articles"]) < 2:
                raise ValueError("not enough articles")
            self.data = data
            self.root.after(0, lambda: self.load_news_item(1))
        except Exception:
            self.root.after(0, self.show_error)

    def show_error(self):
        self.heading.config(text="Couldn't load the news")
        self.details.config(text="Check your internet connection and your API key, then restart the app.")
        self.show_image(self.make_placeholder("OFFLINE"))

    def fetch_image(self, index, url):
        raw = None
        try:
            if url:
                raw = requests.get(url, timeout=8).content
        except Exception:
            pass
        self.root.after(0, lambda: self.image_ready(index, raw))

    # ---------- images ----------
    def round_corners(self, img, radius=20):
        mask = Image.new("L", img.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, img.size[0], img.size[1]), radius, fill=255)
        img = img.convert("RGBA")
        img.putalpha(mask)
        return img

    def make_placeholder(self, message):
        img = Image.new("RGB", (IMG_W, IMG_H), PANEL)
        draw = ImageDraw.Draw(img)
        box = draw.textbbox((0, 0), message)
        w, h = box[2] - box[0], box[3] - box[1]
        draw.text(((IMG_W - w) // 2, (IMG_H - h) // 2), message, fill=MUTED)
        return img

    def show_image(self, pil_image):
        photo = ImageTk.PhotoImage(self.round_corners(pil_image))
        self.img_label.config(image=photo)
        self.img_label.image = photo
        return photo

    def image_ready(self, index, raw):
        try:
            # fit() crops the picture to fill the box without stretching it
            img = ImageOps.fit(Image.open(io.BytesIO(raw)).convert("RGB"), (IMG_W, IMG_H))
        except Exception:
            img = self.make_placeholder("NO IMAGE AVAILABLE")
        self.image_cache[index] = img
        if index == self.current:
            self.show_image(img)

    # ---------- showing a story ----------
    def load_news_item(self, index):
        self.current = index
        articles = self.data["articles"]
        article = articles[index]
        total = len(articles)

        title = article["title"] or "Untitled"
        title = title.rsplit(" - ", 1)[0]   # removes the "- Source name" at the end

        source = (article.get("source") or {}).get("name") or "Unknown source"
        self.meta.config(text=f"{source.upper()}   ·   {self.format_date(article.get('publishedAt'))}")

        self.counter.config(text=f"{index + 1:02d} / {total:02d}")
        self.heading.config(text=title)
        self.details.config(text=article["description"] or "")

        self.progress.update_idletasks()
        self.progress.coords(self.progress_fill, 0, 0,
                             self.progress.winfo_width() * (index + 1) / total, 4)

        self.prev_button.set_enabled(index != 0)
        self.read_button.set_enabled(True)
        self.next_button.set_enabled(index != total - 1)

        if index in self.image_cache:
            self.show_image(self.image_cache[index])
        else:
            self.show_image(self.make_placeholder("LOADING IMAGE"))
            threading.Thread(target=self.fetch_image,
                             args=(index, article["urlToImage"]), daemon=True).start()

    def format_date(self, text):
        try:
            return datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").strftime("%b %d, %Y")
        except Exception:
            return ""

    def go(self, step):
        if self.data is None:
            return
        new = self.current + step
        if 0 <= new < len(self.data["articles"]):
            self.load_news_item(new)

    def open_current_link(self):
        if self.data:
            self.open_link(self.data["articles"][self.current]["url"])

    def open_link(self, url):
        webbrowser.open(url)


obj = NewsApp()