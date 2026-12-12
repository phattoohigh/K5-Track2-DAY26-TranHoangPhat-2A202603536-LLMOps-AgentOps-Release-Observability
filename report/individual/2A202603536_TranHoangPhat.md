# Báo cáo cá nhân · Day26 Release gate — TranHoangPhat-2A202603536

## 1. Thông tin

- Họ tên: Trần Hoàng Phát
- MSSV (trùng `student.yaml`): `2A202603536`
- Email: hoangphat958@gmail.com
- Link repository: https://github.com/phattoohigh/K5-Track2-DAY26-TranHoangPhat-2A202603536-LLMOps-AgentOps-Release-Observability
- Dataset version (in ra khi chạy `eval`): `ds-4dab2dc2c6` (thường, 20 ticket) và `ds-df8e1e1574` (mùa cao điểm `peak`, 20 ticket)
- Hệ điều hành / Python: macOS / Python 3.11.18 (`.venv`)

## CP0 — Khởi tạo

- MSSV `2A202603536` quyết định bộ ticket và lỗi hotfix được sinh ra, giúp mỗi học viên có tình huống riêng và coach đối chiếu đúng bài. Mock LLM cố định theo bundle và ticket giúp chạy lại report ra cùng kết quả, tách lỗi release/gate khỏi dao động của dịch vụ LLM.

## 2. CP1 — Trace agent ADK

- Trace Example 1–4 đã chạy thành công trên `jp.cloud.langfuse.com` với `user_id = 2A202603536` và `GEMINI_MODEL = gemini-3.5-flash-lite`:
  - Example 1 (`hello_agent` + tool `say_hello`): trả về `Hello Langfuse` qua tool call `say_hello` *(ảnh `submission/evidence/cp1-tool-trace.jpg`, trace `e4858972636a4272affc2c8600ba2fbb`)*.
  - Example 2 (`hello-agent-request`): gắn `tags=["google-adk", "cookbook"]` và `metadata={"example": "named-trace"}` *(ảnh `submission/evidence/cp1-named-trace.jpg`, trace `0f0ca41b412ffd60954a9d02b8d6c688`)*.
  - Example 3 (`research-pipeline`): chạy tuần tự `researcher` -> `writer` qua session state `research_findings` *(ảnh `submission/evidence/cp1-research-pipeline.jpg`, trace `fae078a95d176d1420586d7fd01ec65d`)*.
  - Example 4 (`adk-request`): `Scored trace_id: 6dae76dcaadffb2108323eca1daff386`, gắn score `user-feedback = 1` (`NUMERIC`, comment `"The answer was helpful."`) *(ảnh `submission/evidence/cp1-adk-score.jpg`)*.
- Vì sao Example 2 phải dùng `run_async()`: `propagate_attributes(...)` lưu thuộc tính trong OpenTelemetry / Python `contextvars` ở luồng/coroutine hiện tại. `runner.run()` chạy vòng lặp đồng bộ trong thread/context riêng nên không kế thừa OTel context của `with propagate_attributes(...)`; `runner.run_async()` chạy trực tiếp trong cùng `asyncio` context nên span con nhận đúng `trace_name`, `tags` và `metadata`.

## 3. CP2 — Release unit và baseline

- Digest của v1: `sha256:417e8368e80dc27a` (`release/bundles/v1.yaml`).
- Trường nào nằm trong digest, trường nào không, vì sao:
  - `PINNED_FIELDS = ("model", "params", "prompt", "tools")` nằm trong digest vì đây là các thành phần trực tiếp quyết định hành vi, độ chính xác, chi phí và độ trễ của trợ lý AI.
  - Các trường mô tả (`name`, `description`, `commit_message`, ...) không nằm trong digest để việc sửa mô tả không làm thay đổi định danh hành vi của bản phát hành.
