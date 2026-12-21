# agent-customer-team

> Phiên bản `0.4.1`, chưa phát hành. Bản tiếng Anh: [README.md](README.md).

## Bắt đầu trong hệ OpcOS

Chạy các lệnh dưới đây từ gốc plugin. Bộ phân giải tra [workspace.station.json](workspace.station.json)
để tìm thư mục. CLI phân loại vẫn chỉ in JSON ra stdout, không ghi tệp.

- **Khi cài tích hợp trong OpcOS** — Nếu đã đặt `OPCOS_ROOT` hoặc `OPCOS_WORKSPACES`, chạy
  `python scripts/station_resolve.py slot support` để tìm thư mục có sẵn trong phòng `05_CUSTOMER`.
- **Khi cài riêng lẻ (không có OpcOS)** — Làm theo [INSTALL.md](INSTALL.md). Chạy
  `python scripts/station_resolve.py slot support --station "<đường tuyệt đối tới trạm>" --ensure`
  để tạo thư mục nếu thiếu. Có thể đặt `WS_AGENT_CUSTOMER_TEAM` bằng đường đó để bỏ qua `--station`.

Chỉ lưu kết quả tổng hợp khi người dùng yêu cầu. Với ca riêng của một khách, thêm `--client demo-client`
và thay `demo-client` bằng mã khách được chỉ định. Lệnh tra thư mục chỉ tạo thư mục còn thiếu khi có `--ensure`.

| Công việc | Các ô thư mục (slot) |
|---|---|
| Vòng đời khách hàng | `portfolio`, `onboarding`, `support`, `retention`, `churn` |
| Đào tạo và phân tích | `training`, `feedback`, `analytics` |
| Biên bản họp và trạng thái trạm | `meetings`, `state` |

[Hướng dẫn chi tiết](INSTALL.md) · [Vai trò hệ sinh thái](ECOSYSTEM.md) · [Tìm hiểu OpcOS](https://opc-os.one/)

## Đây là gì

Prototype hỗ trợ khách hàng chạy cục bộ, kết quả xác định, dành cho ca hỗ trợ **tổng hợp**. Công cụ kiểm ba file JSON
đầu vào (context, payload, knowledge), chọn tri thức đã duyệt trong dữ liệu thử, rồi trả một nháp trích nguyên văn hoặc
một gói chuyển người đang chờ. Repo đồng thời là plugin OpcOS: skill `customer-support-offline` bọc công cụ dòng lệnh cho
Claude Code, Codex và Antigravity. Chi tiết công cụ: [hướng dẫn ngoại tuyến](docs/offline-guide.md) (tiếng Anh).

## Giới hạn

- Chỉ dữ liệu tổng hợp; không dùng dữ liệu khách thật.
- Không mạng, không LLM, không CRM, không gửi tin; nháp không bao giờ được gửi và gói chuyển không bao giờ được nhận.
- Chưa sẵn sàng production: không bảo đảm riêng tư hay phân quyền tenant ở mức production.
- Giấy phép: MIT (xem `LICENSE`).

Cần Python 3.11 trở lên; phần chạy chỉ dùng thư viện chuẩn.

## Cài

Đưa prompt ở cuối [INSTALL.md](INSTALL.md) cho agent; agent làm theo file đó và hỏi trước khi chạm máy. Các bước theo
từng harness: [hosts/](hosts/README.md). Cài từ bản checkout cục bộ của repo (đường khuyến nghị; agent cài cũng đi đường này).

## Kiểm thử

Từ gốc repo:

```bash
python -m pytest
```

Không cần đặt biến môi trường; `pyproject.toml` đã đưa `src` vào đường nạp. `pytest-cov` là tuỳ chọn, để đo coverage; khi dùng thì đặt `COVERAGE_FILE` trỏ ra ngoài cây repo để không có file `.coverage` rơi vào repo.

GitHub Actions chạy bộ test trên Ubuntu, macOS và Windows với Python 3.11, 3.12 và 3.13 (`.github/workflows/ci.yml`).
Eval hành vi chạy riêng, khởi động tay hoặc bằng nhãn trên pull request, chấm skill với Bash trong sandbox; nó gọi
model, tốn tiền và cần secret `ANTHROPIC_API_KEY` của repo
(`.github/workflows/eval-behavior.yml`, xem `evals-behavior/README.md`).

## Cấu trúc

| Đường | Nội dung |
|---|---|
| `src/agent_customer_team/` | công cụ ngoại tuyến (chỉ thư viện chuẩn) |
| `skills/customer-support-offline/` | skill bọc công cụ |
| `evals/` | ca thử kích hoạt skill; bộ ca kích hoạt cho `claude plugin eval` |
| `evals-behavior/`, `evals-scrub/` | bộ ca hành vi (cấp Bash, chạy trên Linux; macOS chưa thử) và ca canary kiểm lọc secret |
| `tests/` | test đơn vị, khoá runtime, cổng đóng gói và tài liệu |
| `.claude-plugin/`, `.codex-plugin/`, `plugin.json` | manifest plugin |
| `AGENTS.md`, `GEMINI.md` | luật của repo (cố ý không có `CLAUDE.md`; với Claude Code, cách khuyến nghị duy nhất là `.claude/CLAUDE.md` chứa `@../AGENTS.md`, điều kiện và cảnh báo ở `INSTALL.md`) |
| `hosts/`, `INSTALL.md` | hướng dẫn cài |
