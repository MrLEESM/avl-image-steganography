import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from PIL import Image, ImageTk
import numpy as np
import threading
import time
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
    def __init__(self, visualizer=None, visual_mode=False):
        self.viz = visualizer
        self.visual_mode = visual_mode
        self.counts = {"LL": 0, "RR": 0, "LR": 0, "RL": 0}
        
    def _h(self, n):
        return n.height if n else 0

    def _upd(self, n):
        if n:
            n.height = 1 + max(self._h(n.left), self._h(n.right))

    def _trigger_rotation(self, typ, node):
        self.counts[typ] += 1
        
        if self.visual_mode and self.viz:
            if self.viz.get_node_depth(self.viz.root, node) < self.viz.MAX_DEPTH + 1:
                self.viz.animate_rotation(typ, node)

    def _right_rot(self, y):
        self._trigger_rotation("LL", y)
        x = y.left
        y.left, x.right = x.right, y
        self._upd(y)
        self._upd(x)
        return x

    def _left_rot(self, x):
        self._trigger_rotation("RR", x)
        y = x.right
        x.right, y.left = y.left, x
        self._upd(x)
        self._upd(y)
        return y

    def insert(self, root, key, pos):
        if not root:
            return AVLNode(key, pos)
            
        if key < root.key:
            root.left = self.insert(root.left, key, pos)
        else:
            root.right = self.insert(root.right, key, pos)

        self._upd(root)
        bal = self._h(root.left) - self._h(root.right)

        if bal > 1:
            if key < root.left.key: # LL Case
                return self._right_rot(root)
            # LR Case
            self._trigger_rotation("LR", root.left)
            root.left = self._left_rot(root.left)
            return self._right_rot(root)
            
        if bal < -1:
            if key >= root.right.key: # RR Case
                return self._left_rot(root)
            # RL Case
            self._trigger_rotation("RL", root.right)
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


