# -*- coding: utf-8 -*-
"""
AVL 트리 스테가노그래피 – 완벽판 (시연 + 품질 분석 + 시각화 수정)
"""

import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from PIL import Image, ImageTk
import numpy as np
import threading
import time
import gc
import math
from collections import deque
from dataclasses import dataclass
from typing import Optional, Tuple


@dataclass
class AVLNode:
    key: int
    pos: Tuple[int, int]
    left: Optional["AVLNode"] = None
    right: Optional["AVLNode"] = None
    height: int = 1


class AVLTree:
    def __init__(self, visualizer=None):
        self.viz = visualizer
        self.counts = {"LL": 0, "RR": 0, "LR": 0, "RL": 0}
        self.last_rotation_type = None
        self.last_rotation_node = None
        self.insert_count = 0

    def _h(self, n):
        return n.height if n else 0

    def _upd(self, n):
        if n:
            n.height = 1 + max(self._h(n.left), self._h(n.right))

    def _trigger(self, typ, node):
        """회전 발생 시 노드 정보 저장"""
        self.counts[typ] += 1
        self.last_rotation_type = typ
        self.last_rotation_node = node.key
        
        total = sum(self.counts.values())
        # 10000회마다 해당 노드에서 회전 애니메이션
        if self.viz and total % 10000 == 0:
            self.viz.show_rotation_at_node(typ, node.key)

    def _right_rot(self, y):
        self._trigger("LL", y)
        x = y.left
        y.left, x.right = x.right, y
        self._upd(y)
        self._upd(x)
        return x

    def _left_rot(self, x):
        self._trigger("RR", x)
        y = x.right
        x.right, y.left = y.left, x
        self._upd(x)
        self._upd(y)
        return y

    def insert(self, root, key, pos):
        if not root:
            new_node = AVLNode(key, pos)
            self.insert_count += 1
            # 5000개마다 트리 화면 업데이트 (빈도 증가)
            if self.viz and self.insert_count % 5000 == 0:
                self.viz.update_tree_incremental()
            return new_node
            
        if key < root.key:
            root.left = self.insert(root.left, key, pos)
        else:
            root.right = self.insert(root.right, key, pos)

        self._upd(root)
        bal = self._h(root.left) - self._h(root.right)

        if bal > 1:
            if key < root.left.key:
                return self._right_rot(root)
            self._trigger("LR", root.left)
            root.left = self._left_rot(root.left)
            return self._right_rot(root)
        if bal < -1:
            if key >= root.right.key:
                return self._left_rot(root)
            self._trigger("RL", root.right)
            root.right = self._right_rot(root.right)
            return self._left_rot(root)
        return root

    def level_order(self, root):
        if not root:
            return []
        q, res = deque([root]), []
        while q:
            n = q.popleft()
            res.append(n.pos)
            if n.left:
                q.append(n.left)
            if n.right:
                q.append(n.right)
        return res


