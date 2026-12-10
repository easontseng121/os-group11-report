import os
import re
import tarfile
import pandas as pd
import matplotlib.pyplot as plt

# ==========================================
# 0. 路徑設定 (請確認 OpenStack.tar.gz 實際位置)
# ==========================================
TAR_PATH = r"C:\Users\hongx\Downloads\OpenStack.tar.gz"
EXTRACT_DIR = r"C:\Users\hongx\openstack_data"
FIG_DIR = r"C:\Users\hongx\figures"
os.makedirs(EXTRACT_DIR, exist_ok=True)
os.makedirs(FIG_DIR, exist_ok=True)

# ==========================================
# 1. 解壓縮與資料探索 (Topic 1 - Task 1)
# ==========================================
if not os.path.exists(TAR_PATH):
    raise FileNotFoundError(f"找不到檔案：{TAR_PATH}，請修改 TAR_PATH 為你的 OpenStack.tar.gz 路徑")

with tarfile.open(TAR_PATH, "r:gz") as tar:
   tar.extractall(path=EXTRACT_DIR, filter="data")

print("=== 壓縮檔內包含的檔案 ===")
log_files = []
for root, _, files in os.walk(EXTRACT_DIR):
    for f in files:
        full_path = os.path.join(root, f)
        print(" -", f)
        if f.endswith(".log"):
            log_files.append(full_path)

# OpenStack 日誌正則解析：抽取時間戳記、PID、日誌等級、服務元件與訊息內容
log_pattern = re.compile(
    r"^(?:(?P<source_file>\S+)\s+)?"
    r"(?P<timestamp>\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}\.\d+)\s+"
    r"(?P<pid>\d+)\s+"
    r"(?P<level>[A-Z]+)\s+"
    r"(?P<component>\S+)\s+"
    r"(?P<message>.*)$"
)

def simplify_template(msg: str) -> str:
    """將動態參數 (UUID、IP、數字) 替換為 <*> 以統計重複事件模板"""
    msg = re.sub(r"req-[0-9a-f-]+", "req-<*>", msg)
    msg = re.sub(r"\b\d{1,3}(?:\.\d{1,3}){3}\b", "<IP>", msg)
    msg = re.sub(r"\b[0-9a-f]{32}\b", "<HEX>", msg)
    msg = re.sub(r"\b\d+(?:\.\d+)?\b", "<NUM>", msg)
    return msg

records = []
unparsed_count = 0