- Metric baseline v1 (`submission/reports/eval-v1-417e8368.json`, `n=20`, `coverage=100.0%`):
  - `score`: `75.0%` (`category: 85.0%`, `priority: 65.0%`, `escalate: 75.0%`)
  - `json_valid_rate`: `100.0%` | `tool_error_rate`: `0.0%`
  - `p95_latency_ms`: `1074 ms` | `cost_per_item_usd`: `$0.000064`
- Ảnh Langfuse lọc `version:v1-417e8368`: `submission/evidence/cp2-v1-version-filter.jpg`.
- Field yếu nhất và 2 trace minh họa:
  - Field yếu nhất là **`priority` (`65.0%`, sai 7/20 ticket)**.
  - Trace 1: `T021` — trace_id `8663a20e02b9f9836e889a78b22f376a` (tủ lạnh mini bị móp hộp, sản phẩm vỡ): output `{"category": "hang_hong", "priority": "P3", "escalate": true, ...}` — dự đoán sai `priority` là `P3` dù hàng giá trị cao bị vỡ.
  - Trace 2: `T033` — trace_id `9b8cc7e20a559e54859abce48f084cdd` (điện thoại bị ướt hỏng mạch, trị giá 4.500.000 đ): output `{"category": "hang_hong", "priority": "P3", "escalate": false, ...}` — dự đoán sai `priority` là `P3` dù đơn hàng giá trị lớn bị hỏng nặng.
- Điều gì xảy ra khi sửa `v1.yaml` sau khi đã đăng ký, và vì sao như vậy là đúng:
  - Khi chạy `eval --label production` hoặc `release`, hệ thống so sánh digest thực tế của file với digest đã lưu trong `release/registry.json` và báo lỗi (từ chối chạy) vì digest không khớp. Điều này đúng vì version đã đăng ký phải bất biến (immutable) để đảm bảo rollback luôn khôi phục chính xác cấu hình đã từng chạy trên production.

## 4. CP3 — Eval gate

- Lần INCONCLUSIVE (`submission/evidence/cp3_gate_inconclusive.log`):
  - Lệnh: `.venv/bin/python src/run.py eval --bundle release/bundles/v1.yaml --limit 10` rồi `gate` so với baseline `eval-v1-417e8368.json`.
  - Kết quả: `GATE (gate-v1): INCONCLUSIVE` (exit 2).
  - Lý do: `candidate: n=10 < min_samples=15` (không đủ cỡ mẫu tối thiểu theo `release/policy.yaml`).
- Lần thử với bundle `scratch/v1-temp.yaml` (`temperature: 0.9`, `submission/evidence/cp3_gate_temp_fail.log`):
  - Lệnh: `.venv/bin/python src/run.py eval --bundle scratch/v1-temp.yaml` (`eval-v1-temp-a20cae0b.json`) rồi `gate` so với baseline `eval-v1-417e8368.json`.
  - Kết quả: `GATE (gate-v1): FAIL` (exit 1).
  - Check đạt: `json_valid_rate` (`1.0000 >= 0.95`), `tool_error_rate` (`0.0000 <= 0.05`), `p95_latency_ratio` (`1.0056 <= 1.3`), `cost_ratio` (`1.0000 <= 2.0`).
  - Check hỏng: `score_drop` (`0.1500 <= 0.02` không đạt — score tụt từ `75.0%` xuống `60.0%`).
- INCONCLUSIVE khác FAIL thế nào, vì sao không được coi là PASS:
  - `FAIL` nghĩa là đã có đủ bằng chứng (cỡ mẫu, judge coverage) và candidate vi phạm ít nhất một ngưỡng chất lượng.
  - `INCONCLUSIVE` nghĩa là chưa đủ bằng chứng để kết luận candidate tốt hay xấu; nếu coi là `PASS` sẽ cho phép bản chưa được kiểm chứng đầy đủ lên production (nguy cơ lọt lỗi).
