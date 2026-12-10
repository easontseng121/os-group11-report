import os
import re
import urllib.request
import pandas as pd

# 1. 建立資料存放資料夾
DATA_DIR = "data"
os.makedirs(DATA_DIR, exist_ok=True)

# Loghub OpenStack 2k 樣本直接下載連結 (用於 Week 1 快速驗證環境與欄位結構)
SAMPLE_URL = "https://raw.githubusercontent.com/logpai/loghub/master/OpenStack/OpenStack_2k.log"
SAMPLE_PATH = os.path.join(DATA_DIR, "OpenStack_2k.log")

# 完整版 OpenStack 資料集檔案清單 (從 Loghub README 的 Zenodo 連結下載解壓後取得)
FULL_FILES = [
    ("openstack_normal1.log", "Normal_1"),
    ("openstack_normal2.log", "Normal_2"),
    ("openstack_abnormal.log", "Abnormal"),
]
LABEL_FILE = os.path.join(DATA_DIR, "abnormal_label.txt")

# OpenStack 日誌格式正規表達式 (對應 Timestamp, PID, Level, Component, Context, Content)
LOG_PATTERN = re.compile(
    r'^(?:(?P<LogFile>\S+)\s+)?'
    r'(?P<Date>\d{4}-\d{2}-\d{2})\s+'
    r'(?P<Time>\d{2}:\d{2}:\d{2}\.\d+)\s+'
    r'(?P<PID>\d+)\s+'
    r'(?P<Level>[A-Z]+)\s+'
    r'(?P<Component>\S+)\s+'
    r'\[(?P<Context>[^\]]*)\]\s+'
    r'(?P<Content>.*)$'
)

def prepare_dataset():
    """確認完整資料集是否存在；若無則自動下載 2k 樣本以驗證讀取功能"""
    available_full = [
        (os.path.join(DATA_DIR, fname), tag)
        for fname, tag in FULL_FILES
        if os.path.exists(os.path.join(DATA_DIR, fname))
    ]
    if available_full:
        print(f"[狀態] 偵測到完整版 OpenStack 資料集，共 {len(available_full)} 個檔案。")
        return available_full

    print("[狀態] 尚未在 data/ 偵測到完整版資料集，嘗試下載 OpenStack_2k.log 進行 Week 1 驗證...")
    if not os.path.exists(SAMPLE_PATH):
        try:
            urllib.request.urlretrieve(SAMPLE_URL, SAMPLE_PATH)
            print(f"[成功] 已下載測試資料集至: {SAMPLE_PATH}")
        except Exception as e:
            print(f"[錯誤] 自動下載失敗 ({e})，請手動從 Loghub 下載檔案並放入 data/ 資料夾。")
            return []
    else:
        print(f"[狀態] 使用已存在的測試資料集: {SAMPLE_PATH}")
    return [(SAMPLE_PATH, "Sample_2k")]

def inspect_raw_records(filepath: str, num_lines: int = 5):
    """Task 1: 檢視原始紀錄 (Representative raw records)"""
    print(f"\n--- 原始日誌前 {num_lines} 筆紀錄 ({os.path.basename(filepath)}) ---")
    with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
        for i in range(num_lines):
            line = f.readline()
            if not line:
                break
            print(f"Line {i+1}: {line.strip()}")

def parse_and_check_schema(file_list):
    """Task 1: 解析欄位、檢查時間跨度與缺失值 (Schema & Missing fields)"""
    records = []
    unmatched_lines = []

    for filepath, source_tag in file_list:
        with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
            for line_no, line in enumerate(f, start=1):
                line = line.strip()
                if not line:
                    continue
                match = LOG_PATTERN.match(line)
                if match:
                    data = match.groupdict()
                    data["Source"] = source_tag
                    # 擷取虛擬機 Instance ID (用於後續對應故障標籤)
                    inst_match = re.search(r'\[instance:\s*([0-9a-fA-F-]+)\]', data["Content"])
                    data["InstanceId"] = inst_match.group(1) if inst_match else None
                    records.append(data)
                else:
                    unmatched_lines.append((source_tag, line_no, line))

    df = pd.DataFrame(records)
    df["Timestamp"] = pd.to_datetime(df["Date"] + " " + df["Time"], errors="coerce")
    df["PID"] = pd.to_numeric(df["PID"], errors="coerce")

    print("\n==========================================")
    print("Week 1 資料集驗證與概況報告 (Dataset Profile)")
    print("==========================================")
    print(f"1. 成功解析總筆數: {len(df):,} 筆 (格式不符/無法解析: {len(unmatched_lines)} 筆)")
    print(f"2. 取樣時間跨度 (Sampling Period): {df['Timestamp'].min()} 至 {df['Timestamp'].max()}")
    print(f"3. 總持續時間: {df['Timestamp'].max() - df['Timestamp'].min()}")
    print(f"4. 系統服務元件 (Components) 種類數: {df['Component'].nunique()} 種")
    print(f"   前 5 大活躍服務: {df['Component'].value_counts().head(5).to_dict()}")
    print(f"5. 日誌警告等級 (Log Levels) 分布: {df['Level'].value_counts().to_dict()}")
    print(f"6. 包含虛擬機 Instance ID 的紀錄數: {df['InstanceId'].notna().sum():,} 筆")

    print("\n--- 各欄位缺失值檢查 (Missing Fields) ---")
    print(df.isnull().sum())

    # 檢查故障標籤檔是否存在
    if os.path.exists(LABEL_FILE):
        with open(LABEL_FILE, "r") as f:
            labels = [line.strip() for line in f if line.strip()]
        print(f"\n[標籤確認] 已成功讀取 abnormal_label.txt，共包含 {len(labels)} 個故障注入 Instance ID。")
    else:
        print("\n[提醒] 尚未放入 abnormal_label.txt (若使用完整版資料集，請務必確認此標籤檔存在)。")

    # 儲存一份結構化預覽檔供組員檢視
    preview_path = os.path.join(DATA_DIR, "week1_parsed_preview.csv")
    df.head(100).to_csv(preview_path, index=False)
    print(f"\n[完成] 已匯出前 100 筆結構化欄位預覽至: {preview_path}")

if __name__ == "__main__":
    files = prepare_dataset()
    if files:
        inspect_raw_records(files[0][0], num_lines=3)
        parse_and_check_schema(files)