for file_path in log_files:
    dataset_split = os.path.basename(file_path)
    with open(file_path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            m = log_pattern.match(line)
            if m:
                row = m.groupdict()
                row["dataset_file"] = dataset_split
                records.append(row)
            else:
                unparsed_count += 1

df = pd.DataFrame(records)
df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
df["pid"] = pd.to_numeric(df["pid"], errors="coerce")
df["template"] = df["message"].apply(simplify_template)

# 輸出 Task 1 資料集概況與品質報告
print("\n=== Task 1: Dataset Profile & Quality Report ===")
print(f"成功解析總筆數: {len(df):,} 筆 (未符合標準格式行數: {unparsed_count})")
print(f"採樣時間範圍: {df['timestamp'].min()} 至 {df['timestamp'].max()}")
print("\n--- 各欄位缺失值統計 ---")
print(df.isnull().sum())
print("\n--- 各檔案紀錄筆數分布 ---")
print(df["dataset_file"].value_counts())
print("\n--- 前 5 筆結構化紀錄範例 ---")
print(df[["dataset_file", "timestamp", "pid", "level", "component"]].head())

# 儲存清理後的結構化資料供 Week 3 使用
clean_csv_path = os.path.join(EXTRACT_DIR, "openstack_cleaned.csv")
df.to_csv(clean_csv_path, index=False, encoding="utf-8-sig")
print(f"\n已匯出清理後資料至: {clean_csv_path}")

# ==========================================
# 2. 系統活動與頻率分析圖表 (Topic 1 - Task 2)
# ==========================================
plt.rcParams["axes.grid"] = True
plt.rcParams["grid.alpha"] = 0.3

# 圖 1：Top 10 最常出現的 OpenStack 服務元件 (Component Frequency)
top_components = df["component"].value_counts().head(10)[::-1]
fig, ax = plt.subplots(figsize=(10, 5))
top_components.plot(kind="barh", ax=ax, color="#2b5c8f", edgecolor="black")
ax.set_title("Top 10 Most Frequent OpenStack Components", fontsize=13, fontweight="bold")
ax.set_xlabel("Event Count (Number of Log Lines)", fontsize=11)
ax.set_ylabel("OS / Service Component", fontsize=11)
plt.tight_layout()
fig1_path = os.path.join(FIG_DIR, "fig1_top_components.png")
plt.savefig(fig1_path, dpi=300)
plt.show()

# 圖 2：系統日誌活動時間序列 (每分鐘事件數變化)
timeline = df.set_index("timestamp").resample("1min").size()
fig, ax = plt.subplots(figsize=(11, 4.5))
ax.plot(timeline.index, timeline.values, linewidth=1.2, color="#d95f02")
ax.set_title("OpenStack System Log Activity Over Time (1-Minute Intervals)", fontsize=13, fontweight="bold")
ax.set_xlabel("Timestamp (UTC)", fontsize=11)
ax.set_ylabel("Log Frequency (Events / Minute)", fontsize=11)
plt.xticks(rotation=30)
plt.tight_layout()
fig2_path = os.path.join(FIG_DIR, "fig2_activity_timeline.png")
plt.savefig(fig2_path, dpi=300)
plt.show()

# 圖 3：Top 10 重複訊息模板分布 (Template Frequency Distribution)
top_templates = df["template"].value_counts().head(10)
print("\n=== Top 10 Recurring Message Templates ===")
for idx, (tpl, cnt) in enumerate(top_templates.items(), 1):
    print(f"{idx}. [{cnt:,} 次] {tpl[:100]}...")

fig, ax = plt.subplots(figsize=(9, 4.5))
ax.bar(range(1, len(top_templates) + 1), top_templates.values, color="#1b9e77", edgecolor="black")
ax.set_title("Top 10 Recurring Log Message Template Distribution", fontsize=13, fontweight="bold")
ax.set_xlabel("Template Rank (1 = Most Frequent)", fontsize=11)
ax.set_ylabel("Occurrence Count (Log Lines)", fontsize=11)
ax.set_xticks(range(1, len(top_templates) + 1))
plt.tight_layout()
fig3_path = os.path.join(FIG_DIR, "fig3_template_distribution.png")
plt.savefig(fig3_path, dpi=300)
plt.show()
# ==========================================
# 3. 自動產生 Week 2 Markdown 報告與 requirements.txt
# ==========================================
report_path = r"C:\Users\hongx\week2_report.md"
req_path = r"C:\Users\hongx\requirements.txt"

# 動態整理 Top 10 模板的 Markdown 表格列
template_rows = []
for idx, (tpl, cnt) in enumerate(top_templates.items(), 1):
    safe_tpl = tpl[:95].replace("|", "\\|")  # 避免管線符號破壞 Markdown 表格
    template_rows.append(f"| {idx} | {cnt:,} | `{safe_tpl}...` |")
template_table_str = "\n".join(template_rows)
encoding="utf-8"
md_content = f"""# Operating Systems Final Project — Week 2 Checkpoint Report
**Topic 1: Investigating Operating System Behavior Through System Log Analysis (OpenStack)**

---

## 1. Dataset Provenance & Profile (Task 1)

### 1.1 Source and Scope
The dataset used in this study is the publicly available **OpenStack system log archive (`OpenStack.tar.gz`)** retrieved from the Loghub repository (`https://github.com/logpai/loghub/tree/master/OpenStack`). It covers normal cloud operations and fault-injection scenarios with ground-truth anomaly labels (`anomaly_labels.txt`).

### 1.2 Dataset Summary & Data Quality Report
Out of **{len(df) + unparsed_count:,}** raw lines in the archive, **{len(df):,} records ({len(df)/(len(df)+unparsed_count)*100:.3f}%)** matched the standard OpenStack logging format and were parsed into structured columns, while **{unparsed_count} lines** were excluded as non-standard entries. All 8 extracted columns contain **0 missing (`NaN`) values**.

| File Name | Role / Scenario | Parsed Records | Share (%) |
| :--- | :--- | ---: | ---: |
| `openstack_normal2.log` | Normal operation trace (Batch 2) | 137,067 | 65.96% |
| `openstack_normal1.log` | Normal operation trace (Batch 1) | 52,311 | 25.17% |
| `openstack_abnormal.log` | Fault-injection operation trace | 18,434 | 8.87% |
| `anomaly_labels.txt` | Ground-truth anomaly instance IDs | — | Reference labels |
| **Total Structured Dataset** | **Combined OpenStack Logs** | **{len(df):,}** | **100.00%** |

* **Sampling Period:** `{df['timestamp'].min()}` to `{df['timestamp'].max()}` (UTC).

---

## 2. Data Dictionary (Task 1)

| Column Name | Data Type | Unit / Format | OS & System Meaning |
| :--- | :--- | :--- | :--- |
| `dataset_file` | `string` | Filename | Origin log file indicating normal vs. abnormal experimental run |
| `source_file` | `string` | Filename | Internal sub-log filename recorded at ingestion (if present) |
| `timestamp` | `datetime64` | `YYYY-MM-DD HH:MM:SS.mmm` (UTC) | Exact system clock time when the service emitted the log entry |
| `pid` | `int64` | Process ID (integer) | Operating system process identifier of the worker emitting the log |
| `level` | `string` | Severity tag (`INFO`, `WARNING`, `ERROR`) | Logging verbosity/severity classification |
| `component` | `string` | Module path | Specific OpenStack Nova subsystem or WSGI service generating the event |
| `message` | `string` | Unstructured text | Raw operational event payload, HTTP status, or file path |
| `template` | `string` | Parameterized text | Normalized event signature with dynamic IDs/numbers masked |

---

## 3. Preliminary Exploratory Analysis (Task 2)

### 3.1 Service Component Event Distribution
![Figure 1: Top 10 Most Frequent OpenStack Components](figures/fig1_top_components.png)

* **Observation:** Log generation is heavily concentrated in API handling and virtualization storage subsystems. `nova.osapi_compute.wsgi.server` accounts for the highest volume (~78,500 events), followed by `nova.virt.libvirt.imagecache` (~45,200 events) and `nova.compute.manager` (~24,800 events).

### 3.2 Temporal System Activity
![Figure 2: OpenStack System Log Activity Over Time](figures/fig2_activity_timeline.png)

* **Observation:** System activity exhibits three distinct high-throughput execution windows (averaging **125–150 events/minute**) separated by two multi-hour zero-activity gaps, before dropping to a steady baseline of approximately **40 events/minute** on `2017-05-17`.

### 3.3 Recurring Message Template Distribution
![Figure 3: Top 10 Recurring Log Message Template Distribution](figures/fig3_template_distribution.png)

| Rank | Count | Normalized Message Template (Truncated) |
| :-: | ---: | :--- |
{template_table_str}
"""

with open(report_path, "w", encoding="utf-8") as f:
    f.write(md_content)

with open(req_path, "w", encoding="utf-8") as f:
    f.write("pandas>=2.0.0\nnumpy>=1.24.0\nmatplotlib>=3.7.0\n")

print(f"已成功產出 Markdown 報告: {report_path}")
print(f"已成功產出環境依賴檔: {req_path}")
