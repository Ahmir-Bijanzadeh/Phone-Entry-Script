import customtkinter as ctk
from tkinter import filedialog
import pyautogui
import pyperclip  # Required for handling newlines correctly
import time
import re
import os
import threading
import uuid



ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class AutomationApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        # --- Window Setup ---
        window_width = 900
        window_height = 750 
        self.title("Mass File & Text Automator V6.1")
        self.geometry(f"{window_width}x{window_height}+20+20")

        # --- Data & State ---
        self.queue = [] 
        self.running = False
        self.processed_count = 0
        self.selected_files = [] 
        self.start_timestamp = 0 

        # --- UI Layout ---
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(7, weight=1) 

        # --- Left Sidebar ---
        self.sidebar = ctk.CTkFrame(self, width=220, corner_radius=0)
        self.sidebar.grid(row=0, column=0, rowspan=9, sticky="nsew")
        
        self.logo_label = ctk.CTkLabel(self.sidebar, text="V6.1 PRO", font=("Roboto", 22, "bold"))
        self.logo_label.pack(pady=20)

        self.start_button = ctk.CTkButton(self.sidebar, text="▶ Run All", fg_color="green", command=self.start_thread)
        self.start_button.pack(padx=20, pady=5, fill="x")

        self.stop_button = ctk.CTkButton(self.sidebar, text="🛑 STOP", fg_color="#8B0000", command=self.stop_automation)
        self.stop_button.pack(padx=20, pady=5, fill="x")

        self.timer_label = ctk.CTkLabel(self.sidebar, text="Elapsed: 00:00", font=("Roboto", 14, "bold"), text_color="#3b8ed0")
        self.timer_label.pack(pady=15)

        self.job_list_frame = ctk.CTkScrollableFrame(self.sidebar, width=190, height=350, label_text="Job Queue")
        self.job_list_frame.pack(padx=10, pady=10, fill="both", expand=True)

        # --- Main Input Area ---
        self.num_label = ctk.CTkLabel(self, text="Step 1: Phone Numbers", font=("Roboto", 13, "bold")).grid(row=0, column=1, padx=25, pady=(15, 0), sticky="w")
        self.number_input = ctk.CTkTextbox(self, height=100)
        self.number_input.grid(row=1, column=1, padx=20, pady=(5, 8), sticky="ew")

        self.msg_label = ctk.CTkLabel(self, text="Step 2: Message Content", font=("Roboto", 13, "bold")).grid(row=2, column=1, padx=25, pady=(5, 0), sticky="w")
        self.message_input = ctk.CTkTextbox(self, height=100)
        self.message_input.grid(row=3, column=1, padx=20, pady=(5, 8), sticky="ew")

        self.file_row_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.file_row_frame.grid(row=4, column=1, padx=20, pady=5, sticky="ew")
        self.mode_var = ctk.StringVar(value="text_only")
        self.mode_switch = ctk.CTkSwitch(self.file_row_frame, text="Individual Mode", variable=self.mode_var, onvalue="files", offvalue="text_only", command=self.toggle_file_logic)
        self.mode_switch.grid(row=0, column=0, padx=(5, 10))
        self.select_files_btn = ctk.CTkButton(self.file_row_frame, text="Select Files", state="disabled", fg_color="transparent", width=100, command=self.browse_attachments)
        self.select_files_btn.grid(row=0, column=1, padx=5)
        self.files_info_label = ctk.CTkLabel(self.file_row_frame, text="Disabled", text_color="gray", font=("Roboto", 11))
        self.files_info_label.grid(row=0, column=2, padx=10)

        self.add_queue_btn = ctk.CTkButton(self, text="➕ Add Job", command=self.add_to_queue, fg_color="#1f538d", width=120).grid(row=5, column=1, padx=20, pady=5, sticky="e")
        self.log_area = ctk.CTkTextbox(self, state="disabled", fg_color="#121212", text_color="#00FF00", font=("Consolas", 11))
        self.log_area.grid(row=7, column=1, padx=20, pady=(10, 20), sticky="nsew")

    def toggle_file_logic(self):
        if self.mode_var.get() == "files":
            self.select_files_btn.configure(state="normal", fg_color="#3B3B3B")
            self.files_info_label.configure(text="0 staged", text_color="yellow")
        else:
            self.select_files_btn.configure(state="disabled", fg_color="transparent")
            self.selected_files = []
            self.files_info_label.configure(text="Disabled", text_color="gray")

    def browse_attachments(self):
        filenames = filedialog.askopenfilenames()
        if filenames:
            self.selected_files = list(filenames)
            self.files_info_label.configure(text=f"{len(filenames)} ready", text_color="green")

    def add_to_queue(self):
        nums = self.number_input.get("1.0", "end-1c").strip()
        if not nums: return
        dialog = ctk.CTkInputDialog(text="Job Name:", title="Label")
        name = dialog.get_input() or f"Batch {len(self.queue) + 1}"
        self.queue.append({"id": str(uuid.uuid4()), "name": name, "numbers": nums, "message": self.message_input.get("1.0", "end-1c"), "mode": self.mode_var.get(), "files": list(self.selected_files)})
        self.update_job_list_ui()
        self.number_input.delete("1.0", "end"); self.message_input.delete("1.0", "end")
        self.selected_files = []; self.toggle_file_logic()

    def update_job_list_ui(self):
        for w in self.job_list_frame.winfo_children(): w.destroy()
        for j in self.queue:
            f = ctk.CTkFrame(self.job_list_frame, fg_color="#2b2b2b")
            f.pack(fill="x", pady=2, padx=2)
            ctk.CTkLabel(f, text=f"{j['name']}\n({j['mode'].upper()})", font=("Roboto", 10)).pack(side="left", padx=5)
            ctk.CTkButton(f, text="X", width=20, height=20, fg_color="#6b0000", command=lambda id=j['id']: self.delete_job(id)).pack(side="right", padx=2)

    def delete_job(self, job_id):
        self.queue = [j for j in self.queue if j['id'] != job_id]; self.update_job_list_ui()

    def log(self, msg):
        self.log_area.configure(state="normal"); self.log_area.insert("end", f"[{time.strftime('%H:%M:%S')}] {msg}\n"); self.log_area.see("end"); self.log_area.configure(state="disabled")

    def update_timer(self):
        if self.running:
            elapsed = int(time.time() - self.start_timestamp)
            mins, secs = divmod(elapsed, 60)
            self.timer_label.configure(text=f"Elapsed: {mins:02d}:{secs:02d}")
            self.after(1000, self.update_timer)

    def stop_automation(self): 
        self.running = False

    def start_thread(self):
        if self.queue and not self.running:
            self.running = True
            self.start_timestamp = time.time()
            self.update_timer()
            threading.Thread(target=self.run_jobs, daemon=True).start()

    def run_jobs(self):
        total_start = self.start_timestamp
        while self.queue and self.running:
            task = self.queue[0]
            raw_numbers = re.split(r'[,/_\n]', task['numbers'])
            clean_numbers = [re.sub(r'\D', '', n.strip()) for n in raw_numbers if n.strip()]
            clean_numbers = [n[1:] if (len(n)==11 and n.startswith('1')) else n for n in clean_numbers if n]

            self.log(f"EXECUTING: {task['name']}")
            time.sleep(5) 

            if task['mode'] == "text_only":
                pyautogui.hotkey('ctrl', 'k')
                time.sleep(1.0); pyautogui.press('tab'); time.sleep(0.5); pyautogui.press('enter'); time.sleep(1.5) 
                for num in clean_numbers:
                    if not self.running: break
                    self.processed_count += 1
                    self.log(f" -> Adding {num}")
                    pyautogui.typewrite(num); time.sleep(1.0); pyautogui.press("enter"); time.sleep(0.5)
                
                # Handling the "Next" button logic and message entry
                time.sleep(1.0); pyautogui.press('tab'); time.sleep(0.5); pyautogui.press('enter'); time.sleep(1.5); pyautogui.press('enter'); time.sleep(1.5)
                
                if task['message'] and self.running:
                    # COPY AND PASTE TO PRESERVE NEWLINES
                    pyperclip.copy(task['message'])
                    pyautogui.hotkey('ctrl', 'v')
                    time.sleep(1.0)
                    pyautogui.press("enter")
                    
            else:
                for num in clean_numbers:
                    if not self.running: break
                    self.processed_count += 1
                    self.log(f" -> MMS to {num}")
                    self.execute_complex_send(num, task['message'], task['files'])
            
            if self.running:
                self.queue.pop(0); self.update_job_list_ui()

        total_time = int(time.time() - total_start)
        m, s = divmod(total_time, 60)
        self.log(f"QUEUE COMPLETE. Total Time Elapsed: {m}m {s}s")
        self.running = False
        self.timer_label.configure(text=f"Last Run: {m:02d}:{s:02d}")

    def execute_complex_send(self, number, message, files):
        pyautogui.hotkey('ctrl', 'k')
        time.sleep(2.5); pyautogui.typewrite(number); time.sleep(2.5); pyautogui.press("enter"); time.sleep(3)
        
        # gemini randomly added this and it breaks by forcing tab to back button (dumb)
        # pyautogui.press("tab"); time.sleep(0.5); pyautogui.press("enter"); time.sleep(2)

        if message: 
            # COPY AND PASTE TO PRESERVE NEWLINES
            pyperclip.copy(message)
            pyautogui.hotkey('ctrl', 'v')
            time.sleep(2)

        for f in files:
            pyautogui.hotkey('ctrl', 'shift', 'a')
            time.sleep(2); pyautogui.typewrite(os.path.abspath(f)); time.sleep(2); pyautogui.press("enter"); time.sleep(6)
        pyautogui.press("enter"); time.sleep(2)

if __name__ == "__main__":
    app = AutomationApp()
    app.mainloop()

    # number sanitization problem; needs to handle repeat numbers and not double send to them