#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
DVD VOB to MP4 Converter - Simple Version
DVDのVOBファイルを名前順に結合してMP4に変換する

Requirements:
- Python 3.7+
- ffmpeg (PATHに追加されているか、手動でパス指定)
- tkinter (Python標準ライブラリ)
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import os
import sys
import subprocess
import threading
import re
import shutil
import tempfile
import time
from pathlib import Path
from typing import List


class SimpleVOB2MP4Converter:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("🎬 DVD VOB to MP4 Converter")
        self.root.geometry("800x600")
        self.root.minsize(700, 500)
        
        # アイコンを設定
        self.set_icon()
        
        # アプリケーション状態
        self.selected_folder = ""
        self.vob_files = []
        self.ffmpeg_path = ""
        self.converting = False
        
        # GUI要素の参照
        self.widgets = {}
        
        # UIの初期化
        self.create_ui()
        self.detect_ffmpeg()
        self.center_window()

    def set_icon(self):
        """アプリケーションアイコンを設定"""
        try:
            # アプリケーションと同じディレクトリでpikupikun.pngを探す
            script_dir = os.path.dirname(os.path.abspath(__file__))
            icon_path = os.path.join(script_dir, "pikupikun.png")
            
            if os.path.exists(icon_path):
                # PNG画像を読み込み
                photo = tk.PhotoImage(file=icon_path)
                self.root.iconphoto(True, photo)
                # 参照を保持（ガベージコレクション回避）
                self.icon_photo = photo
            else:
                # アイコンファイルが見つからない場合はログに記録
                print(f"アイコンファイルが見つかりません: {icon_path}")
                
        except Exception as e:
            # エラーが発生してもアプリケーション起動は継続
            print(f"アイコン設定エラー: {e}")

    def create_ui(self):
        """UIを作成"""
        # メインフレーム
        main_frame = ttk.Frame(self.root, padding="20")
        main_frame.grid(row=0, column=0, sticky="nsew")
        
        # グリッドの重み設定
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        
        # タイトル
        title_label = ttk.Label(main_frame, text="🎬 DVD VOB to MP4 Converter", 
                               font=("Arial", 16, "bold"))
        title_label.grid(row=0, column=0, pady=(0, 20))
        
        # フォルダ選択
        folder_frame = ttk.LabelFrame(main_frame, text="📁 DVDフォルダ選択", padding="15")
        folder_frame.grid(row=1, column=0, sticky="ew", pady=(0, 15))
        folder_frame.columnconfigure(0, weight=1)
        
        ttk.Button(folder_frame, text="📂 フォルダを選択", 
                  command=self.select_folder).grid(row=0, column=0, pady=(0, 10))
        
        self.widgets['folder_info'] = ttk.Label(folder_frame, text="フォルダが選択されていません", 
                                               foreground="gray")
        self.widgets['folder_info'].grid(row=1, column=0)
        
        # FFmpeg設定
        ffmpeg_frame = ttk.LabelFrame(main_frame, text="⚙️ FFmpeg設定", padding="15")
        ffmpeg_frame.grid(row=2, column=0, sticky="ew", pady=(0, 15))
        ffmpeg_frame.columnconfigure(1, weight=1)
        
        ttk.Label(ffmpeg_frame, text="FFmpegパス:").grid(row=0, column=0, sticky="w")
        
        self.widgets['ffmpeg_entry'] = ttk.Entry(ffmpeg_frame)
        self.widgets['ffmpeg_entry'].grid(row=0, column=1, sticky="ew", padx=(10, 10))
        
        ttk.Button(ffmpeg_frame, text="参照", 
                  command=self.browse_ffmpeg).grid(row=0, column=2)
        
        self.widgets['ffmpeg_status'] = ttk.Label(ffmpeg_frame, text="")
        self.widgets['ffmpeg_status'].grid(row=1, column=0, columnspan=3, sticky="w", pady=(5, 0))
        
        # 出力設定
        output_frame = ttk.LabelFrame(main_frame, text="💾 出力設定", padding="15")
        output_frame.grid(row=3, column=0, sticky="ew", pady=(0, 15))
        output_frame.columnconfigure(1, weight=1)
        
        ttk.Label(output_frame, text="出力ファイル:").grid(row=0, column=0, sticky="w")
        
        self.widgets['output_var'] = tk.StringVar()
        self.widgets['output_entry'] = ttk.Entry(output_frame, 
                                                textvariable=self.widgets['output_var'])
        self.widgets['output_entry'].grid(row=0, column=1, sticky="ew", padx=(10, 10))
        
        ttk.Button(output_frame, text="参照", 
                  command=self.browse_output).grid(row=0, column=2)
        
        # 変換モード選択
        ttk.Label(output_frame, text="変換モード:").grid(row=1, column=0, sticky="w", pady=(10, 0))
        
        self.widgets['mode_var'] = tk.StringVar(value="copy")
        mode_frame = ttk.Frame(output_frame)
        mode_frame.grid(row=1, column=1, sticky="w", padx=(10, 0), pady=(10, 0))
        
        ttk.Radiobutton(mode_frame, text="高速（コピー）", 
                       variable=self.widgets['mode_var'], value="copy").grid(row=0, column=0, sticky="w")
        ttk.Radiobutton(mode_frame, text="高品質（再エンコード）", 
                       variable=self.widgets['mode_var'], value="encode").grid(row=0, column=1, sticky="w", padx=(20, 0))
        
        # 変換ボタン
        self.widgets['convert_button'] = ttk.Button(main_frame, text="🚀 変換開始", 
                                                   command=self.start_conversion)
        self.widgets['convert_button'].grid(row=4, column=0, pady=20)
        self.widgets['convert_button'].config(state="disabled")
        
        # プログレス
        progress_frame = ttk.Frame(main_frame)
        progress_frame.grid(row=5, column=0, sticky="ew", pady=(0, 15))
        progress_frame.columnconfigure(0, weight=1)
        
        self.widgets['progress'] = ttk.Progressbar(progress_frame, mode='indeterminate')
        self.widgets['progress'].grid(row=0, column=0, sticky="ew")
        
        self.widgets['progress_label'] = ttk.Label(progress_frame, text="")
        self.widgets['progress_label'].grid(row=1, column=0)
        
        # ログ
        log_frame = ttk.LabelFrame(main_frame, text="📝 ログ", padding="10")
        log_frame.grid(row=6, column=0, sticky="nsew", pady=(0, 0))
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        main_frame.rowconfigure(6, weight=1)
        
        self.widgets['log_text'] = tk.Text(log_frame, height=8, wrap=tk.WORD)
        self.widgets['log_text'].grid(row=0, column=0, sticky="nsew")
        
        log_scrollbar = ttk.Scrollbar(log_frame, orient="vertical", 
                                     command=self.widgets['log_text'].yview)
        log_scrollbar.grid(row=0, column=1, sticky="ns")
        self.widgets['log_text'].configure(yscrollcommand=log_scrollbar.set)

    def center_window(self):
        """ウィンドウを中央に配置"""
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')

    def log_message(self, message: str):
        """ログメッセージを追加"""
        timestamp = time.strftime("%H:%M:%S")
        formatted_message = f"[{timestamp}] {message}\n"
        
        def update_log():
            self.widgets['log_text'].insert(tk.END, formatted_message)
            self.widgets['log_text'].see(tk.END)
            
        if threading.current_thread() == threading.main_thread():
            update_log()
        else:
            self.root.after(0, update_log)

    def update_progress(self, text: str = "", start: bool = False, stop: bool = False):
        """プログレスを更新"""
        def update():
            if start:
                self.widgets['progress'].start()
            elif stop:
                self.widgets['progress'].stop()
            self.widgets['progress_label'].config(text=text)
            
        if threading.current_thread() == threading.main_thread():
            update()
        else:
            self.root.after(0, update)

    def detect_ffmpeg(self):
        """FFmpegを検出"""
        ffmpeg_path = shutil.which("ffmpeg")
        
        if ffmpeg_path:
            self.ffmpeg_path = ffmpeg_path
            self.widgets['ffmpeg_entry'].delete(0, tk.END)
            self.widgets['ffmpeg_entry'].insert(0, ffmpeg_path)
            self.widgets['ffmpeg_status'].config(text="✅ FFmpegが見つかりました", foreground="green")
            self.log_message("FFmpeg検出成功")
        else:
            self.widgets['ffmpeg_status'].config(text="❌ FFmpegが見つかりません", foreground="red")
            self.log_message("FFmpegが見つかりません。パスを手動で指定してください。")

    def browse_ffmpeg(self):
        """FFmpegファイルを参照"""
        filename = filedialog.askopenfilename(
            title="ffmpeg.exe を選択",
            filetypes=[("実行ファイル", "*.exe"), ("全てのファイル", "*.*")]
        )
        if filename:
            self.widgets['ffmpeg_entry'].delete(0, tk.END)
            self.widgets['ffmpeg_entry'].insert(0, filename)
            self.ffmpeg_path = filename
            self.widgets['ffmpeg_status'].config(text="✅ FFmpegパスを設定しました", foreground="green")

    def select_folder(self):
        """フォルダを選択"""
        folder = filedialog.askdirectory(title="DVDフォルダを選択（VOBファイルがあるフォルダ）")
        if folder:
            self.process_folder(folder)

    def process_folder(self, folder_path: str):
        """選択されたフォルダを処理"""
        self.selected_folder = folder_path
        
        # VTSで始まるVOBファイルを検索
        vts_files = []
        try:
            for file in os.listdir(folder_path):
                if (file.upper().startswith('VTS_') and 
                    file.upper().endswith('.VOB') and
                    not file.upper().endswith('_0.VOB')):  # メニューファイルを除外
                    vts_files.append(os.path.join(folder_path, file))
        except Exception as e:
            messagebox.showerror("エラー", f"フォルダの読み込みに失敗しました: {e}")
            return
            
        # 名前順でソート
        self.vob_files = sorted(vts_files)
        
        if self.vob_files:
            folder_name = os.path.basename(folder_path)
            info_text = f"✅ {len(self.vob_files)}個のVTSファイルが見つかりました"
            self.widgets['folder_info'].config(text=info_text, foreground="green")
            
            # デフォルト出力ファイル名を設定
            if not self.widgets['output_var'].get():
                default_output = os.path.join(folder_path, f"{folder_name}.mp4")
                self.widgets['output_var'].set(default_output)
                
            self.widgets['convert_button'].config(state="normal")
            self.log_message(f"フォルダ選択: {folder_path}")
            self.log_message(f"VTSファイル数: {len(self.vob_files)}")
            
            # ファイルリストをログに出力
            for i, vob_file in enumerate(self.vob_files, 1):
                filename = os.path.basename(vob_file)
                self.log_message(f"  {i}: {filename}")
        else:
            self.widgets['folder_info'].config(text="❌ VTSファイルが見つかりません", 
                                             foreground="red")
            self.widgets['convert_button'].config(state="disabled")
            self.log_message("VTSファイルが見つかりませんでした")

    def browse_output(self):
        """出力ファイルを参照"""
        filename = filedialog.asksaveasfilename(
            title="出力ファイルを選択",
            defaultextension=".mp4",
            filetypes=[("MP4ファイル", "*.mp4"), ("全てのファイル", "*.*")]
        )
        if filename:
            self.widgets['output_var'].set(filename)

    def merge_vob_files(self, vob_files: List[str]) -> str:
        """VOBファイルを直接結合して一時ファイルを作成"""
        temp_dir = tempfile.gettempdir()
        merged_file = os.path.join(temp_dir, "merged.vob")
        
        self.log_message("📄 VOBファイルを直接結合中...")
        
        with open(merged_file, 'wb') as output_file:
            for i, vob_file in enumerate(vob_files, 1):
                filename = os.path.basename(vob_file)
                self.log_message(f"  結合中 ({i}/{len(vob_files)}): {filename}")
                
                with open(vob_file, 'rb') as input_file:
                    while True:
                        chunk = input_file.read(1024 * 1024)  # 1MBずつ読み込み
                        if not chunk:
                            break
                        output_file.write(chunk)
                        
        self.log_message("📄 VOBファイル結合完了")
        return merged_file

    def start_conversion(self):
        """変換を開始"""
        if self.converting:
            return
            
        # 入力検証
        if not self.vob_files:
            messagebox.showerror("エラー", "VOBファイルが選択されていません。")
            return
            
        ffmpeg_path = self.widgets['ffmpeg_entry'].get().strip()
        if not ffmpeg_path or not os.path.isfile(ffmpeg_path):
            messagebox.showerror("エラー", "有効なFFmpegパスを指定してください。")
            return
            
        output_file = self.widgets['output_var'].get().strip()
        if not output_file:
            messagebox.showerror("エラー", "出力ファイル名を指定してください。")
            return
        
        # 別スレッドで変換を実行
        self.converting = True
        self.widgets['convert_button'].config(state="disabled", text="変換中...")
        self.update_progress("変換中...", start=True)
        
        conversion_thread = threading.Thread(target=self.conversion_worker, 
                                           args=(ffmpeg_path, output_file), daemon=True)
        conversion_thread.start()

    def conversion_worker(self, ffmpeg_path: str, output_file: str):
        """変換処理ワーカー"""
        try:
            self.log_message("🎬 変換開始")
            self.log_message(f"📁 入力ファイル: {len(self.vob_files)}個のVTSファイル")
            self.log_message(f"💾 出力ファイル: {os.path.basename(output_file)}")
            
            # VOBファイルを直接結合
            merged_vob = self.merge_vob_files(self.vob_files)
            
            # 変換モードに応じてコマンド構築
            mode = self.widgets['mode_var'].get()
            if mode == "encode":
                # 高品質再エンコード（あなたのコマンドベース）
                cmd = [
                    ffmpeg_path,
                    "-i", merged_vob,
                    "-vf", "bwdif,setsar=1",  # インターレース解除、アスペクト比修正
                    "-c:v", "h264_amf",       # AMD AMFエンコーダー
                    "-rc", "cqp",             # 固定品質モード
                    "-qp_i", "21",            # Iフレーム品質
                    "-qp_p", "23",            # Pフレーム品質
                    "-quality", "balanced",   # 品質バランス
                    "-c:a", "aac",            # 音声AAC
                    "-b:a", "160k",           # 音声ビットレート
                    "-movflags", "+faststart", # Web最適化
                    "-y",
                    output_file
                ]
                self.log_message("🎯 高品質再エンコードモード")
            else:
                # 高速コピーモード
                cmd = [
                    ffmpeg_path,
                    "-i", merged_vob,
                    "-c:v", "copy",  # 動画をそのままコピー
                    "-c:a", "copy",  # 音声をそのままコピー
                    "-y",
                    output_file
                ]
                self.log_message("⚡ 高速コピーモード")
            
            self.log_message(f"🔧 実行コマンド: {' '.join(cmd)}")
            
            # FFmpegを実行
            process = subprocess.Popen(cmd, 
                                     stdout=subprocess.PIPE, 
                                     stderr=subprocess.STDOUT, 
                                     universal_newlines=True,
                                     creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0)
            
            # プロセス出力を監視
            while True:
                output = process.stdout.readline()
                if output == '' and process.poll() is not None:
                    break
                if output:
                    self.log_message(output.strip())
            
            # 変換完了確認
            if process.returncode == 0:
                self.log_message("✅ 変換完了")
                
                # 一時ファイルを削除
                try:
                    os.unlink(merged_vob)
                except:
                    pass
                    
                # 成功メッセージ
                def show_success():
                    messagebox.showinfo("完了", f"変換が完了しました！\n\n出力ファイル: {output_file}")
                    
                self.root.after(0, show_success)
            else:
                raise Exception(f"FFmpegがエラー終了しました（終了コード: {process.returncode}）")
                
        except Exception as e:
            error_msg = str(e)
            self.log_message(f"❌ エラー: {error_msg}")
            
            def show_error():
                messagebox.showerror("エラー", f"変換に失敗しました:\n{error_msg}")
                
            self.root.after(0, show_error)
        finally:
            # UIを元に戻す
            self.converting = False
            def reset_ui():
                self.widgets['convert_button'].config(state="normal", text="🚀 変換開始")
                self.update_progress("", stop=True)
                
            self.root.after(0, reset_ui)

    def run(self):
        """アプリケーションを実行"""
        try:
            self.root.mainloop()
        except KeyboardInterrupt:
            pass


def main():
    """メイン関数"""
    try:
        app = SimpleVOB2MP4Converter()
        app.run()
    except Exception as e:
        print(f"アプリケーション起動エラー: {e}")
        messagebox.showerror("起動エラー", f"アプリケーションの起動に失敗しました:\n{e}")


if __name__ == "__main__":
    main()