- Vì sao `score_drop` so với baseline:
  - So với baseline giúp phát hiện trường hợp chất lượng bị tụt tương đối so với bản production đang chạy (ví dụ tụt 15 điểm % vẫn có thể trên một ngưỡng tuyệt đối thấp), đảm bảo bản mới không làm giảm chất lượng hiện tại.

## 5. CP4 — Candidate và phát hành

- Thay đổi trong `release/bundles/v2.yaml` (`sha256:59e8b9b021604134`): giữ nguyên `model: logix-mini`, `temperature: 0.2`, `max_tokens: 256` và schema `lookup_order`; bổ sung quy tắc phân loại `priority` (`P1`, `P2`, `P3`), quy tắc `escalate`, và 1 ví dụ minh họa vào `prompt` để khắc phục điểm yếu `priority` (65.0%) và `escalate` (75.0%) ở CP2.
- Metric v1 → v2 (`submission/reports/rel-2e5bbd2bb7-baseline.json` vs `rel-2e5bbd2bb7-candidate.json`):

| Metric | v1 (`sha256:417e8368e80dc27a`) | v2 (`sha256:59e8b9b021604134`) |
|---|---|---|
| score | 75.0% | 95.0% (+20.0 điểm %) |
| category / priority / escalate | 85.0% / 65.0% / 75.0% | 90.0% / 100.0% / 95.0% |
| p95 latency | 1074 ms | 1121 ms (ratio 1.0440) |
| cost / item | $0.000064 | $0.000082 (ratio 1.2812) |

- Đánh đổi cost/latency so với giới hạn trong policy:
  - `p95_latency_ratio = 1.0440` (tăng 4.4%, dưới ngưỡng `1.3`).
  - `cost_ratio = 1.2812` (tăng 28.1% do prompt dài hơn, vẫn dưới ngưỡng `2.0`).
  - Đổi lại `score` tăng từ `75.0%` lên `95.0%` (`priority` đạt `100.0%`).
- Release `paused` (judge-timeout) và `promoted`:
  - `paused`: `rel-0cf9b4cbc2` (`judge_coverage=0.750 < 0.9` -> `INCONCLUSIVE` -> `paused`, production giữ `v1`), evidence: `submission/reports/rel-0cf9b4cbc2-{baseline,candidate,gate}.json`.
  - `promoted`: `rel-2e5bbd2bb7` (`PASS` -> `promoted`, production lên `v2`), evidence: `submission/reports/rel-2e5bbd2bb7-{baseline,candidate,gate}.json`.
- Link PR có check `eval-gate` xanh: https://github.com/phattoohigh/K5-Track2-DAY26-TranHoangPhat-2A202603536-LLMOps-AgentOps-Release-Observability/pull/1 (`submission/evidence/pr-v2-green.jpg`; 1/1 check passed, đã merge vào `main`).
- Ảnh Langfuse lọc `version:v2-59e8b9b0`: `submission/evidence/cp4-v2-version-filter.jpg`.
- So sánh trace v1 và v2 trên cùng một ticket (`T021`):
  - `v1` trace `8663a20e02b9f9836e889a78b22f376a`: `priority: "P3"` (sai).
  - `v2` trace `cbf2643af54d5d2080922bbd2e658639`: `priority: "P1"` (đúng).

## 6. CP5 — Báo cáo sự cố hotfix

- **Timeline** (UTC, từ `release/audit_log.jsonl`):
  1. `2026-12-12T08:42:27Z` (`rel-93afd45e2a`): chạy gate cho `v3-hotfix.yaml` (`sha256:9ba710fc80fac34f`) -> `FAIL` -> **blocked** (production vẫn là `v2`).
  2. `2026-12-12T08:43:38Z` (`rel-278b6eee0c`): Sales ép phát hành với `--override emergency-promotion-v1 --ticket INC-20261212` -> **override-promoted** (production lên `v3`).
  3. Quan sát production (`eval --label production`, `submission/reports/eval-v3-hotfix-9ba710fc.json`): xác nhận `score` tụt xuống `78.3%`.
  4. `2026-12-12T08:43:41Z` (`rel-1a8513c0dd`): chạy `rollback --to-version 2 --ticket INC-20261212` -> **rolled-back** (production trở về `v2`).