class TreeVisualizer:
    def __init__(self, canvas, app):
        self.canvas = canvas
        self.app = app
        self.root = None
        self.MAX_DEPTH = 5
        self.drawn_nodes = {}

    def set_root(self, root):
        self.root = root

    def get_node_depth(self, root, target_node, depth=0):
        if not root: return 999
        if root == target_node: return depth
        if target_node.key < root.key:
            return self.get_node_depth(root.left, target_node, depth + 1)
        return self.get_node_depth(root.right, target_node, depth + 1)

    def draw_current_tree(self, highlight_node=None, rot_type=None):
        self.canvas.delete("all")
        if not self.root: return

        # 최대한 화면에 맞추기
        w = self.canvas.winfo_width()
        initial_w = max(w, 800) 
        
        NODE_GAP = 80
        
        self._draw_recursive(self.root, initial_w // 2, 80, initial_w // 4, 22, NODE_GAP, 0, highlight_node, rot_type)
        
        bbox = self.canvas.bbox("all") 
        if bbox:
            margin = 50
            self.canvas.config(scrollregion=(bbox[0] - margin, bbox[1] - margin, bbox[2] + margin, bbox[3] + margin))
            
        # 3. 통계 표시
        self._draw_stats()

    def _draw_recursive(self, node, x, y, dx, r, gap, depth, highlight_node, rot_type):
        if not node or depth > self.MAX_DEPTH:
            if node and depth == self.MAX_DEPTH + 1:
                self.canvas.create_text(x, y, text="...", fill="#555")
            return

        # 트리를 최대한 축소
        NEW_DX = dx * 0.6 
        
        if node.left:
            self.canvas.create_line(x, y+r, x-dx, y+gap-r, fill="#4a9eff", width=2)
            self._draw_recursive(node.left, x-dx, y+gap, NEW_DX, r, gap, depth+1, highlight_node, rot_type)
        if node.right:
            self.canvas.create_line(x, y+r, x+dx, y+gap-r, fill="#ff4a6b", width=2)
            self._draw_recursive(node.right, x+dx, y+gap, NEW_DX, r, gap, depth+1, highlight_node, rot_type)

        # 노드 색상
        colors = ["#ff0066", "#ff6b6b", "#ffa657", "#ffd60a", "#39ff14", "#00ffaa"]
        fill_color = colors[min(depth, 5)]
        outline_color = "white"
        width = 2
        
        # 회전/삽입 주인공 노드 강조 
        is_highlight = (highlight_node and node.key == highlight_node.key)
        if is_highlight:
            outline_color = "#ff0033"
            width = 5
            
        # 회전 텍스트 표시 또는 삽입 값 표시
        if rot_type:
            msg = rot_type
            if "회전" in rot_type:
                 if is_highlight or (node.left and node.left.key == highlight_node.key) or (node.right and node.right.key == highlight_node.key):
                    self.canvas.create_text(x, y - 40, text=msg, fill="#ff0033", font=("맑은 고딕", 16, "bold"))
            else:
                if depth == 0:
                    self.canvas.create_text(x, y - 40, text=msg, fill="#00ff99", font=("맑은 고딕", 16, "bold"))

        # 노드 원 및 키 값
        self.canvas.create_oval(x-r, y-r, x+r, y+r, fill=fill_color, outline=outline_color, width=width)
        self.canvas.create_text(x, y, text=str(node.key), font=("Consolas", 10, "bold"))

    def _draw_stats(self):
        if not self.app.vis_tree: return
        c = self.app.vis_tree.counts
        total = sum(c.values())
        info = f"LL: {c['LL']}  RR: {c['RR']}  LR: {c['LR']}  RL: {c['RL']}  (총 {total}회 회전)"
        
        view_w = self.canvas.winfo_width()
        
        view_start_x = self.canvas.canvasx(0)
        view_start_y = self.canvas.canvasy(0)
        
        view_center_x = view_start_x + (view_w / 2)
        view_top_y = view_start_y + 30
        
        self.canvas.delete("stats_text")
        self.canvas.create_text(view_center_x, view_top_y, text=info, fill="#ffd60a", font=("맑은 고딕", 14, "bold"), tags="stats_text")


    def animate_rotation(self, rot_type, node):
        self.draw_current_tree(highlight_node=node, rot_type=f"{rot_type} 회전!")
        self.canvas.update()
        
        time.sleep(0.5)
        
        self.draw_current_tree()
        self.canvas.update()


# 품질 계산 함수
def calculate_metrics(img1, img2):
    arr1 = img1.astype(float)
    arr2 = img2.astype(float)
    
    # MSE
    mse = np.mean((arr1 - arr2) ** 2)
    
    # PSNR
    if mse == 0:
        psnr = 100.0
    else:
        psnr = 20 * math.log10(255.0 / math.sqrt(mse))
        
    return mse, psnr

def calculate_ssim_simple(img1, img2):
    # 간이 SSIM(근사치 계산)
    C1 = (0.01 * 255)**2
    C2 = (0.03 * 255)**2
    arr1 = img1.astype(float)
    arr2 = img2.astype(float)
    
    mu1 = arr1.mean()
    mu2 = arr2.mean()
    sigma1 = arr1.var()
    sigma2 = arr2.var()
    cov = np.mean((arr1 - mu1)*(arr2 - mu2))
    
    ssim = ((2*mu1*mu2 + C1)*(2*cov + C2)) / ((mu1**2 + mu2**2 + C1)*(sigma1 + sigma2 + C2))
    return ssim


# 메인 앱
class AVLApp:
    def __init__(self):
        self.win = tk.Tk()
        self.win.title("AVL 트리 스테가노그래피 (스크롤 가능 시각화)")
        self.win.geometry("1400x900")
        self.win.configure(bg="#1e1e1e")
        
        self.cover_arr = None
        self.secret_img = None
        self.stego_arr = None
        
        self.vis_tree = None
        
        self._setup_ui()
        self.visualizer = TreeVisualizer(self.canvas_tree, self)

    def _setup_ui(self):
        # 헤더
        tk.Label(self.win, text="AVL 스테가노그래피 & 시각화", font=("맑은 고딕", 24, "bold"), bg="#1e1e1e", fg="#00ff99").pack(pady=20)
        
        # 컨트롤 패널
        frame_ctrl = tk.Frame(self.win, bg="#1e1e1e")
        frame_ctrl.pack(pady=10)
        
        btn_style = {"font": ("맑은 고딕", 12, "bold"), "width": 18, "height": 2}
        
        tk.Button(frame_ctrl, text="1. 커버 이미지", command=self.load_cover, bg="#444", fg="white", **btn_style).grid(row=0, column=0, padx=10)
        tk.Button(frame_ctrl, text="2. 비밀 이미지", command=self.load_secret, bg="#444", fg="white", **btn_style).grid(row=0, column=1, padx=10)
        tk.Button(frame_ctrl, text="3. 숨기기 시작", command=self.start_process, bg="#ff0055", fg="white", **btn_style).grid(row=0, column=2, padx=10)
        
        self.btn_download = tk.Button(frame_ctrl, text="4. 스테고 다운로드", command=self.download_stego, bg="#0088ff", fg="white", state="disabled", **btn_style)
        self.btn_download.grid(row=0, column=3, padx=10)

        self.lbl_status = tk.Label(self.win, text="이미지를 로드해주세요.", font=("맑은 고딕", 12), bg="#1e1e1e", fg="#cccccc")
        self.lbl_status.pack(pady=10)

        frame_main = tk.Frame(self.win, bg="#1e1e1e")
        frame_main.pack(fill="both", expand=True, padx=20, pady=10)
        
        # 왼쪽 패널
        frame_left = tk.Frame(frame_main, bg="#252526", width=400)
        frame_left.pack(side="left", fill="y", padx=10)
        frame_left.pack_propagate(False)
        
        tk.Label(frame_left, text="[ 품질 분석 결과 ]", font=("맑은 고딕", 14, "bold"), bg="#252526", fg="#ffd700").pack(pady=15)
        
        self.lbl_metrics = tk.Label(frame_left, text="대기 중...", font=("Consolas", 14), bg="#252526", fg="white", justify="left")
        self.lbl_metrics.pack(pady=10, padx=20, anchor="w")
        
        tk.Label(frame_left, text="[ 스테고 이미지 미리보기 ]", font=("맑은 고딕", 12), bg="#252526", fg="#cccccc").pack(pady=(30, 5))
        self.canvas_img = tk.Canvas(frame_left, bg="#111", width=350, height=350, relief="sunken", bd=1)
        self.canvas_img.pack(pady=5)
        
        # 오른쪽 패널 (트리)
        frame_right = tk.Frame(frame_main, bg="#252526")
        frame_right.pack(side="right", fill="both", expand=True, padx=10)
        
        tk.Label(frame_right, text="AVL 트리 회전 리플레이 (최대 축소 & 스크롤)", font=("맑은 고딕", 14, "bold"), bg="#252526", fg="#00ff99").pack(pady=10)
        
        frame_scroll = tk.Frame(frame_right, bg="#1e1e1e")
        frame_scroll.pack(fill="both", expand=True, padx=10, pady=10)

        v_scroll = tk.Scrollbar(frame_scroll, orient=tk.VERTICAL)
        v_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        h_scroll = tk.Scrollbar(frame_scroll, orient=tk.HORIZONTAL)
        h_scroll.pack(side=tk.BOTTOM, fill=tk.X)
        
        self.canvas_tree = tk.Canvas(frame_scroll, bg="#1e1e1e", highlightthickness=0,
                                     yscrollcommand=v_scroll.set,
                                     xscrollcommand=h_scroll.set)
        self.canvas_tree.pack(side=tk.LEFT, fill="both", expand=True)

        v_scroll.config(command=self.canvas_tree.yview)
        h_scroll.config(command=self.canvas_tree.xview)


    def load_cover(self):
        p = filedialog.askopenfilename()
        if p:
            self.cover_arr = np.array(Image.open(p).convert("RGB"))
            self.lbl_status.config(text=f"커버 이미지 로드됨 ({self.cover_arr.shape[1]}x{self.cover_arr.shape[0]})")

    def load_secret(self):
        p = filedialog.askopenfilename()
        if p:
            self.secret_img = Image.open(p).convert("RGB")
            self.lbl_status.config(text="비밀 이미지 로드됨")

    def download_stego(self):
        if self.stego_arr is None: return
        path = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG file", "*.png")])
        if path:
            Image.fromarray(self.stego_arr).save(path)
            messagebox.showinfo("저장 완료", "스테고 이미지가 저장되었습니다.")

    def start_process(self):
        if self.cover_arr is None or self.secret_img is None:
            messagebox.showerror("오류", "이미지를 모두 선택해주세요.")
            return

        self.btn_download.config(state="disabled")
        self.lbl_status.config(text="1단계: 고속 계산 및 숨김 작업 진행 중...")
        
        threading.Thread(target=self._run_calculation, daemon=True).start()

    def _run_calculation(self):
        start_t = time.time()
        
        h, w = self.cover_arr.shape[:2]
        sec_resized = self.secret_img.resize((w, h), Image.LANCZOS)
        payload = len(sec_resized.tobytes()).to_bytes(4, "big") + sec_resized.tobytes()
        bits = "".join(f"{b:08b}" for b in payload)
        
        calc_tree = AVLTree(visual_mode=False)
        root = None
        
        for y in range(h):
            for x in range(w):
                key = int(self.cover_arr[y, x, 1])
                root = calc_tree.insert(root, key, (x, y))
        
        rotation_counts = calc_tree.counts
        
        order = calc_tree.level_order(root)
        stego = self.cover_arr.copy()
        idx = 0
        
        for px, py in order:
            if idx + 8 > len(bits): break
            g = stego[py, px, 1]
            ch_a = 0 if (g & 3) in (0, 3) else 2
            ch_b = 2 if (g & 3) in (0, 3) else 0
            
            # LSB 4비트 숨기기
            stego[py, px, ch_a] = (stego[py, px, ch_a] & 0xF0) | int(bits[idx:idx+4], 2)
            stego[py, px, ch_b] = (stego[py, px, ch_b] & 0xF0) | int(bits[idx+4:idx+8], 2)
            idx += 8
            
        self.stego_arr = stego
        calc_time = time.time() - start_t
        
        # 4. 품질 분석
        mse, psnr = calculate_metrics(self.cover_arr, stego)
        ssim = calculate_ssim_simple(self.cover_arr, stego)
        
        self.win.after(0, lambda: self._on_calculation_done(calc_time, mse, psnr, ssim, rotation_counts))

    def _on_calculation_done(self, t, mse, psnr, ssim, rotations):
        total_rotations = sum(rotations.values())
        
        # 결과 표시 (회전 횟수 추가)
        metrics_text = (
            f"계산 시간: {t:.2f}초\n\n"
            f"PSNR : {psnr:.2f} dB\n"
            f"MSE  : {mse:.2f}\n"
            f"SSIM : {ssim:.4f}\n\n"
            f"--- AVL 회전 통계 ---\n"
            f"총 회전 횟수: {total_rotations}회\n"
            f"LL: {rotations['LL']}  RR: {rotations['RR']}\n"
            f"LR: {rotations['LR']}  RL: {rotations['RL']}\n\n"
            f"품질 상태: {'완벽' if psnr > 40 else '좋음'}"
        )
        self.lbl_metrics.config(text=metrics_text)
        
        # 미리보기 이미지
        preview = Image.fromarray(self.stego_arr).resize((350, 350))
        self.ph = ImageTk.PhotoImage(preview)
        self.canvas_img.create_image(0, 0, anchor="nw", image=self.ph)
        
        self.btn_download.config(state="normal")
        self.lbl_status.config(text="2단계: AVL 트리 회전 리플레이 시작")
        
        threading.Thread(target=self._run_visualization_replay, daemon=True).start()

    def _run_visualization_replay(self):
        """2단계: 사용자 감상용 천천히 그리기 및 삽입 노드 표시"""
        h, w = self.cover_arr.shape[:2]
        
        # 시각화용 트리 새로 생성
        self.vis_tree = AVLTree(visualizer=self.visualizer, visual_mode=True)
        root = None
        
        # 시각화할 픽셀 수를 제한 (예: 300개)
        max_visual_elements = min(300, h * w)
        
        pixel_iterator = ((yy, xx) for yy in range(h) for xx in range(w))
        
        self.win.after(0, lambda: self.lbl_status.config(text=f"2단계: AVL 트리 회전 리플레이 시작 (최대 {max_visual_elements}개 픽셀)"))
        
        for i in range(max_visual_elements):
            try:
                y, x = next(pixel_iterator)
            except StopIteration:
                break
                
            # 키 값은 RGB 채널의 평균값 + 좌표 기반 변형 (다양성 확보)
            pixel_avg = int(np.mean(self.cover_arr[y, x]))
            key_modifier = (x + y) % 100
            key = min(255, pixel_avg + key_modifier)
            
            self.visualizer.set_root(root)
            self.win.after(0, lambda key=key: self.visualizer.draw_current_tree(highlight_node=None, rot_type=f"삽입: {key}"))
            self.canvas_tree.update()
            time.sleep(0.1)
            
            root = self.vis_tree.insert(root, key, (x, y))
            
            self.visualizer.set_root(root)
            self.win.after(0, self.visualizer.draw_current_tree)
            self.canvas_tree.update()
            
            if i % 10 == 0:
                time.sleep(0.05)


        self.win.after(0, lambda: self.lbl_status.config(text="모든 작업 및 시각화 완료! 스크롤하여 전체 트리를 확인하세요."))


    def run(self):
        self.win.mainloop()

if __name__ == "__main__":
    AVLApp().run()