# Team

LAB 19 · Dataset từ environment của bạn. Nhóm 1–3 người · 105 phút trong buổi · nộp 12:45–13:00.

Hai phần: **environment** (task + verifier) và **dataset** (sinh → chấm → lọc). Nộp ba thứ: code, dataset, README một trang. Cách chấm: [RUBRIC.md](RUBRIC.md).

## Thông tin nhóm

- Tên nhóm (`LoveYourself`, không dấu, không khoảng trắng): `LoveYourself`
- Lớp: `L3A`
- Nơi nộp (repo, notebook hoặc thư mục; hình thức tự do, miễn người khác mở ra và hiểu được): [`submission/`](submission/)
- Task nhóm chọn: unit-tested Python function synthesis tasks

## Thành viên

Họ tên đầy đủ và MSSV của mọi thành viên. Nhóm một người chỉ điền dòng 1; nhóm hai người để trống dòng 3.

Vai do nhóm tự chia theo hai phần của lab:

- **Environment:** task, `reset` / action / `step`, chỗ model làm việc.
- **Verifier:** code trả PASS hoặc FAIL kèm lý do, và một ca đã thử lừa verifier (kết quả, và cách vá nếu lách được).
- **Dataset và README:** số lượt sinh, số giữ, vài mẫu bị loại kèm lý do, giới hạn còn thiếu.

| STT | Họ và tên        | MSSV        | Vai                                               |
| --: | ---------------- | ----------- | ------------------------------------------------- |
|   1 | Nguyễn Nam Khánh | 2A202603398 | Leader (Environment, Verifier, Dataset & README)  |
|   2 |                  |             |                                                   |
|   3 |                  |             |                                                   |

## Cá nhân

Mỗi thành viên tự viết một mục bên dưới (chép mẫu, đổi tiêu đề thành họ tên không dấu và MSSV, ví dụ `## NguyenVanAn-20241234`).

## NguyenNamKhanh-2A202603398

### Phần việc phụ trách

Thực hiện cả Phần 1 (environment, verifier) và Phần 2 (sinh, chấm, lọc, báo cáo) trong thư mục [`submission/`](submission/):
- Environment & Verifier: [`submission/env.py`](submission/env.py), [`submission/verifier.py`](submission/verifier.py), [`submission/test_verifier.py`](submission/test_verifier.py)
- Dataset & Thống kê: [`submission/generate.py`](submission/generate.py), [`submission/stats.py`](submission/stats.py), [`submission/dataset_accepted.jsonl`](submission/dataset_accepted.jsonl), [`submission/dataset_rejected.jsonl`](submission/dataset_rejected.jsonl)
- Báo cáo một trang: [`submission/README.md`](submission/README.md)

### Đóng góp cụ thể

- **Environment & Task:** Xây dựng 12 task tổng hợp hàm Python có điều kiện biên rõ ràng (chạm biên interval, chia nguyên hướng về 0, không mutate input, BFS lưới 2D, v.v.), sinh xác định theo `seed` qua `reset(seed)`.
- **Verifier:** Kiểm tra 3 tầng: tách code từ markdown, kiểm tra AST (whitelist import, chặn builtin nguy hiểm, chặn side-effect ở top-level, đúng tên hàm), và chạy cô lập bằng `python -I` (timeout 2s, `deepcopy` input để bắt `MUTATED_INPUT`, so sánh chặt kiểu+giá trị `_strict_eq`, kiểm tra sentinel token).
- **Tự thử lừa verifier (10 ca trong `test_verifier.py`):** Phát hiện 2 ca lách được ở bản đầu: (1) `print("__LAB19_ALL_TESTS_PASSED__"); raise SystemExit(0)` vượt qua sentinel tĩnh; (2) trả về `list` thay vì `tuple` vượt qua do `json.dumps` chuẩn hóa `tuple` thành `list`. Đã vá bằng sentinel ngẫu nhiên mỗi lần chạy (`secrets.token_hex(12)`), bọc `try/except BaseException`, và dùng `repr(task.test_cases)` để giữ nguyên kiểu `tuple` vs `list`. Sau khi vá: `12/12` reference `PASS`, `10/10` ca thử lừa bị `BLOCKED`.
- **Dataset (`gemini-3.5-flash-lite`, `temperature=0.9`, `seed=1`, `k=3`):** Sinh `36` lượt, giữ `36` (`100.0%`), loại `0` (`0/12` task có cả PASS lẫn FAIL). Ở lần chạy thử trước đó với `--sleep 0.2` (24 lượt), có `16` lượt `PASS` và `8` lượt lỗi `API_HTTP_429` do giới hạn free tier (~15 RPM), đã khắc phục bằng `--sleep 4.2` và retry backoff. Ghi nhận trung thực giới hạn: `gemini-3.5-flash-lite` giải hết 12/12 task (`p = 1.0`) nên `dataset_rejected.jsonl` hiện rỗng; cần task khó hơn hoặc model nhỏ hơn để tạo độ phân tán PASS/FAIL.
- **Công cụ hỗ trợ:** Có sử dụng AI coding assistant (Antigravity CLI) hỗ trợ viết script kiểm thử, pipeline sinh/lọc dữ liệu và rà soát tài liệu.

### Bằng chứng

- Các file nộp trong [`submission/`](submission/): `env.py`, `verifier.py`, `test_verifier.py`, `generate.py`, `stats.py`, `dataset_accepted.jsonl`, `dataset_rejected.jsonl`, `README.md`.
- Lệnh chạy lại kiểm thử và tính lại số liệu:
  - `python3 submission/test_verifier.py` (`12/12` reference passed, `10/10` red-team blocked)
  - `python3 submission/stats.py` (`Total rollouts: 36`, `Accepted (PASS): 36 (100.0%)`, `Rejected (FAIL): 0`, `Tasks: 12 total (mixed PASS+FAIL: 0, always PASS: 12, always FAIL: 0)`)