- **Thay đổi trong hotfix** (`diff` với v2):
  - `Trường pinned khác nhau: ['params']`: `temperature` tăng từ `0.2` lên `1.0` (`max_tokens` giữ `256`).
- Ảnh Langfuse lọc `version:cand-9ba710fc`: `submission/evidence/cp5-v3-version-filter.jpg`.
- **Nguyên nhân gốc** và chuỗi bằng chứng:
  - Trường bị đổi: `params.temperature` `0.2 -> 1.0`.
  - Biểu hiện trong trace (`rel-93afd45e2a-candidate.json`, 8/20 ticket tụt):
    - `T014` (`7681978052448ed84ee363d023b3eec1`): sai cả `category`, `priority`, `escalate`.
    - `T021` (`76ca6babe94eac4e14a2f18e59810c49`): `priority` tụt về `P3` (sai).
    - `T033` (`d26096be5aa8f6598648b8f10e47b7bb`): `escalate` tụt về `false` (sai).
  - Check gate hỏng: `score_drop = 0.1667` (tụt từ `95.0%` xuống `78.3%`), vượt ngưỡng `<= 0.02`.
- **Nếu policy chỉ có ngưỡng tuyệt đối**, lỗi này có bị bắt không?
  - Không chắc/khó bị bắt nếu ngưỡng tuyệt đối đặt quanh `75%` (vì `v3` vẫn đạt `78.3%`, `json_valid=100%`, `tool_error=0%`, latency/cost không đổi). Chỉ check tương đối `score_drop` so với `v2` (`95.0%`) mới bắt được ngay mức tụt `16.67` điểm %.
- **Override:** `emergency-promotion-v1`, reason: `"Sales yeu cau hotfix gap trong dem, chap nhan rui ro tam thoi"`, ticket: `INC-20261212`. Override cần kiểm soát bằng: danh sách tên override cho phép trong policy, bắt buộc có `reason` và `ticket` sự cố, ghi audit append-only, và giới hạn quyền/thời hạn theo dõi sau override.
- **Rollback:**
  - Lệnh: `.venv/bin/python src/run.py rollback --to-version 2 --reason "..." --ticket INC-20261212`.
  - Thời gian thực hiện: ~3 giây (chỉ dời nhãn `production` trong `registry.json` về `v2` và ghi 1 dòng audit, không cần chạy lại eval hay build/deploy code).
- **Phòng ngừa:** Không cho phép merge PR khi `eval-gate` đỏ; bắt buộc review diff các trường `PINNED_FIELDS` (đặc biệt `temperature`); nếu buộc phải override thì tự động bật cảnh báo/eval lại sau vài phút để rollback sớm.
- Link PR có check `eval-gate` đỏ: https://github.com/phattoohigh/K5-Track2-DAY26-TranHoangPhat-2A202603536-LLMOps-AgentOps-Release-Observability/pull/2 (`submission/evidence/pr-v3-red.jpg`; 1/1 check failed; PR không merge).

## 7. Bonus

- **B1 — Canary** (`src/lab/canary.py`, `tests/test_my_canary.py`):
  - 3 test tự viết kiểm tra: (1) session đang mở giữ nguyên cohort `"stable"`/`"canary"` khi tăng tỉ lệ `5% -> 25%` hoặc giảm `25% -> 0%` (sẽ fail nếu `assign` bốc thăm lại ở mỗi lượt); (2) `abort()` đưa `canary_percent` về `0`, route session mới về `"stable"` và trả về danh sách session `"canary"` đã sắp xếp để drain; (3) `end_session()` giải phóng assignment.
  - Vì sao hash ổn định theo `session_id` vẫn chưa đủ: nếu mỗi lượt đều lấy `bucket(session_id) < canary_percent` hiện tại thì khi tăng tỉ lệ `5% -> 25%`, một ticket có `bucket` trong `[5, 25)` đang chạy ở `stable` sẽ bị chuyển sang `canary` ngay giữa hội thoại.
