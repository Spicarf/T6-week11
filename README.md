# Post Manager — Tugas 5: Threading & REST API

**Nama:** Raffi Fatthoni

**NIM:** F1D02310133

**Mata Kuliah:** Pemrograman Visual
**Kelas:** C

---

Aplikasi desktop Python untuk mengelola data **Post** melalui REST API nyata menggunakan `tkinter` dan `threading`.

---

## Deskripsi Singkat

Aplikasi ini menghubungkan antarmuka desktop (GUI) ke endpoint `https://api.pahrul.my.id/api/posts` dan mendukung operasi **CRUD lengkap** (GET, POST, PUT, DELETE). Seluruh request jaringan dijalankan di **thread terpisah** sehingga UI tidak pernah freeze saat menunggu respons server.

---

## Fitur

| Fitur | Keterangan |
|---|---|
| **Tampilkan Daftar Posts** | GET semua post, ditampilkan dalam tabel (ID, Title, Author, Status) |
| **Detail Post** | Klik baris → detail lengkap (title, body, author, slug, status, komentar) tampil di panel kanan |
| **Tambah Post** | Form input POST baru; ID yang dikembalikan server ditampilkan di status bar |
| **Edit Post** | Pilih baris → tombol Edit aktif → ubah data via PUT |
| **Hapus Post** | Pilih baris → tombol Hapus aktif → konfirmasi dialog → DELETE (cascade delete comments) |
| **Threading** | Semua API call (`requests`) berjalan di `threading.Thread` daemon terpisah |
| **State & Error Handling** | Status "⏳ Loading…" saat request, pesan error bila timeout/connection error/validasi 422 |
| **Validasi 422** | Slug tidak unik atau field kosong dikembalikan server dan ditampilkan ke user |

---

## Struktur File

```
T6-week11/
├── post_manager.py
├── README.md
└── screenshots/
    ├── daftar-post.png
    ├── detail-post.png
    ├── tambah-post.png
    ├── edit-post.png
    └── hapus-post.png
```

---

## Cara Menjalankan

### Prasyarat

```bash
pip install requests
```

> `tkinter` sudah tersedia di Python 3 standar (Windows/macOS/Linux).

### Jalankan

```bash
python post_manager.py
```

---

## Penjelasan Threading

```python
def run_in_thread(fn, on_success, on_error):
    def worker():
        try:
            result = fn()
            root.after(0, lambda: on_success(result))
        except requests.exceptions.Timeout:
            root.after(0, lambda: on_error("⏱ Request timeout."))
        except requests.exceptions.ConnectionError:
            root.after(0, lambda: on_error("🔌 Tidak bisa terhubung."))
        except Exception as exc:
            root.after(0, lambda: on_error(str(exc)))

    threading.Thread(target=worker, daemon=True).start()
```

- Semua fungsi `requests.*` dipanggil di dalam `worker()` yang berjalan di thread terpisah.  
- `root.after(0, callback)` memastikan update UI dilakukan di main thread (thread-safe tkinter).

---

## Endpoint yang Digunakan

| Operasi | Method | Endpoint |
|---|---|---|
| Tampilkan semua | GET | `/api/posts` |
| Detail satu post | GET | `/api/posts/{id}` |
| Tambah post | POST | `/api/posts` |
| Edit post | PUT | `/api/posts/{id}` |
| Hapus post | DELETE | `/api/posts/{id}` |

---

## Screenshots

### 1. Daftar Posts
![Daftar Posts](screenshots/daftar-post.png)

### 2. Detail Post
![Detail Post](screenshots/detail-post.png)

### 3. Tambah Post
![Tambah Post](screenshots/tambah-post.png)

### 4. Edit Post
![Edit Post](screenshots/edit-post.png)

### 5. Hapus Post (Konfirmasi)
![Hapus Post](screenshots/hapus-post.png)

---

## Catatan

- Field **slug harus unik**; jika duplikat, server mengembalikan HTTP 422 dan pesan error langsung ditampilkan ke user.
- Tombol **Edit** dan **Hapus** hanya aktif setelah memilih baris di tabel.
- Semua HTTP error (4xx/5xx) ditangani oleh `raise_for_status()` dan ditampilkan sebagai pesan error.