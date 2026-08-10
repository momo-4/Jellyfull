"""A single-window tkinter GUI for Jellyfull."""

import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from jellyfull import __version__, core, maker
from jellyfull.models import NeoDBItem

METADATA_LANGUAGES: dict[str, str] = {
    "简体中文": "zh-CN",
    "繁體中文": "zh-TW",
    "English": "en-US",
    "日本語": "ja-JP",
    "한국어": "ko-KR",
}


class App:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        root.title(f"Jellyfull {__version__}")
        root.minsize(560, 480)

        self.mode = tk.StringVar(value="movie")
        self.language = tk.StringVar(value="简体中文")
        self.url = tk.StringVar()
        self.path = tk.StringVar()
        self._data: NeoDBItem | None = None

        self._build()

    def _build(self) -> None:
        frm = ttk.Frame(self.root, padding=12)
        frm.pack(fill="both", expand=True)
        frm.columnconfigure(1, weight=1)

        # Media type
        ttk.Label(frm, text="媒体类型").grid(
            row=0, column=0, sticky="w", padx=10, pady=6
        )
        modes = ttk.Frame(frm)
        modes.grid(row=0, column=1, sticky="w", padx=10, pady=6)
        for mode, label in core.MODE_LABELS.items():
            ttk.Radiobutton(modes, text=label, value=mode, variable=self.mode).pack(
                side="left", padx=(0, 12)
            )

        # Metadata language
        ttk.Label(frm, text="元数据语言").grid(
            row=1, column=0, sticky="w", padx=10, pady=6
        )
        self.language_box = ttk.Combobox(
            frm,
            textvariable=self.language,
            values=list(METADATA_LANGUAGES),
            state="readonly",
        )
        self.language_box.grid(row=1, column=1, sticky="w", padx=10, pady=6)
        self.language_box.bind("<<ComboboxSelected>>", self._on_language_changed)

        # URL
        ttk.Label(frm, text="网址").grid(row=2, column=0, sticky="w", padx=10, pady=6)
        ttk.Entry(frm, textvariable=self.url).grid(
            row=2, column=1, columnspan=2, sticky="ew", padx=10, pady=6
        )

        # Fetch button
        self.fetch_btn = ttk.Button(frm, text="获取并预览", command=self._fetch)
        self.fetch_btn.grid(row=3, column=1, sticky="w", padx=10, pady=6)

        # Preview area
        ttk.Label(frm, text="预览").grid(row=4, column=0, sticky="nw", padx=10, pady=6)
        self.preview = tk.Text(frm, height=10, wrap="word", state="disabled")
        self.preview.grid(row=4, column=1, columnspan=2, sticky="nsew", padx=10, pady=6)
        frm.rowconfigure(4, weight=1)

        # Path picker
        ttk.Label(frm, text="路径").grid(row=5, column=0, sticky="w", padx=10, pady=6)
        ttk.Entry(frm, textvariable=self.path, state="readonly").grid(
            row=5, column=1, sticky="ew", padx=10, pady=6
        )
        ttk.Button(frm, text="选择…", command=self._pick_path).grid(
            row=5, column=2, sticky="e", padx=10, pady=6
        )

        # Generate button
        self.make_btn = ttk.Button(
            frm, text="生成 NFO", command=self._make, state="disabled"
        )
        self.make_btn.grid(row=6, column=1, sticky="w", padx=10, pady=6)

        # Status line
        self.status = tk.StringVar(value="就绪")
        ttk.Label(frm, textvariable=self.status, foreground="gray").grid(
            row=7, column=0, columnspan=3, sticky="w", padx=10, pady=6
        )

    # ==== actions ====

    def _pick_path(self) -> None:
        if self.mode.get() == "movie":
            chosen = filedialog.askopenfilename(title="选择电影文件")
        else:
            chosen = filedialog.askdirectory(title="选择剧集文件夹")
        if chosen:
            self.path.set(chosen)

    def _fetch(self) -> None:
        url = self.url.get().strip()
        if not url:
            messagebox.showwarning("Jellyfull", "请先输入网址")
            return
        language = METADATA_LANGUAGES[self.language.get()]
        self.fetch_btn.config(state="disabled")
        self.language_box.config(state="disabled")
        self.status.set("获取中…（未收录条目可能需要等待几秒）")
        threading.Thread(
            target=self._fetch_worker, args=(url, language), daemon=True
        ).start()

    def _fetch_worker(self, url: str, language: str) -> None:
        try:
            data = core.fetch_metadata(url, language=language)
        except Exception as exc:  # surface any network/parse failure to the user
            self.root.after(0, self._fetch_failed, exc)
        else:
            self.root.after(0, self._fetch_done, data)

    def _fetch_done(self, data: NeoDBItem) -> None:
        self._data = data
        self.fetch_btn.config(state="normal")
        self.language_box.config(state="readonly")
        self.make_btn.config(state="normal")
        self.status.set("获取成功，请确认预览并选择路径")
        self._show_preview(data)

    def _fetch_failed(self, exc: Exception) -> None:
        self.fetch_btn.config(state="normal")
        self.language_box.config(state="readonly")
        self.status.set("获取失败")
        messagebox.showerror("Jellyfull", f"获取失败：{exc}")

    def _on_language_changed(self, _event: tk.Event) -> None:
        if self._data is None:
            return

        self._data = None
        self.make_btn.config(state="disabled")
        self.preview.config(state="normal")
        self.preview.delete("1.0", "end")
        self.preview.config(state="disabled")
        self.status.set("语言已更改，请重新获取元数据")

    def _show_preview(self, data: NeoDBItem) -> None:
        lines = [
            f"标题：{data.title}",
            f"原名：{data.orig_title}",
            f"年份：{data.year or ''}",
            f"评分：{data.rating or ''}",
            f"类型：{'、'.join(core.localize_genres(data.genre))}",
            f"导演：{'、'.join(data.director)}",
            f"演员：{'、'.join(data.actor)}",
            "",
            f"简介：{data.description}",
        ]
        self.preview.config(state="normal")
        self.preview.delete("1.0", "end")
        self.preview.insert("1.0", "\n".join(lines))
        self.preview.config(state="disabled")

    def _make(self) -> None:
        if self._data is None:
            messagebox.showwarning("Jellyfull", "请先获取元数据")
            return
        path = self.path.get()
        if not path:
            messagebox.showwarning("Jellyfull", "请先选择文件或文件夹")
            return
        try:
            saved = self._make_with_movie_nfo_resolution(path)
        except Exception as exc:
            self.status.set("生成失败")
            messagebox.showerror("Jellyfull", f"生成失败：{exc}")
            return

        if not saved:
            self.status.set("已取消")
            return

        self.status.set("成功创建 NFO 文件")
        messagebox.showinfo("Jellyfull", "成功创建 NFO 文件")

    def _make_with_movie_nfo_resolution(self, path: str) -> bool:
        assert self._data is not None
        mode = self.mode.get()
        try:
            core.make_nfo(data=self._data, mode=mode, path=path)
            return True
        except maker.MovieNfoConflictError as exc:
            choice = messagebox.askyesnocancel(
                "检测到 movie.nfo",
                "当前目录已经存在 movie.nfo。\n\n"
                "Jellyfin 在独立电影文件夹中会优先读取它，创建同名 NFO 可能不会生效。\n\n"
                f"是：更新现有 {exc.movie_nfo_path}\n"
                f"否：创建 {exc.file_nfo_path}\n"
                "取消：不写入任何文件",
            )
            if choice is None:
                return False

            strategy: maker.MovieNfoConflictStrategy = (
                "use_movie_nfo" if choice else "use_file_nfo"
            )
            core.make_nfo(
                data=self._data,
                mode=mode,
                path=path,
                movie_nfo_conflict=strategy,
            )
            return True


def main() -> None:
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
