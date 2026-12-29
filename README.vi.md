<h1 align="center">🎁 Claude Wrapped</h1>

<p align="center"><b>Một năm (hoặc một tháng) làm việc cùng Claude Code, kể lại thành story để đăng.</b><br>
Số giờ làm cùng nhau, chuỗi ngày liên tiếp, giờ cao điểm, bộ công cụ, ngôn ngữ, token và "tính cách agent" —
dựng từ log phiên làm việc đã có sẵn trên máy, xuất ra ảnh 9:16 và MP4 cho story Instagram / Facebook.</p>

<p align="center"><a href="README.md">English</a> · <b>Tiếng Việt</b></p>

<p align="center">
  <img src="assets/demo.gif" alt="Story động: số giờ, cột giờ cao điểm 3D, bộ công cụ, ngôn ngữ, token, tính cách, thẻ chia sẻ" width="300">
  &nbsp;&nbsp;
  <img src="assets/story-demo.png" alt="Ảnh story 9:16 đã xuất" width="300">
</p>
<p align="center"><sub>Dữ liệu demo. Trái: story (≈34 giây). Phải: ảnh story 1080×1920.</sub></p>

<p align="center"><b>▶ Xem thử ngay trên trình duyệt, không cần cài gì:</b>
<a href="https://vuvietanh2309.github.io/claude-wrapped/">một năm</a> ·
<a href="https://vuvietanh2309.github.io/claude-wrapped/month/">một tháng</a> (dữ liệu demo)</p>

## Bắt đầu nhanh

**Dùng như plugin của Claude Code:**

```
/plugin marketplace add VuVietAnh2309/claude-wrapped
/plugin install claude-wrapped@claude-wrapped
```

Sau đó nhắn Claude: *"show my wrapped"* — hoặc *"make my wrapped video for Instagram"*.

**Hoặc chạy tay** (Python 3.10+, không cần cài thư viện):

```bash
git clone https://github.com/VuVietAnh2309/claude-wrapped
python3 claude-wrapped/skills/claude-wrapped/scripts/wrapped.py          # năm nay → ./claude-wrapped/, tự mở story
python3 claude-wrapped/skills/claude-wrapped/scripts/wrapped.py --demo   # dữ liệu giả, không đọc gì (--demo month: 30 ngày)
```

Chạy vào đầu tháng 1 để xem năm vừa qua? Thêm `--year 2026`. Nếu không, Wrapped lấy năm hiện tại, lúc đó mới có vài
ngày (khi gặp trường hợp này, lệnh sẽ in lời nhắc).

Bấm nửa phải / nửa trái màn hình (hoặc ← →) để chuyển slide, Space để tạm dừng. Ở slide cuối:
**📱 Story image (9:16)** (ảnh story) · **🎬 Record story video** (quay video; Chrome hỏi một lần để chia sẻ tab) ·
**Card only** (chỉ thẻ). Chữ trên slide hiện vẫn là tiếng Anh.

## Đăng lên mạng

```bash
pip install playwright        # dùng lại Chrome đã cài
python3 claude-wrapped/skills/claude-wrapped/scripts/wrapped.py --video   # cần thêm ffmpeg
```

tạo ra `claude-wrapped.mp4` (1080×1920, ≈34 giây — dưới giới hạn 60 giây của story) và `claude-wrapped-story.png`.
AirDrop sang điện thoại (hoặc đưa vào Photos để iCloud đồng bộ), rồi *Tạo story* và chọn nhạc trong thư viện của app.

## 🔒 Đọc gì, giữ gì

- Đọc transcript cục bộ của Claude Code trong `~/.claude/projects/*/*.jsonl` (hoặc `$CLAUDE_CONFIG_DIR/projects` nếu
  biến này được đặt; `--projects-dir` trỏ tới thư mục khác). **Không tải gì lên mạng**; trang là một file trên máy (font và three.js lấy từ CDN công khai).
- `data.js` **chỉ chứa con số**: đếm theo ngày / giờ / thứ / công cụ, thời gian tập trung, chuỗi ngày, token, model.
- Không bao giờ lưu nội dung prompt hay câu trả lời, tên file, đường dẫn hay tên project. Ngôn ngữ được đoán từ
  **đuôi file** của các file đã sửa.
- Ảnh chia sẻ chỉ hiện đúng các con số tổng hợp đó.

## ⚠️ Chỉ thấy một phần năm?

Claude Code tự xoá transcript cũ sau `cleanupPeriodDays` (mặc định 30 ngày), nên đa số người chỉ còn khoảng một tháng
trên máy. Story tự thích nghi: dưới ~45 ngày sẽ thành **"Your month with an AI pair programmer"**, vài tháng thì thành
"Your 3 months", và thẻ chia sẻ hiện khoảng ngày thay vì năm. Tăng giá trị này để Wrapped năm sau đầy đủ:

```json
// ~/.claude/settings.json
{ "cleanupPeriodDays": 400 }
```

<p align="center">
  <img src="assets/month-open-demo.png" alt="Chế độ tháng: slide mở đầu 'Your month with an AI pair programmer'" width="260">
  &nbsp;
  <img src="assets/story-month-demo.png" alt="Chế độ tháng: ảnh story hiện khoảng ngày thay vì năm" width="260">
</p>
<p align="center"><sub>Chế độ tháng, từ <code>--demo month</code> (dữ liệu demo).</sub></p>

`--all` dùng mọi phiên còn trên máy; `--year 2025` chọn năm khác.

## 💻 Dùng hai máy?

Chạy Wrapped trên từng máy, chép một file `data.js` sang máy kia, rồi gộp thành một story:

```bash
python3 claude-wrapped/skills/claude-wrapped/scripts/merge.py laptop/data.js desktop/data.js
```

Chỉ gộp các con số: giờ, prompt, token được cộng dồn; khoảng ngày, chuỗi ngày và ngày bận nhất được tính lại trên lịch
đã gộp (một ngày dùng cả hai máy vẫn tính là một ngày). Số project là tổng hai máy, nên repo mở trên cả hai máy bị đếm
hai lần.

Có thể đưa thư mục chứa `data.js` thay cho đường dẫn file. Story ghi vào `./claude-wrapped-merged/` (đổi bằng `--out`,
thêm `--no-open` nếu không muốn mở trình duyệt).

Cách tính từng con số, cấu trúc repo và roadmap: xem [README tiếng Anh](README.md).

## Lưu ý

Dự án cộng đồng không chính thức — không liên kết hay được Anthropic bảo trợ. Giấy phép MIT.
