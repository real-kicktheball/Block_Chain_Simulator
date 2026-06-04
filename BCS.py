import hashlib
import time
import json
import customtkinter as ctk
from tkinter import messagebox

# 라이브러리 테마 설정
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class AdvancedCryptoSimulator(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("파이썬 암호화폐/개인지갑/채굴 시뮬레이터")
        self.geometry("1280x750")  # 화면 크기 정상 설정

        # 1. 초기 데이터 세팅 (이름, 잔고, 고유 지갑 해시)
        self.users_data = {
            "철수": {"balance": 100, "wallet_hash": ""},
            "영희": {"balance": 100, "wallet_hash": ""},
            "민수": {"balance": 100, "wallet_hash": ""}
        }
        
        # 각 유저의 고유 지갑 해시(공개키 대용) 생성
        for name in self.users_data:
            self.users_data[name]["wallet_hash"] = hashlib.sha256(name.encode()).hexdigest()

        self.pending_transactions = []
        self.previous_hash = "0000000000000000000000000000000000000000000000000000000000000000"
        self.block_count = 1
        self.mining_reward = 50  # 채굴 보상 코인 개수

        self.setup_ui()
        self.update_hash_realtime()

    def setup_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # ==================== 좌측 레이아웃 (제어 및 유저 상태) ====================
        left_frame = ctk.CTkFrame(self, width=450, corner_radius=15)
        left_frame.grid(row=0, column=0, padx=20, pady=20, sticky="nsew")
        
        # 1. 유저 관리 섹션
        ctk.CTkLabel(left_frame, text="👥 유저 관리 (개인 지갑 및 잔고)", font=ctk.CTkFont(size=18, weight="bold")).pack(pady=(15, 5))
        
        self.user_entry = ctk.CTkEntry(left_frame, placeholder_text="새 유저 이름 입력")
        self.user_entry.pack(pady=5, padx=20, fill="x")
        
        user_btn_frame = ctk.CTkFrame(left_frame, fg_color="transparent")
        user_btn_frame.pack(pady=5, padx=20, fill="x")
        ctk.CTkButton(user_btn_frame, text="유저 추가 (지갑 생성)", command=self.add_user, fg_color="#2ecc71", hover_color="#27ae60").pack(side="left", expand=True, padx=2)
        ctk.CTkButton(user_btn_frame, text="유저 제거", command=self.remove_user, fg_color="#e74c3c", hover_color="#c0392b").pack(side="right", expand=True, padx=2)

        # 2. 거래 시뮬레이션 섹션
        ctk.CTkLabel(left_frame, text="💸 코인 송금 (트랜잭션 발생)", font=ctk.CTkFont(size=18, weight="bold")).pack(pady=(25, 5))
        
        ctk.CTkLabel(left_frame, text="보내는 사람:").pack(anchor="w", padx=25)
        self.from_user_cb = ctk.CTkOptionMenu(left_frame, values=list(self.users_data.keys()))
        self.from_user_cb.pack(pady=5, padx=20, fill="x")

        ctk.CTkLabel(left_frame, text="받는 사람:").pack(anchor="w", padx=25)
        self.to_user_cb = ctk.CTkOptionMenu(left_frame, values=list(self.users_data.keys()))
        self.to_user_cb.pack(pady=5, padx=20, fill="x")

        ctk.CTkLabel(left_frame, text="송금 수량 (코인):").pack(anchor="w", padx=25)
        self.amount_entry = ctk.CTkEntry(left_frame, placeholder_text="잔고 내에서 입력")
        self.amount_entry.pack(pady=5, padx=20, fill="x")

        ctk.CTkButton(left_frame, text="거래 전송", command=self.send_transaction, fg_color="#3498db", hover_color="#2980b9").pack(pady=10, padx=20, fill="x")

        # 3. 개인 채굴 섹션
        ctk.CTkLabel(left_frame, text="⛏️ 개인이 직접 채굴하기 (PoW)", font=ctk.CTkFont(size=18, weight="bold")).pack(pady=(25, 5))
        ctk.CTkLabel(left_frame, text="이번 블록을 채굴할 사람 선택:").pack(anchor="w", padx=25)
        self.miner_cb = ctk.CTkOptionMenu(left_frame, values=list(self.users_data.keys()), fg_color="#e67e22", button_color="#d35400")
        self.miner_cb.pack(pady=5, padx=20, fill="x")
        
        ctk.CTkButton(left_frame, text="🧱 선택한 유저가 채굴 시작", font=ctk.CTkFont(size=16, weight="bold"), 
                      command=self.mine_block, fg_color="#f1c40f", text_color="black", hover_color="#d4ac0d").pack(pady=10, padx=20, fill="x")


        # ==================== 우측 레이아웃 (실시간 정보 모니터) ====================
        right_frame = ctk.CTkFrame(self, corner_radius=15)
        right_frame.grid(row=0, column=1, padx=20, pady=20, sticky="nsew")
        right_frame.grid_rowconfigure(1, weight=1)  # 첫 번째 텍스트 박스 비율 (정수)
        right_frame.grid_rowconfigure(3, weight=2)  # 두 번째 텍스트 박스 비율 (에러 유발하던 1.2를 정수 2로 수정)
        right_frame.grid_columnconfigure(0, weight=1)

        # 실시간 해시 연산 상태창
        ctk.CTkLabel(right_frame, text="🔍 실시간 블록 데이터 및 암호화 해시 상태", font=ctk.CTkFont(size=16, weight="bold"), text_color="#3498db").grid(row=0, column=0, pady=(15, 5), padx=20, sticky="w")
        self.hash_monitor = ctk.CTkTextbox(right_frame, height=150, font=("Courier New", 12))
        self.hash_monitor.grid(row=1, column=0, padx=20, pady=5, sticky="nsew")

        # 실시간 유저 정보(지갑 주소 해시, 잔고) 및 대기 거래 목록
        ctk.CTkLabel(right_frame, text="📋 전 세계 분산 장부 (유저 지갑 해시 / 코인 잔고 / 대기 거래)", font=ctk.CTkFont(size=14, weight="bold")).grid(row=2, column=0, pady=(15, 5), padx=20, sticky="w")
        self.tx_monitor = ctk.CTkTextbox(right_frame, font=("Malgun Gothic", 12))
        self.tx_monitor.grid(row=3, column=0, padx=20, pady=5, sticky="nsew")

        self.update_tx_display()

    # ==================== 기능 구현 함수들 ====================

    def update_dropdowns(self):
        user_list = list(self.users_data.keys())
        self.from_user_cb.configure(values=user_list)
        self.to_user_cb.configure(values=user_list)
        self.miner_cb.configure(values=user_list)

    def add_user(self):
        name = self.user_entry.get().strip()
        if name and name not in self.users_data:
            # 유저 생성 시 이름 기반으로 유일무이한 지갑 주소 해시 생성 및 기본 100코인 지급
            wallet_hash = hashlib.sha256((name + str(time.time())).encode()).hexdigest()
            self.users_data[name] = {"balance": 100, "wallet_hash": wallet_hash}
            self.update_dropdowns()
            self.user_entry.delete(0, 'end')
            self.update_tx_display()
        else:
            messagebox.showwarning("경고", "올바른 이름을 입력하거나 중복을 피해주세요.")

    def remove_user(self):
        name = self.user_entry.get().strip()
        if name in self.users_data:
            del self.users_data[name]
            self.update_dropdowns()
            self.user_entry.delete(0, 'end')
            self.update_tx_display()
        else:
            messagebox.showwarning("경고", "목록에 존재하는 유저 이름을 입력해주세요.")

    def send_transaction(self):
        from_u = self.from_user_cb.get()
        to_u = self.to_user_cb.get()
        amount_str = self.amount_entry.get().strip()

        if from_u == to_u:
            messagebox.showwarning("경고", "자기 자신에게 송금할 수 없습니다.")
            return
        if not amount_str.isdigit():
            messagebox.showwarning("경고", "송금 수량은 숫자만 입력해주세요.")
            return
        
        amount = int(amount_str)
        if self.users_data[from_u]["balance"] < amount:
            messagebox.showwarning("잔고 부족", f"{from_u}님의 잔고가 부족합니다. (현재: {self.users_data[from_u]['balance']} 코인)")
            return

        # 실제 거래 발생 시 양측의 '지갑 주소 해시'를 기반으로 트랜잭션 데이터 구성
        tx = {
            "from_wallet": self.users_data[from_u]["wallet_hash"][:15] + "...", 
            "from_name": from_u,
            "to_wallet": self.users_data[to_u]["wallet_hash"][:15] + "...",
            "to_name": to_u,
            "amount": amount,
            "timestamp": time.time()
        }
        
        # 실제 송금 적용 (장부 반영)
        self.users_data[from_u]["balance"] -= amount
        self.users_data[to_u]["balance"] += amount
        
        self.pending_transactions.append(tx)
        self.amount_entry.delete(0, 'end')
        self.update_tx_display()

    def calculate_merkle_root(self):
        if not self.pending_transactions:
            return hashlib.sha256(b"No Transactions").hexdigest()
        
        tx_hashes = [hashlib.sha256(json.dumps(tx).encode()).hexdigest() for tx in self.pending_transactions]
        
        while len(tx_hashes) > 1:
            if len(tx_hashes) % 2 != 0:
                tx_hashes.append(tx_hashes[-1])
            new_hashes = []
            for i in range(0, len(tx_hashes), 2):
                combined = tx_hashes[i] + tx_hashes[i+1]
                new_hashes.append(hashlib.sha256(combined.encode()).hexdigest())
            tx_hashes = new_hashes
            
        return tx_hashes[0]

    def update_hash_realtime(self):
        merkle_root = self.calculate_merkle_root()
        temp_data = f"{self.block_count}{merkle_root}{self.previous_hash}"
        current_hash = hashlib.sha256(temp_data.encode()).hexdigest()

        self.hash_monitor.delete("1.0", "end")
        monitor_text = (
            f" 🧱 [현재 준비 중인 블록]: #{self.block_count}번 블록\n"
            f" 🔗 [이전 블록 해시(Prev Hash)]:\n    => {self.previous_hash}\n\n"
            f" 🌳 [대기 거래 요약 지문 (Merkle Root)]:\n    => {merkle_root}\n\n"
            f" 🔒 [현재 블록의 생성 전 실시간 해시 값]:\n    => {current_hash}"
        )
        self.hash_monitor.insert("1.0", monitor_text)
        self.after(200, self.update_hash_realtime)

    def update_tx_display(self):
        self.tx_monitor.delete("1.0", "end")
        
        # 1. 유저들의 고유 지갑 해시 정보와 보유 코인 실시간 출력
        self.tx_monitor.insert("1.0", "💰 [참여자 지갑 주소 및 잔고 현황]\n")
        self.tx_monitor.insert("end", "-"*65 + "\n")
        for name, info in self.users_data.items():
            self.tx_monitor.insert("end", f" • 이름: {name:<4} | 잔고: {info['balance']:>3} 코인\n   지갑주소(SHA-256): {info['wallet_hash']}\n\n")
        
        self.tx_monitor.insert("end", "="*65 + "\n")
        self.tx_monitor.insert("end", "⏳ [현재 블록에 담길 대기 중인 거래 목록]\n")
        self.tx_monitor.insert("end", "-"*65 + "\n")
        
        if not self.pending_transactions:
            self.tx_monitor.insert("end", " 대기 중인 거래가 없습니다. 상단에서 코인을 송금해 보세요!")
        else:
            for idx, tx in enumerate(self.pending_transactions, 1):
                self.tx_monitor.insert("end", f" [{idx}] {tx['from_name']} ➔ {tx['to_name']} ({tx['amount']} 코인)\n     ↳ 지갑 이동: {tx['from_wallet']} ➔ {tx['to_wallet']}\n")

    # 개인이 직접 채굴(PoW)하는 로직
    def mine_block(self):
        miner = self.miner_cb.get()
        if not miner:
            messagebox.showwarning("경고", "채굴할 유저를 선택해주세요.")
            return

        merkle_root = self.calculate_merkle_root()
        nonce = 0
        difficulty = "000" # 문제 난이도 (000으로 시작하는 해시 찾기)
        
        start_time = time.time()
        
        # 채굴 연산 개시
        while True:
            # 블록 내용에 '채굴자 지갑 주소'를 포함시켜서 암호화
            block_string = f"{self.block_count}{merkle_root}{self.previous_hash}{nonce}{self.users_data[miner]['wallet_hash']}"
            block_hash = hashlib.sha256(block_string.encode()).hexdigest()
            
            if block_hash.startswith(difficulty):
                end_time = time.time()
                break
            nonce += 1

        # 채굴에 성공한 개인에게 채굴 보상(50 코인) 지급
        self.users_data[miner]["balance"] += self.mining_reward

        success_msg = (
            f"⛏️ 채굴 성공자: [{miner}] 님!\n"
            f"💰 채굴 보상으로 {self.mining_reward} 코인이 지갑으로 입금되었습니다!\n\n"
            f"• 연산 시도 횟수(Nonce): {nonce}번\n"
            f"• 소요 시간: {end_time - start_time:.4f}초\n"
            f"• 확정된 블록 #{self.block_count} 해시:\n{block_hash}"
        )
        messagebox.showinfo("Block Mined!", success_msg)

        # 시스템 정보 갱신 및 체인 연결
        self.previous_hash = block_hash
        self.block_count += 1
        self.pending_transactions = [] # 블록 완성 후 대기실 비우기
        self.update_tx_display()


if __name__ == "__main__":
    app = AdvancedCryptoSimulator()
    app.mainloop()