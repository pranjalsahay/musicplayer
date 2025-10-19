import os
import random
import tkinter.filedialog as fd
import customtkinter as ctk
from pygame import mixer
from mutagen import File as MutagenFile

mixer.init()
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

def format_time(seconds):
    minutes = int(seconds // 60)
    secs = int(seconds % 60)
    return f"{minutes:02d}:{secs:02d}"

def get_duration(path):
    try:
        f = MutagenFile(path)
        return f.info.length if f and hasattr(f.info, "length") else 0
    except Exception:
        return 0

class MusicPlayer(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("🎵 Modern Music Player")
        self.geometry("820x520")
        self.resizable(False, False)

        self.playlist = []
        self.current_index = None
        self.play_state = "stopped"
        self.shuffle = False
        self.repeat = False
        self.durations = {}

        self.create_ui()
        self.after(500, self.update_progress)

    def create_ui(self):
        # Layout
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Left panel (playlist)
        self.playlist_frame = ctk.CTkFrame(self, width=250, corner_radius=15)
        self.playlist_frame.grid(row=0, column=0, sticky="nswe", padx=10, pady=10)

        ctk.CTkLabel(self.playlist_frame, text="Playlist", font=("Arial", 18, "bold")).pack(pady=(10, 5))
        self.listbox = ctk.CTkTextbox(self.playlist_frame, width=240, height=350)
        self.listbox.pack(padx=10, pady=(0, 5), expand=True, fill="both")
        self.listbox.configure(state="disabled")

        # Buttons
        button_frame = ctk.CTkFrame(self.playlist_frame)
        button_frame.pack(pady=10)
        ctk.CTkButton(button_frame, text="➕ Add", command=self.add_files, width=70).pack(side="left", padx=3)
        ctk.CTkButton(button_frame, text="📁 Folder", command=self.add_folder, width=70).pack(side="left", padx=3)
        ctk.CTkButton(button_frame, text="🗑 Clear", command=self.clear_playlist, width=70).pack(side="left", padx=3)

        # Right panel
        self.main_frame = ctk.CTkFrame(self, corner_radius=15)
        self.main_frame.grid(row=0, column=1, sticky="nswe", padx=10, pady=10)

        self.song_label = ctk.CTkLabel(self.main_frame, text="No song playing", font=("Arial", 18, "bold"))
        self.song_label.pack(pady=15)

        self.time_label = ctk.CTkLabel(self.main_frame, text="00:00 / 00:00", font=("Arial", 14))
        self.time_label.pack(pady=5)

        self.progress_var = ctk.DoubleVar()
        self.progress_bar = ctk.CTkSlider(self.main_frame, variable=self.progress_var, from_=0, to=100)
        self.progress_bar.pack(padx=30, pady=15, fill="x")

        # --- Control Buttons ---
        controls = ctk.CTkFrame(self.main_frame)
        controls.pack(pady=25)

        ctk.CTkButton(controls, text="⏪ 10s", width=70, command=self.seek_backward).grid(row=0, column=0, padx=5)
        ctk.CTkButton(controls, text="⏮", width=60, command=self.prev_song).grid(row=0, column=1, padx=5)

        # Circular Play/Pause Button (centered)
        self.play_btn = ctk.CTkButton(
            controls,
            text="▶",
            width=80,
            height=80,
            corner_radius=40,   # Perfect circle
            font=("Arial", 36, "bold"),
            fg_color="#0078D7",
            hover_color="#005FA3",
            text_color="white",
            command=self.play_pause
        )
        self.play_btn.grid(row=0, column=2, padx=10, pady=5)

        ctk.CTkButton(controls, text="⏹", width=60, command=self.stop_song).grid(row=0, column=3, padx=5)
        ctk.CTkButton(controls, text="⏭", width=60, command=self.next_song).grid(row=0, column=4, padx=5)
        ctk.CTkButton(controls, text="10s ⏩", width=70, command=self.seek_forward).grid(row=0, column=5, padx=5)

        # Bottom controls
        bottom = ctk.CTkFrame(self.main_frame)
        bottom.pack(side="bottom", pady=10)

        self.volume_var = ctk.DoubleVar(value=0.8)
        ctk.CTkLabel(bottom, text="🔊 Volume").pack(side="left", padx=5)
        ctk.CTkSlider(bottom, variable=self.volume_var, from_=0, to=1, command=self.change_volume, width=150).pack(side="left")
        ctk.CTkSwitch(bottom, text="Shuffle", command=self.toggle_shuffle).pack(side="left", padx=10)
        ctk.CTkSwitch(bottom, text="Repeat", command=self.toggle_repeat).pack(side="left", padx=10)

    def add_files(self):
        files = fd.askopenfilenames(title="Select Music Files",
                                    filetypes=[("Audio Files", "*.mp3 *.wav *.ogg *.flac")])
        if not files:
            return
        self.listbox.configure(state="normal")
        for f in files:
            if f not in self.playlist:
                self.playlist.append(f)
                self.durations[f] = get_duration(f)
                self.listbox.insert("end", os.path.basename(f) + "\n")
        self.listbox.configure(state="disabled")

    def add_folder(self):
        folder = fd.askdirectory(title="Select Music Folder")
        if not folder:
            return
        supported = (".mp3", ".wav", ".ogg", ".flac")
        files = [os.path.join(folder, f) for f in os.listdir(folder) if f.lower().endswith(supported)]
        if not files:
            return
        self.listbox.configure(state="normal")
        for f in files:
            if f not in self.playlist:
                self.playlist.append(f)
                self.durations[f] = get_duration(f)
                self.listbox.insert("end", os.path.basename(f) + "\n")
        self.listbox.configure(state="disabled")

    def clear_playlist(self):
        self.stop_song()
        self.playlist.clear()
        self.durations.clear()
        self.listbox.configure(state="normal")
        self.listbox.delete("1.0", "end")
        self.listbox.configure(state="disabled")
        self.song_label.configure(text="No song playing")
        self.time_label.configure(text="00:00 / 00:00")

    def play_pause(self):
        if not self.playlist:
            return
        if self.play_state == "playing":
            mixer.music.pause()
            self.play_state = "paused"
            self.play_btn.configure(text="▶")
        elif self.play_state == "paused":
            mixer.music.unpause()
            self.play_state = "playing"
            self.play_btn.configure(text="⏸")
        else:
            if self.current_index is None:
                self.current_index = 0
            self.play_index(self.current_index)

    def play_index(self, index):
        if index < 0 or index >= len(self.playlist):
            return
        path = self.playlist[index]
        mixer.music.load(path)
        mixer.music.play()
        mixer.music.set_volume(self.volume_var.get())
        self.current_index = index
        self.play_state = "playing"
        self.play_btn.configure(text="⏸")
        self.song_label.configure(text=os.path.basename(path))
        total = self.durations.get(path, 0)
        self.time_label.configure(text=f"00:00 / {format_time(total)}")
        self.progress_var.set(0)

    def stop_song(self):
        mixer.music.stop()
        self.play_state = "stopped"
        self.play_btn.configure(text="▶")
        self.progress_var.set(0)
        self.time_label.configure(text="00:00 / 00:00")

    def next_song(self):
        if not self.playlist:
            return
        if self.shuffle:
            idx = random.randrange(len(self.playlist))
        else:
            idx = (self.current_index + 1) % len(self.playlist)
        self.play_index(idx)

    def prev_song(self):
        if not self.playlist:
            return
        if self.shuffle:
            idx = random.randrange(len(self.playlist))
        else:
            idx = (self.current_index - 1) % len(self.playlist)
        self.play_index(idx)

    def change_volume(self, val):
        mixer.music.set_volume(float(val))

    def toggle_shuffle(self):
        self.shuffle = not self.shuffle

    def toggle_repeat(self):
        self.repeat = not self.repeat

    def seek_forward(self):
        if self.play_state == "playing" and self.current_index is not None:
            pos = mixer.music.get_pos() / 1000
            new_pos = pos + 10
            total = self.durations.get(self.playlist[self.current_index], 0)
            if new_pos < total:
                mixer.music.play(start=new_pos)

    def seek_backward(self):
        if self.play_state == "playing" and self.current_index is not None:
            pos = mixer.music.get_pos() / 1000
            new_pos = max(0, pos - 10)
            mixer.music.play(start=new_pos)

    def update_progress(self):
        if self.play_state == "playing" and self.current_index is not None:
            pos = mixer.music.get_pos() / 1000
            total = self.durations.get(self.playlist[self.current_index], 0)
            if total > 0:
                self.progress_var.set((pos / total) * 100)
            self.time_label.configure(text=f"{format_time(pos)} / {format_time(total)}")

            if pos >= total - 1:
                if self.repeat:
                    self.play_index(self.current_index)
                else:
                    self.next_song()
        self.after(500, self.update_progress)

if __name__ == "__main__":
    app = MusicPlayer()
    app.mainloop()
