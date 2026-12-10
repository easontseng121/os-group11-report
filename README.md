# Anomaly Detection, Fault-Injection Correlation & Root Cause Analysis

**Topic 1 | Yuan Ze University | 2026**

This project investigates real-world operating system log anomalies, fault-injection behavior, and root cause correlations using OpenStack cloud infrastructure traces and Linux system logs.

* [Project Website](#)
* [Final Presentation](#)
* [Dataset Source](https://github.com/logpai/loghub)

---

## 1. Research Motivation

Log monitoring and fault diagnosis play a critical role in modern cloud and operating system reliability.

By analyzing real-world system execution traces, this project investigates how log event templates, instance-level session bursts, fault-injection triggers, and cross-component execution latencies are related.

---

## 2. Research Questions

* **RQ1 — Workload & Session Analysis:** How do normal and abnormal VM execution sessions differ in event frequency, template distribution, and component activity?
* **RQ2 — Anomaly Detection & Fault Correlation:** How effectively can structured log templates and session-level feature matrices classify injected faults and system anomalies?
* **RQ3 — Root Cause & Latency Analysis:** What failure propagation patterns exist across OS components (e.g., Nova Compute, Scheduler, Network), and how do fault conditions impact operation latency?

---

## 3. Dataset Overview

The experimental evaluation utilizes benchmark system logs from the Loghub repository:

* **OpenStack Logs:** `openstack_normal1.log`, `openstack_normal2.log`, `openstack_abnormal.log`, and ground-truth `anomaly_labels.txt`
  * **Total VM Sessions:** 2,069 (reconstructed via 32-character hexadecimal `instance_id` UUIDs)
  * **Labeled Anomaly VMs:** 503 (18,434 abnormal log records)
  * **Extracted Event Templates:** 43 unique Drain log signatures
* **Linux System Logs:** `Linux_2k.log` (authentication, kernel, and daemon fault traces)

---

## 4. Methodology & Progress Summary

* **Phase 1 — Log Parsing & Template Extraction:** Parsed unstructured raw logs into structured event templates using the Drain algorithm and established baseline temporal activity profiles.
* **Phase 2 — Sessionization & Anomaly Detection:** Grouped log events by VM `instance_id` and evaluated supervised/unsupervised classifiers on event count matrices, achieving an **F1-Score of 0.964** with Random Forest.
* **Phase 3 — Fault Correlation & Root Cause Analysis:** Mapped anomalous event sequences to fault-injection scenarios and analyzed cross-component failure propagation.

---

## 5. Team Responsibilities

| Member | Role / Focus Area | Key Deliverables |
| :--- | :--- | :--- |
| 林宥樺| Log Parsing & Baseline EDA | Drain template extraction, temporal & component activity baselines |
| 何厚澤,林鴻禧,曾鈺凱| Sessionization & Anomaly Modeling | VM session reconstruction, feature matrix & classification experiments |
| 謝銘洋 | Fault Correlation & Root Cause Analysis | Fault-injection mapping, latency & cross-component root cause analysis |
| 李冠緯,孫偉誠 | Documentation, Visualization & Slides | Charts, repository organization, README & final presentation |

---

## 6. Repository Structure

```text
├── data/               # Raw and parsed log traces + ground-truth labels
├── notebooks/          # Exploratory data analysis, parsing, and modeling scripts
├── results/            # Figures, confusion matrices, and evaluation metrics
└── README.md           # Project overview and documentation
