# Nama  : Raffi
# NIM   : (isi NIM kamu)
# Kelas : (isi kelas kamu)
# Tugas 5 — Threading & REST API

import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import threading
import requests
import json

BASE_URL = "https://api.pahrul.my.id/api/posts"
TIMEOUT  = 10


def run_in_thread(fn, on_success, on_error):
    def worker():
        try:
            result = fn()
            root.after(0, lambda: on_success(result))
        except requests.exceptions.Timeout:
            root.after(0, lambda: on_error("⏱  Request timeout. Coba lagi."))
        except requests.exceptions.ConnectionError:
            root.after(0, lambda: on_error("🔌  Tidak bisa terhubung ke server."))
        except Exception as exc:
            root.after(0, lambda: on_error(str(exc)))

    threading.Thread(target=worker, daemon=True).start()


def api_get_all():
    r = requests.get(BASE_URL, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()

def api_get_one(post_id):
    r = requests.get(f"{BASE_URL}/{post_id}", timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()

def api_create(payload):
    r = requests.post(BASE_URL, json=payload, timeout=TIMEOUT)
    if r.status_code == 422:
        detail = r.json()
        msg = detail.get("message") or detail.get("detail") or json.dumps(detail)
        raise ValueError(f"Validasi gagal (422): {msg}")
    r.raise_for_status()
    return r.json()

def api_update(post_id, payload):
    r = requests.put(f"{BASE_URL}/{post_id}", json=payload, timeout=TIMEOUT)
    if r.status_code == 422:
        detail = r.json()
        msg = detail.get("message") or detail.get("detail") or json.dumps(detail)
        raise ValueError(f"Validasi gagal (422): {msg}")
    r.raise_for_status()
    return r.json()

def api_delete(post_id):
    r = requests.delete(f"{BASE_URL}/{post_id}", timeout=TIMEOUT)
    r.raise_for_status()
    return {"status": "deleted", "id": post_id}


class PostFormWindow(tk.Toplevel):
    STATUSES = ["published", "draft"]

    def __init__(self, parent, title, on_submit, initial=None):
        super().__init__(parent)
        self.title(title)
        self.resizable(False, False)
        self.grab_set()
        self.on_submit = on_submit
        self._build(initial or {})
        self.protocol("WM_DELETE_WINDOW", self.destroy)

    def _lbl(self, row, text):
        tk.Label(self, text=text, anchor="w").grid(
            row=row, column=0, sticky="w", padx=12, pady=4)

    def _build(self, d):
        pad = {"padx": 12, "pady": 4}

        self._lbl(0, "Title *")
        self.e_title = tk.Entry(self, width=42)
        self.e_title.grid(row=0, column=1, **pad)
        self.e_title.insert(0, d.get("title", ""))

        self._lbl(1, "Author *")
        self.e_author = tk.Entry(self, width=42)
        self.e_author.grid(row=1, column=1, **pad)
        self.e_author.insert(0, d.get("author", ""))

        self._lbl(2, "Slug *  (unik)")
        self.e_slug = tk.Entry(self, width=42)
        self.e_slug.grid(row=2, column=1, **pad)
        self.e_slug.insert(0, d.get("slug", ""))

        self._lbl(3, "Status *")
        self.cb_status = ttk.Combobox(
            self, values=self.STATUSES, state="readonly", width=39)
        self.cb_status.grid(row=3, column=1, **pad)
        self.cb_status.set(d.get("status", "draft"))

        self._lbl(4, "Body *")
        self.t_body = scrolledtext.ScrolledText(self, width=40, height=6)
        self.t_body.grid(row=4, column=1, **pad)
        self.t_body.insert("1.0", d.get("body", ""))

        self.lbl_err = tk.Label(self, text="", fg="red", wraplength=340)
        self.lbl_err.grid(row=5, column=0, columnspan=2, pady=(0, 4))

        btn_frame = tk.Frame(self)
        btn_frame.grid(row=6, column=0, columnspan=2, pady=(4, 12))
        tk.Button(btn_frame, text="Simpan", width=12,
                command=self._submit).pack(side="left", padx=8)
        tk.Button(btn_frame, text="Batal", width=10,
                command=self.destroy).pack(side="left", padx=8)

    def _submit(self):
        title  = self.e_title.get().strip()
        author = self.e_author.get().strip()
        slug   = self.e_slug.get().strip()
        status = self.cb_status.get()
        body   = self.t_body.get("1.0", "end").strip()

        if not all([title, author, slug, status, body]):
            self.lbl_err.config(text="Semua field wajib diisi.")
            return

        payload = {
            "title":  title,
            "author": author,
            "slug":   slug,
            "status": status,
            "body":   body,
        }
        self.destroy()
        self.on_submit(payload)


class PostManagerApp:

    def __init__(self, root_win):
        self.root = root_win
        self.root.title("Post Manager  —  api.pahrul.my.id")
        self.root.geometry("1050x620")
        self.root.minsize(850, 500)

        self._selected_id   = None
        self._selected_data = {}

        self._build_ui()
        self._refresh_list()

    def _build_ui(self):
        toolbar = tk.Frame(self.root, bd=1, relief="raised", pady=4)
        toolbar.pack(side="top", fill="x")

        tk.Button(toolbar, text="⟳  Refresh", width=12,
                command=self._refresh_list).pack(side="left", padx=6)
        tk.Button(toolbar, text="＋  Tambah", width=12,
                command=self._open_add).pack(side="left", padx=2)

        self.btn_edit = tk.Button(toolbar, text="✎  Edit", width=12,
                                command=self._open_edit, state="disabled")
        self.btn_edit.pack(side="left", padx=2)

        self.btn_del = tk.Button(toolbar, text="✕  Hapus", width=12,
                                command=self._confirm_delete, state="disabled")
        self.btn_del.pack(side="left", padx=2)

        self.lbl_status = tk.Label(toolbar, text="", fg="#555", anchor="e")
        self.lbl_status.pack(side="right", padx=12)

        paned = tk.PanedWindow(self.root, orient="horizontal", sashwidth=6)
        paned.pack(fill="both", expand=True, padx=6, pady=6)

        left_frame = tk.Frame(paned)
        paned.add(left_frame, width=580)

        cols = ("id", "title", "author", "status")
        self.tree = ttk.Treeview(left_frame, columns=cols, show="headings",
                                selectmode="browse")
        self.tree.heading("id",     text="ID",    anchor="center")
        self.tree.heading("title",  text="Title")
        self.tree.heading("author", text="Author")
        self.tree.heading("status", text="Status", anchor="center")
        self.tree.column("id",     width=50,  anchor="center", stretch=False)
        self.tree.column("title",  width=280)
        self.tree.column("author", width=140)
        self.tree.column("status", width=90,  anchor="center", stretch=False)

        vsb = ttk.Scrollbar(left_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=vsb.set)
        vsb.pack(side="right", fill="y")
        self.tree.pack(fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

        right_frame = tk.Frame(paned, bd=0)
        paned.add(right_frame, width=420)

        tk.Label(right_frame, text="Detail Post",
                font=("", 11, "bold")).pack(anchor="w", padx=8, pady=(6, 2))

        self.detail_text = scrolledtext.ScrolledText(
            right_frame, state="disabled", wrap="word",
            font=("Courier", 9), bg="#f7f7f7")
        self.detail_text.pack(fill="both", expand=True, padx=6, pady=(0, 6))

    def _set_status(self, msg, color="#555"):
        self.lbl_status.config(text=msg, fg=color)

    def _set_loading(self, loading: bool):
        if loading:
            self._set_status("⏳  Loading…", "#e07000")
        else:
            self._set_status("")

    def _show_detail(self, data: dict):
        lines = [
            f"ID     : {data.get('id', '-')}",
            f"Title  : {data.get('title', '-')}",
            f"Author : {data.get('author', '-')}",
            f"Slug   : {data.get('slug', '-')}",
            f"Status : {data.get('status', '-')}",
            "",
            "── Body ──────────────────────────────",
            data.get("body", "-"),
            "",
        ]

        comments = data.get("comments", [])
        lines.append(f"── Comments ({len(comments)}) ─────────────────")
        if comments:
            for c in comments:
                lines.append(
                    f"  [{c.get('id','')}] {c.get('author','')}:\n"
                    f"    {c.get('body','')}")
        else:
            lines.append("  (belum ada komentar)")

        self.detail_text.config(state="normal")
        self.detail_text.delete("1.0", "end")
        self.detail_text.insert("1.0", "\n".join(lines))
        self.detail_text.config(state="disabled")

    def _clear_detail(self):
        self.detail_text.config(state="normal")
        self.detail_text.delete("1.0", "end")
        self.detail_text.config(state="disabled")

    def _refresh_list(self):
        self._set_loading(True)
        self._disable_action_buttons()
        self._selected_id   = None
        self._selected_data = {}
        self._clear_detail()

        def success(data):
            self._set_loading(False)
            posts = data if isinstance(data, list) else \
                    data.get("data") or data.get("posts") or []
            self._populate_table(posts)
            self._set_status(f"✔  {len(posts)} post dimuat.", "#2a7a2a")

        def error(msg):
            self._set_loading(False)
            self._set_status(f"✘  {msg}", "red")
            messagebox.showerror("Gagal memuat data", msg)

        run_in_thread(api_get_all, success, error)

    def _populate_table(self, posts: list):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for p in posts:
            self.tree.insert("", "end", iid=str(p["id"]),
                            values=(p["id"], p.get("title", ""),
                                    p.get("author", ""), p.get("status", "")))

    def _on_select(self, _event=None):
        sel = self.tree.selection()
        if not sel:
            return

        post_id = int(sel[0])
        self._selected_id = post_id
        self._set_loading(True)

        def success(data):
            self._set_loading(False)
            post = data.get("data") if isinstance(data, dict) and "data" in data else data
            self._selected_data = post
            self._show_detail(post)
            self._enable_action_buttons()
            self._set_status(f"✔  Detail post #{post_id} dimuat.", "#2a7a2a")

        def error(msg):
            self._set_loading(False)
            self._set_status(f"✘  {msg}", "red")

        run_in_thread(lambda: api_get_one(post_id), success, error)

    def _enable_action_buttons(self):
        self.btn_edit.config(state="normal")
        self.btn_del.config(state="normal")

    def _disable_action_buttons(self):
        self.btn_edit.config(state="disabled")
        self.btn_del.config(state="disabled")

    def _open_add(self):
        def on_submit(payload):
            self._set_loading(True)

            def success(data):
                self._set_loading(False)
                new_id = data.get("id") or (data.get("data") or {}).get("id", "?")
                self._set_status(
                    f"✔  Post baru berhasil ditambahkan (ID: {new_id}).", "#2a7a2a")
                self._refresh_list()

            def error(msg):
                self._set_loading(False)
                self._set_status(f"✘  {msg}", "red")
                messagebox.showerror("Gagal menambahkan post", msg)

            run_in_thread(lambda: api_create(payload), success, error)

        PostFormWindow(self.root, "Tambah Post Baru", on_submit)

    def _open_edit(self):
        if not self._selected_id:
            return

        def on_submit(payload):
            self._set_loading(True)
            pid = self._selected_id

            def success(data):
                self._set_loading(False)
                self._set_status(f"✔  Post #{pid} berhasil diperbarui.", "#2a7a2a")
                self._refresh_list()

            def error(msg):
                self._set_loading(False)
                self._set_status(f"✘  {msg}", "red")
                messagebox.showerror("Gagal memperbarui post", msg)

            run_in_thread(lambda: api_update(pid, payload), success, error)

        PostFormWindow(self.root, f"Edit Post #{self._selected_id}",
                       on_submit, initial=self._selected_data)

    def _confirm_delete(self):
        if not self._selected_id:
            return

        pid   = self._selected_id
        title = self._selected_data.get("title", f"#{pid}")
        ok = messagebox.askyesno(
            "Konfirmasi Hapus",
            f"Hapus post:\n\n\"{title}\"\n\n"
            f"Semua komentar terkait juga akan dihapus (cascade delete).\n"
            f"Lanjutkan?",
            icon="warning"
        )
        if not ok:
            return

        self._set_loading(True)
        self._disable_action_buttons()

        def success(_data):
            self._set_loading(False)
            self._clear_detail()
            self._selected_id   = None
            self._selected_data = {}
            self._set_status(f"✔  Post #{pid} berhasil dihapus.", "#2a7a2a")
            self._refresh_list()

        def error(msg):
            self._set_loading(False)
            self._set_status(f"✘  {msg}", "red")
            messagebox.showerror("Gagal menghapus post", msg)

        run_in_thread(lambda: api_delete(pid), success, error)


if __name__ == "__main__":
    root = tk.Tk()
    app  = PostManagerApp(root)
    root.mainloop()