- **B2 — Drift** (`src/lab/drift.py`, `submission/evidence/b2_drift.log`):
  - `PSI = 0.6860 -> drift` (`giao_tre` tăng từ `25.0%` lên `57.5%` ở mùa cao điểm). `psi(e, e) = 0.0`.
  - Dù bundle `v2` (`sha256:59e8b9b021604134`) không đổi, trên dữ liệu cao điểm (`ds-df8e1e1574`, `submission/reports/eval-v2-59e8b9b0.json`), `score` giảm từ `95.0%` xuống `90.0%` (`json_valid` từ `100.0%` xuống `95.0%`, `p95` từ `1121 ms` lên `1128 ms`).
  - Đề xuất cảnh báo: dùng ngưỡng phân tầng (`< 0.1` ổn định, `0.1–0.2` theo dõi, `> 0.2` drift), kết hợp cửa sổ trượt/cỡ mẫu đủ lớn (tránh nhiễu mẫu nhỏ) và đối chiếu thêm metric chất lượng trước khi kích hoạt cảnh báo khẩn.

## 8. Khó khăn và cách xử lý

- Ở CP1, model mặc định `gemini-3.5-flash` trên free tier bị giới hạn 5 RPM nên gặp lỗi `429 RESOURCE_EXHAUSTED` ở Example 4; đã chuyển `GEMINI_MODEL=gemini-3.5-flash-lite` trong `.env` và chạy thành công cả 4 example.
- Ở CP3, chạy `eval --bundle release/bundles/v1.yaml --limit 10` ghi đè file `eval-v1-417e8368.json`; đã lưu bản limit-10 sang `scratch/eval-v1-limit10.json` và chạy lại `eval --label production` để khôi phục report baseline 20 mẫu.

## 9. Tự đánh giá

- Điểm tự chấm theo `RUBRIC.md`: Hoàn thành đầy đủ CP0–CP5 và cả 2 phần Bonus B1, B2 (`pytest -q`: 12 passed). Đã bổ sung ảnh Langfuse và ảnh PR GitHub Actions (`eval-gate` xanh/đỏ) vào `submission/evidence/`.
- Điều học được nhiều nhất: Tầm quan trọng của việc tách release unit bất biến (có digest) khỏi nhãn di động (`production`), dùng eval gate tương đối (`score_drop`) thay vì chỉ ngưỡng tuyệt đối, và có audit trail + cơ chế rollback nhanh bằng dời nhãn.

## 10. Bằng chứng ảnh

- CP1: `cp1-tool-trace.jpg`, `cp1-named-trace.jpg`, `cp1-research-pipeline.jpg`, `cp1-adk-score.jpg`.
- CP2: `cp2-v1-version-filter.jpg`, `cp2-v1-t021.jpg`, `cp2-v1-t033.jpg` (hai lỗi priority v1).
- CP4: `cp4-v2-version-filter.jpg`, `cp4-v2-t021.jpg` (T021 được sửa), `pr-v2-green.jpg`.
- CP5: `cp5-v3-version-filter.jpg`, `cp5-v3-t014.jpg`, `cp5-v3-t021.jpg`, `cp5-v3-t033.jpg` (regression candidate), `pr-v3-red.jpg`.
- Tất cả ảnh nằm trong `submission/evidence/`; ID trace tương ứng được ghi trong các mục trên.

## 11. Tài liệu tham khảo

- Tài liệu đã dùng: `README.md`, `CHECKPOINTS.md`, `RULES.md`, `SUBMISSION.md`, `src/README.md`.
- Công cụ AI đã dùng, dùng cho phần nào: Antigravity hỗ trợ cài đặt các hàm, chạy kiểm thử CLI và tổng hợp số liệu từ các report JSON đã sinh ra.