# ---------------------------------------------------------
# [수정됨] TreeVisualizer 클래스
# ---------------------------------------------------------
class TreeVisualizer:
    def __init__(self, canvas, app):
        self.canvas = canvas
        self.app = app
        self.MAX_DEPTH = 5  # GUI 표시 최대 깊이
        self.drawn_nodes = {} # Key: (oval_id, text_id, x, y)
        self.last_update_time = 0
        self.pending_rotation = None

    def schedule_rotation(self, rot_type, node_key):
        self.pending_rotation = (rot_type, node_key)

    def show_pending_rotation(self):
        if self.pending_rotation:
            rot_type, node_key = self.pending_rotation
            self.pending_rotation = None
            self.show_rotation_at_node(rot_type, node_key)

    def update_tree_incremental(self):
        """트리 화면 갱신 (지우고 다시 그리기)"""
        current_time = time.time()
        # 너무 잦은 업데이트 방지 (0.05초)
        if current_time - self.last_update_time < 0.05:
            return
        
        self.last_update_time = current_time
        
        # 현재 루트가 없으면 리턴
        if not self.app.current_root:
            return
        
        # 캔버스와 좌표 저장소 초기화 (중요: 위치가 바뀌므로 매번 초기화)
        self.clear()
        
        w = max(self.canvas.winfo_width(), 1000)
        h = max(self.canvas.winfo_height(), 700)
        
        r = 22
        dx = w // 4
        gap = 120
        
        # 재귀적으로 그리기
        self._draw_recursive(self.app.current_root, w // 2, 100, dx, r, gap, 0)
        self.update_stats()

    def show_rotation_at_node(self, rot_type, node_key):
        """회전 애니메이션 표시"""
        # 먼저 화면을 최신 상태로 갱신하여 노드의 정확한 위치 파악
        self.update_tree_incremental() 

        colors = {"LL": "#58a6ff", "RR": "#ff6b6b", "LR": "#ffa657", "RL": "#39ff14"}
        names = {"LL": "우회전↻", "RR": "좌회전↺", "LR": "좌-우↗", "RL": "우-좌↖"}
        
        color = colors.get(rot_type, "white")
        name = names.get(rot_type, rot_type)
        
        if node_key in self.drawn_nodes:
            oval_id, text_id, nx, ny = self.drawn_nodes[node_key]
            
            size = 50
            # 기존 애니메이션 삭제
            self.canvas.delete("rot_anim")
            
            # 회전 효과 원
            self.canvas.create_oval(
                nx - size, ny - size, nx + size, ny + size,
                outline=color, width=6, tags="rot_anim"
            )
            
            # 텍스트
            self.canvas.create_text(
                nx, ny - size - 20, text=f"{rot_type} {name}",
                fill=color, font=("맑은 고딕", 14, "bold"), tags="rot_anim"
            )
            
            # 해당 노드 강조
            self.canvas.itemconfig(oval_id, outline=color, width=5)
            self.canvas.update()
            
            # 잠시 대기 (시각적 확인용)
            time.sleep(0.05)
            
            # 애니메이션 정리
            self.canvas.delete("rot_anim")
            self.canvas.itemconfig(oval_id, outline="#fff", width=3)
        
        self.update_stats()

    def clear(self):
        self.canvas.delete("all")
        self.drawn_nodes.clear()

    def update_stats(self):
        self.canvas.delete("stats")
        if self.app.tree:
            w = self.canvas.winfo_width()
            c = self.app.tree.counts
            total = sum(c.values())
            
            full_depth = self._depth(self.app.current_root) if self.app.current_root else 0
            
            info = f"LL:{c['LL']:,} | RR:{c['RR']:,} | LR:{c['LR']:,} | RL:{c['RL']:,} | 총:{total:,}회"
            self.canvas.create_text(
                w // 2, 30, text=info, fill="#ffd60a", 
                font=("맑은 고딕", 15, "bold"), tags="stats"
            )
            
            depth_info = f"표시 깊이: {min(full_depth, self.MAX_DEPTH)} / 전체 트리 깊이: {full_depth:,}"
            self.canvas.create_text(
                w // 2, 55, text=depth_info, fill="#00ffaa",
                font=("맑은 고딕", 13, "bold"), tags="stats"
            )

    def redraw(self):
        """최종 완료 시 호출"""
        self.update_tree_incremental()

    def _draw_recursive(self, node, x, y, dx, r, gap, depth):
        if not node:
            return
            
        if depth >= self.MAX_DEPTH:
            if depth == self.MAX_DEPTH:
                self.canvas.create_text(
                    x, y, text="▼", fill="#888", 
                    font=("맑은 고딕", 30), tags="overflow"
                )
            return

        # 선 먼저 그리기 (노드 뒤로 가도록)
        if node.left:
            child_x = x - dx
            child_y = y + gap
            self.canvas.create_line(x, y + r, child_x, child_y - r, fill="#4a9eff", width=2)
            self._draw_recursive(node.left, child_x, child_y, dx * 0.6, r, gap, depth + 1)
        
        if node.right:
            child_x = x + dx
            child_y = y + gap
            self.canvas.create_line(x, y + r, child_x, child_y - r, fill="#ff4a6b", width=2)
            self._draw_recursive(node.right, child_x, child_y, dx * 0.6, r, gap, depth + 1)

        # 노드 그리기
        self._add_node(node, x, y, r, depth)

    def _add_node(self, node, x, y, r, depth):
        colors = ["#ff0066", "#ff6b6b", "#ffa657", "#ffd60a", "#39ff14", "#00ffaa"]
        fill = colors[min(depth, 5)]
        
        oval = self.canvas.create_oval(
            x - r, y - r, x + r, y + r, 
            fill=fill, outline="#fff", width=3, tags="node"
        )
        text = self.canvas.create_text(
            x, y, text=str(node.key), fill="black", 
            font=("Consolas", 14, "bold"), tags="node"
        )
        
        # 좌표와 ID 저장 (애니메이션용)
        self.drawn_nodes[node.key] = (oval, text, x, y)

    def _depth(self, n, d=0):
        if not n:
            return d - 1
        return max(self._depth(n.left, d + 1), self._depth(n.right, d + 1))


# ---------------------------------------------------------
# 품질 분석 함수들
# ---------------------------------------------------------
def calculate_psnr(original, modified):
    """PSNR 계산"""
    mse = np.mean((original.astype(float) - modified.astype(float)) ** 2)
    if mse == 0:
        return float('inf')
    return 20 * math.log10(255.0 / math.sqrt(mse))


def calculate_mse(original, modified):
    """MSE 계산"""
    return np.mean((original.astype(float) - modified.astype(float)) ** 2)


def calculate_ssim(img1, img2):
    """간단한 SSIM 계산"""
    C1 = (0.01 * 255) ** 2
    C2 = (0.03 * 255) ** 2
    
    img1 = img1.astype(float)
    img2 = img2.astype(float)
    
    mu1 = img1.mean()
    mu2 = img2.mean()
    
    sigma1_sq = img1.var()
    sigma2_sq = img2.var()
    sigma12 = np.mean((img1 - mu1) * (img2 - mu2))
    
    ssim = ((2 * mu1 * mu2 + C1) * (2 * sigma12 + C2)) / \
           ((mu1**2 + mu2**2 + C1) * (sigma1_sq + sigma2_sq + C2))
    
    return ssim


class AVLSteganographyApp:
    def __init__(self):
        self.win = tk.Tk()
        self.win.title("AVL 트리 스테가노그래피 – 노드 회전 시연")
        self.win.geometry("1800x950")
        self.win.configure(bg="#0d1117")

        self.cover_arr = None
        self.secret_img = None
        self.stego_arr = None
        self.current_root = None
        self.tree = None
        self.original_bits = None

        self._build_ui()
        self.viz = TreeVisualizer(self.tree_canvas, self)

    def _build_ui(self):
        top = tk.Frame(self.win, bg="#161b22", pady=20)
        top.pack(fill="x")
        tk.Label(
            top,
            text="AVL 트리 스테가노그래피 – 노드별 회전 시연",
            font=("맑은 고딕", 30, "bold"),
            fg="#39ff14",
            bg="#161b22",
        ).pack()

        btns = tk.Frame(self.win, bg="#161b22", pady=15)
        btns.pack()
        tk.Button(
            btns,
            text="커버 이미지",
            command=self.load_cover,
            bg="#1f6feb",
            fg="white",
            width=15,
            height=2,
            font=("bold", 13),
        ).grid(row=0, column=0, padx=20)
        tk.Button(
            btns,
            text="비밀 이미지",
            command=self.load_secret,
            bg="#d6246a",
            fg="white",
            width=15,
            height=2,
            font=("bold", 13),
        ).grid(row=0, column=1, padx=20)
        tk.Button(
            btns,
            text="숨기기 시작!",
            command=self.start,
            bg="#ff0033",
            fg="white",
            width=25,
            height=2,
            font=("bold", 16),
        ).grid(row=0, column=2, padx=50)
        tk.Button(
            btns,
            text="추출 검증",
            command=self.extract,
            bg="#8b00ff",
            fg="white",
            width=15,
            height=2,
            font=("bold", 13),
        ).grid(row=0, column=3, padx=20)

        self.progress = ttk.Progressbar(self.win, mode="determinate")
        self.progress.pack(fill="x", padx=40, pady=10)

        main = tk.Frame(self.win, bg="#0d1117")
        main.pack(fill="both", expand=True, padx=30, pady=10)

        left = tk.Frame(main, bg="#0d1117", width=450)
        left.pack(side="left", fill="y")
        left.pack_propagate(False)

        tk.Label(
            left, text="회전 통계", font=("맑은 고딕", 20, "bold"), fg="#39ff14", bg="#0d1117"
        ).pack(pady=15)

        self.rot_labels = {}
        for typ, (color, name) in [
            ("LL", ("#58a6ff", "우회전")),
            ("RR", ("#ff6b6b", "좌회전")),
            ("LR", ("#ffa657", "좌-우")),
            ("RL", ("#39ff14", "우-좌")),
        ]:
            f = tk.Frame(left, bg="#21262d", pady=6)
            f.pack(fill="x", padx=15, pady=4)
            tk.Label(f, text=f"{typ} {name}", fg=color, bg="#21262d", font=("맑은 고딕", 13)).pack(
                side="left", padx=10
            )
            lbl = tk.Label(f, text="0", fg="white", bg="#21262d", font=("Consolas", 16))
            lbl.pack(side="right", padx=10)
            self.rot_labels[typ] = lbl

        self.total_lbl = tk.Label(
            left, text="총 회전: 0", fg="#ffd60a", bg="#0d1117", font=("맑은 고딕", 15, "bold")
        )
        self.total_lbl.pack(pady=10)
        
        self.depth_lbl = tk.Label(
            left, text="전체 트리 깊이: 0", fg="#00ffaa", bg="#0d1117", font=("맑은 고딕", 14, "bold")
        )
        self.depth_lbl.pack(pady=5)

        tk.Label(
            left,
            text="스테고 품질 분석",
            font=("맑은 고딕", 18, "bold"),
            fg="#00ffaa",
            bg="#0d1117",
        ).pack(pady=(20, 10))
        
        self.quality_frame = tk.Frame(left, bg="#161b22", relief="solid", bd=2)
        self.quality_frame.pack(fill="x", padx=15, pady=10)
        
        self.psnr_lbl = tk.Label(
            self.quality_frame, text="PSNR: -", fg="white", bg="#161b22",
            font=("Consolas", 14), anchor="w"
        )
        self.psnr_lbl.pack(fill="x", padx=10, pady=5)
        
        self.mse_lbl = tk.Label(
            self.quality_frame, text="MSE: -", fg="white", bg="#161b22",
            font=("Consolas", 14), anchor="w"
        )
        self.mse_lbl.pack(fill="x", padx=10, pady=5)
        
        self.ssim_lbl = tk.Label(
            self.quality_frame, text="SSIM: -", fg="white", bg="#161b22",
            font=("Consolas", 14), anchor="w"
        )
        self.ssim_lbl.pack(fill="x", padx=10, pady=5)
        
        self.quality_status_lbl = tk.Label(
            self.quality_frame, text="품질: -", fg="#ffd60a", bg="#161b22",
            font=("맑은 고딕", 14, "bold"), anchor="w"
        )
        self.quality_status_lbl.pack(fill="x", padx=10, pady=5)

        tk.Label(
            left, text="스테고 이미지", font=("맑은 고딕", 16), fg="#ffd60a", bg="#0d1117"
        ).pack(pady=(20, 10))
        self.stego_canvas = tk.Canvas(left, width=420, height=420, bg="#161b22")
        self.stego_canvas.pack()

        right = tk.Frame(main, bg="#0d1117")
        right.pack(side="right", fill="both", expand=True)

        tk.Label(
            right,
            text="AVL 트리 실시간 시각화 (깊이 5단계까지 표시 / 10000회마다 회전)",
            font=("맑은 고딕", 18, "bold"),
            fg="#39ff14",
            bg="#0d1117",
        ).pack(pady=10)

        tree_box = tk.Frame(right)
        tree_box.pack(fill="both", expand=True)
        self.tree_canvas = tk.Canvas(tree_box, bg="#0f0f1f")
        self.tree_canvas.pack(side="left", fill="both", expand=True)

        vs = tk.Scrollbar(tree_box, orient="vertical", command=self.tree_canvas.yview)
        vs.pack(side="right", fill="y")
        hs = tk.Scrollbar(right, orient="horizontal", command=self.tree_canvas.xview)
        hs.pack(side="bottom", fill="x")
        self.tree_canvas.configure(yscrollcommand=vs.set, xscrollcommand=hs.set)

        self.status = tk.Label(
            self.win,
            text="준비 완료 – 깊이 5단계 표시 / 10000회전마다 노드 회전 애니메이션",
            fg="#39ff14",
            bg="#161b22",
            font=("맑은 고딕", 13),
            pady=10,
        )
        self.status.pack(side="bottom", fill="x")

    def load_cover(self):
        p = filedialog.askopenfilename(filetypes=[("Image", "*.png *.jpg *.jpeg *.bmp")])
        if p:
            img = Image.open(p).convert("RGB")
            self.cover_arr = np.array(img)
            del img
            gc.collect()
            self.status.config(text=f"커버 로드: {self.cover_arr.shape[1]}×{self.cover_arr.shape[0]}")

    def load_secret(self):
        p = filedialog.askopenfilename(filetypes=[("Image", "*.png *.jpg *.jpeg *.bmp")])
        if p:
            self.secret_img = Image.open(p).convert("RGB")
            self.status.config(text=f"비밀 로드: {self.secret_img.size}")

    def start(self):
        if self.cover_arr is None or self.secret_img is None:
            messagebox.showerror("오류", "커버와 비밀 이미지를 모두 선택하세요")
            return

        self.progress["value"] = 0
        self.status.config(text="작업 시작... 10000회전마다 노드 회전 표시")

        def job():
            start_time = time.time()
            
            h, w = self.cover_arr.shape[:2]
            secret_resized = self.secret_img.resize((w, h), Image.LANCZOS)
            payload = len(secret_resized.tobytes()).to_bytes(4, "big") + secret_resized.tobytes()
            bits = "".join(f"{b:08b}" for b in payload)
            self.original_bits = bits

            tree = AVLTree(self.viz)
            self.tree = tree
            root = None
            total = h * w

            for i, (y, x) in enumerate(((yy, xx) for yy in range(h) for xx in range(w)), 1):
                root = tree.insert(root, int(self.cover_arr[y, x, 1]), (x, y))
                self.current_root = root
                
                # 진행률 업데이트
                if i % 10000 == 0:
                    prog = (i / total) * 50
                    self.win.after(0, lambda p=prog: self.progress.config(value=p))
                
                # 20000개마다 예약된 회전 애니메이션 표시
                if i % 20000 == 0 and self.viz.pending_rotation:
                    self.win.after(0, self.viz.show_pending_rotation)

            order = tree.level_order(root)
            stego = self.cover_arr.copy()
            bit_idx = 0

            for px, py in order:
                if bit_idx + 8 > len(bits):
                    break
                g_val = self.cover_arr[py, px, 1]
                ch_r = 0 if (g_val & 3) in (0, 3) else 2
                ch_b = 2 if (g_val & 3) in (0, 3) else 0
                
                stego[py, px, ch_r] = (stego[py, px, ch_r] & 0xF0) | int(bits[bit_idx : bit_idx + 4], 2)
                stego[py, px, ch_b] = (stego[py, px, ch_b] & 0xF0) | int(bits[bit_idx + 4 : bit_idx + 8], 2)
                bit_idx += 8

            self.stego_arr = stego
            
            psnr = calculate_psnr(self.cover_arr, stego)
            mse = calculate_mse(self.cover_arr, stego)
            ssim = calculate_ssim(self.cover_arr, stego)
            
            elapsed = time.time() - start_time

            self.win.after(0, self.finish, elapsed, psnr, mse, ssim)

        threading.Thread(target=job, daemon=True).start()

    def finish(self, elapsed, psnr, mse, ssim):
        self.progress["value"] = 100
        self.viz.redraw()

        img = Image.fromarray(self.stego_arr).resize((420, 420), Image.LANCZOS)
        self.stego_photo = ImageTk.PhotoImage(img)
        self.stego_canvas.create_image(0, 0, anchor="nw", image=self.stego_photo)

        for k in self.rot_labels:
            self.rot_labels[k].config(text=f"{self.tree.counts[k]:,}")
        total = sum(self.tree.counts.values())
        self.total_lbl.config(text=f"총 회전: {total:,}")
        
        if self.current_root:
            full_depth = self.viz._depth(self.current_root)
            self.depth_lbl.config(text=f"전체 트리 깊이: {full_depth:,}")

        self.psnr_lbl.config(text=f"PSNR: {psnr:.2f} dB")
        self.mse_lbl.config(text=f"MSE: {mse:.4f}")
        self.ssim_lbl.config(text=f"SSIM: {ssim:.4f}")
        
        if psnr > 40:
            quality = "완벽"
            qcolor = "#39ff14"
        elif psnr > 35:
            quality = "우수"
            qcolor = "#ffd60a"
        else:
            quality = "양호"
            qcolor = "#ffa657"
        
        self.quality_status_lbl.config(text=f"품질: {quality}", fg=qcolor)

        self.status.config(text=f"완료! {elapsed:.1f}초 | PSNR: {psnr:.2f} dB | 트리 깊이: {full_depth}")
        
        messagebox.showinfo(
            "완료",
            f"숨김 완료!\n\n"
            f"소요 시간: {elapsed:.1f}초\n"
            f"총 회전: {total:,}회\n"
            f"전체 트리 깊이: {full_depth}\n\n"
            f"=== 품질 분석 ===\n"
            f"PSNR: {psnr:.2f} dB\n"
            f"MSE: {mse:.4f}\n"
            f"SSIM: {ssim:.4f}\n"
            f"품질: {quality}"
        )

    def extract(self):
        if self.stego_arr is None or self.original_bits is None:
            messagebox.showerror("오류", "먼저 숨김 작업을 수행하세요")
            return

        self.status.config(text="추출 검증 중...")
        self.progress["value"] = 0

        def job():
            try:
                tree = AVLTree()
                root = None
                h, w = self.stego_arr.shape[:2]
                
                for y in range(h):
                    for x in range(w):
                        root = tree.insert(root, int(self.stego_arr[y, x, 1]), (x, y))

                order = tree.level_order(root)
                extracted = []

                for px, py in order:
                    g_val = self.stego_arr[py, px, 1]
                    ch_r = 0 if (g_val & 3) in (0, 3) else 2
                    ch_b = 2 if (g_val & 3) in (0, 3) else 0
                    
                    val_r = self.stego_arr[py, px, ch_r] & 0x0F
                    val_b = self.stego_arr[py, px, ch_b] & 0x0F
                    extracted.append(f"{val_r:04b}{val_b:04b}")

                extracted_str = "".join(extracted)[: len(self.original_bits)]
                
                match_count = sum(1 for a, b in zip(self.original_bits, extracted_str) if a == b)
                accuracy = (match_count / len(self.original_bits)) * 100

                size_bytes = int(extracted_str[:32], 2)
                max_bytes = (len(extracted_str) - 32) // 8
                
                if size_bytes > 0 and size_bytes <= max_bytes:
                    data_bits = extracted_str[32 : 32 + size_bytes * 8]
                    data = bytes(int(data_bits[i : i + 8], 2) for i in range(0, len(data_bits), 8))
                    extracted_img = Image.frombytes("RGB", (w, h), data)
                    
                    original_resized = self.secret_img.resize((w, h), Image.LANCZOS)
                    psnr = calculate_psnr(np.array(original_resized), np.array(extracted_img))
                    
                    self.win.after(0, self.show_extracted, extracted_img, accuracy, psnr)
                else:
                    self.win.after(0, lambda: messagebox.showinfo("검증 결과", f"비트 정확도: {accuracy:.2f}%"))

                self.win.after(0, lambda: self.progress.config(value=100))
                self.win.after(0, lambda: self.status.config(text="추출 완료"))

            except Exception as e:
                self.win.after(0, lambda: messagebox.showerror("오류", f"추출 실패: {str(e)}"))
                self.win.after(0, lambda: self.progress.config(value=0))

        threading.Thread(target=job, daemon=True).start()

    def show_extracted(self, extracted_img, accuracy, psnr):
        win = tk.Toplevel(self.win)
        win.title("추출 결과 검증")
        win.geometry("1300x750")
        win.configure(bg="#0d1117")

        tk.Label(
            win,
            text="비밀 이미지 추출 검증",
            font=("맑은 고딕", 26, "bold"),
            fg="#39ff14",
            bg="#0d1117",
        ).pack(pady=20)

        frame = tk.Frame(win, bg="#0d1117")
        frame.pack(fill="both", expand=True, padx=20, pady=10)

        left = tk.Frame(frame, bg="#0d1117")
        left.pack(side="left", fill="both", expand=True, padx=10)
        tk.Label(left, text="원본 비밀 이미지", font=("맑은 고딕", 16, "bold"), fg="#58a6ff", bg="#0d1117").pack(
            pady=10
        )
        c1 = tk.Canvas(left, width=550, height=550, bg="#161b22")
        c1.pack()
        img1 = self.secret_img.resize((550, 550), Image.LANCZOS)
        p1 = ImageTk.PhotoImage(img1)
        c1.create_image(0, 0, anchor="nw", image=p1)
        c1.image = p1

        right = tk.Frame(frame, bg="#0d1117")
        right.pack(side="right", fill="both", expand=True, padx=10)
        tk.Label(
            right, text="추출된 이미지", font=("맑은 고딕", 16, "bold"), fg="#ff6b6b", bg="#0d1117"
        ).pack(pady=10)
        c2 = tk.Canvas(right, width=550, height=550, bg="#161b22")
        c2.pack()
        img2 = extracted_img.resize((550, 550), Image.LANCZOS)
        p2 = ImageTk.PhotoImage(img2)
        c2.create_image(0, 0, anchor="nw", image=p2)
        c2.image = p2

        stats = tk.Frame(win, bg="#161b22", bd=3, relief="solid")
        stats.pack(fill="x", padx=20, pady=20)
        
        result_text = f"비트 정확도: {accuracy:.2f}%  |  추출 PSNR: {psnr:.2f} dB"
        if accuracy == 100:
            result_text += "  |  ✓ 완벽 복원!"
            result_color = "#39ff14"
        else:
            result_color = "#ffa657"
        
        tk.Label(
            stats, text=result_text, font=("맑은 고딕", 18, "bold"), 
            fg=result_color, bg="#161b22", pady=15
        ).pack()

    def run(self):
        self.win.mainloop()


if __name__ == "__main__":
    AVLSteganographyApp().run()